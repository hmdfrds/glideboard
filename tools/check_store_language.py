"""Save with one reader, tighten its language, and restore the former rejection."""
from collections import Counter
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from check_store import check, check_catalog


ROOT = Path(__file__).resolve().parents[1]
GOOD = b"glide 1\nrate=2"
GRAPH = b'glide 1\na -> b\nsay "x"\nb -> c'
PRIOR = "glide 1\r\n# Café 3\r\nx=+002.000".encode()
SAVED = ("\ufeffglide 1\r\n# Café 3 +002.000\r\nrate = +002.000\r\n"
         'a -> b\r\nsay "x"\r\nb -> c').encode()
CHANGED = SAVED.replace(b"rate = +002.000", b"rate = 3")


def build(folder, restore):
    """Keep the store envelope, operation formats, grants and locked imports."""
    folder.mkdir()
    for name in ("workspace.blood", "package.lock"):
        shutil.copyfile(ROOT / name, folder / name)
    for member in ("cmd", "pkg"):
        for source in (ROOT / member).glob("*/*.blood"):
            target = folder / source.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    limits = "pkg/glide/model.blood"
    changes = [
        (limits, b'pub const MAX_BYTES: u64 = 262144', b'pub const MAX_BYTES: u64 = 28'),
        (limits, b'pub const MAX_NAME: u64 = 64', b'pub const MAX_NAME: u64 = 8'),
        (limits, b'pub const LIMIT: i64 = 1000000000', b'pub const LIMIT: i64 = 10000'),
    ]
    if restore:
        changes.append(("cmd/store/store.blood", b"if !confirmed {",
                        b"if !confirmed || !fresh_source(s, view) {"))
    for name, old, new in changes:
        path = folder / name
        before = path.read_bytes()
        assert before.count(old) == 1 and new not in before.replace(old, b""), name
        after = before.replace(old, new)
        assert after.count(new) == 1 and old not in after, name
        path.write_bytes(after)
    expected = {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}
    binary = folder / ("reader.exe" if os.name == "nt" else "reader")
    env = dict(os.environ, BLOOD_JOBS="1", BLOOD_THREADS="1", BLOOD_TOOLCHAIN_AUTO="0", BLOOD_OFFLINE="1")
    for args in (["pkg", "fetch", "--frozen"], ["build", "glidestore.main", "-o", str(binary)]):
        subprocess.run(["blood", *args], cwd=folder, env=env, check=True, stdin=subprocess.DEVNULL)
    assert all((folder / name).read_bytes() == data for name, data in expected.items())
    return binary


class Session:
    def __init__(self, folder, launches):
        self.launches = launches
        self.root = folder
        self.root.mkdir()
        self.calls = 0

    def run(self, program, command, *args, data=b""):
        self.calls += 1
        self.launches[program] += 1
        return subprocess.run(
            [program, command, *map(str, args)], input=data, cwd=self.root,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15,
        )

    def want(self, program, outcome, command, *args, data=b"", **fields):
        result = self.run(program, command, *args, data=data)
        info = check(result, outcome, **fields)
        if not info["ok"]:
            assert set(info) == {"schema", "status", "ok", "code"} and info["status"] == "refused", info
        else:
            if command not in ("status", "init"):
                assert info["document"] == args[0], info
            op = "" if command in ("status", "init", "compare") else args[1 if command == "receipt" else 2]
            assert info["op"] == op, info
        return info

    def source(self, program, doc, rev, data):
        result = self.run(program, "source", doc, rev)
        assert (result.returncode, result.stderr, result.stdout) == (0, b"", data), result


def four_lines(s, old, new, broken):
    doc = s.want(old, "created", "init", data=GRAPH, revision=1)["document"]
    s.source(old, doc, 1, GRAPH)
    for request in [("status",), ("receipt", doc, "lost"), ("source", doc, 1)]:
        s.want(broken, "invalid_store", *request)
    s.want(broken, "invalid_store", "replace", doc, 1, "fix", data=GOOD)
    s.want(new, "current", "status", document=doc, revision=1, needs_correction=True,
           can_write=True, can_set=False, can_undo=False, can_compare=False)
    s.want(new, "absent", "receipt", doc, "fix", applied=0, revision=1, needs_correction=True)
    s.source(new, doc, 1, GRAPH)
    s.want(new, "saved", "replace", doc, 1, "fix", data=GOOD,
           document=doc, revision=2, applied=2, needs_correction=False, can_set=True)
    s.source(new, doc, 2, GOOD)
    s.source(broken, doc, 2, GOOD)
    s.want(old, "committed", "receipt", doc, "fix", revision=2, applied=2)


def undo_saved(s, old, new, broken):
    doc = s.want(old, "created", "init", data=GOOD, revision=1)["document"]
    replace = ("replace", doc, 1, "imported")
    change = ("set", doc, 2, "rise", "base", "rate", "2", "3")
    s.want(old, "saved", *replace, data=SAVED, revision=2, applied=2)
    s.source(old, doc, 2, SAVED)
    s.want(old, "saved", *change, revision=3, applied=3, can_compare=True)

    def still_there():
        s.source(old, doc, 3, CHANGED)
        s.want(old, "compared", "compare", doc, 3, revision=3, prior=2,
               start=39, owner="base", name="rate", before="+002.000", after="3", can_undo=True)

    still_there()
    s.want(broken, "invalid_store", "receipt", doc, "rise")
    s.want(new, "current", "status", document=doc, revision=3, needs_correction=True,
           can_undo=False, can_compare=False, can_set=False, can_write=True)
    s.source(new, doc, 3, CHANGED)
    s.want(new, "revision", "source", doc, 2)
    s.want(new, "document", "source", "11234567-89ab-4cde-8234-56789abcdef1", 3)
    s.want(new, "correction", "compare", doc, 3)
    s.want(new, "correction", "set", doc, 3, "another", "base", "rate", "3", "4")
    s.want(new, "correction", "undo", doc, 3, "back")
    s.want(new, "input", "replace", doc, 3, "again", data=CHANGED)
    s.want(new, "input", "replace", doc, 3, "other", data=GRAPH)
    for operation in ("back", "again", "other", "another"):
        s.want(new, "absent", "receipt", doc, operation, applied=0, revision=3)
    s.want(new, "committed", "receipt", doc, "rise", revision=3, applied=3, needs_correction=True)
    s.want(new, "duplicate", *change[:-2], "+002.000", "3.000", applied=3, needs_correction=True)
    s.want(new, "operation", *change[:-1], "4")
    s.want(new, "duplicate", *replace, data=SAVED, revision=3, applied=2, needs_correction=True)
    s.want(new, "operation", *replace, data=SAVED + b" ")
    still_there()
    s.want(new, "saved", "pause", doc, 3, "stop", revision=4, needs_correction=True, can_write=False)
    s.want(old, "paused", "source", doc, 4)
    s.want(old, "revision", "set", doc, 3, "late", "base", "rate", "3", "4")
    s.want(old, "paused", "set", doc, 4, "late", "base", "rate", "3", "4")
    s.want(new, "committed", "receipt", doc, "imported", revision=4, applied=2, editing=False)
    s.want(new, "paused", "source", doc, 4)
    s.want(new, "paused", "compare", doc, 4)
    s.want(new, "paused", "replace", doc, 4, "later", data=GOOD)
    s.want(new, "duplicate", *replace, data=SAVED, revision=4, applied=2, editing=False)
    s.want(new, "saved", "fence", doc, 4, "wait", revision=5, editing=False)
    s.want(new, "committed", "receipt", doc, "rise", revision=5, applied=3, editing=False)
    s.want(new, "saved", "resume", doc, 5, "start", revision=6, needs_correction=True)
    s.want(new, "revision", "replace", doc, 4, "later", data=GOOD)
    s.source(new, doc, 6, CHANGED)
    s.want(old, "current", "status", document=doc, revision=6, can_compare=False)
    s.want(new, "saved", "replace", doc, 6, "fix", data=GOOD, revision=7, applied=7,
           document=doc, can_compare=False, can_set=True, needs_correction=False)
    s.want(new, "duplicate", *replace, data=SAVED, revision=7, applied=2, needs_correction=False)
    s.want(new, "duplicate", *change, revision=7, applied=3, needs_correction=False)
    s.want(new, "committed", "receipt", doc, "fix", revision=7, applied=7)
    s.want(new, "saved", "set", doc, 7, "after", "base", "rate", "2", "8", can_compare=True)
    s.source(new, doc, 8, b"glide 1\nrate=8")
    # The operation applied at 3. Undo now belongs to the set at 8.
    s.want(new, "duplicate", *change, revision=8, applied=3, can_compare=True, can_undo=True)
    s.want(new, "compared", "compare", doc, 8, prior=7, before="2", after="8")
    s.want(new, "saved", "undo", doc, 8, "restore", revision=9)
    s.source(new, doc, 9, GOOD)


def only_prior(s, old, new, broken):
    doc = s.want(old, "created", "init", data=PRIOR)["document"]
    s.source(old, doc, 1, PRIOR)
    s.want(old, "saved", "set", doc, 1, "old", "base", "x", "2", "3", can_undo=True)
    current = PRIOR.replace(b"x=+002.000", b"x=3")
    s.want(broken, "invalid_store", "status")
    s.source(new, doc, 2, current)
    s.want(new, "input", "replace", doc, 2, "prior", data=PRIOR)
    s.want(new, "absent", "receipt", doc, "prior", revision=2, applied=0)
    s.want(new, "current", "status", revision=2, needs_correction=False,
           can_set=True, can_write=True, can_undo=False, can_compare=False)
    s.want(new, "committed", "receipt", doc, "old", revision=2, applied=2,
           can_set=True, needs_correction=False, can_undo=False, can_compare=False)
    s.want(new, "duplicate", "set", doc, 1, "old", "base", "x", "2", "3", revision=2, applied=2,
           can_set=True, needs_correction=False, can_undo=False, can_compare=False)
    s.want(new, "undo", "undo", doc, 2, "rollback")
    s.want(new, "comparison", "compare", doc, 2)
    s.want(new, "absent", "receipt", doc, "rollback", revision=2, applied=0)
    s.want(old, "compared", "compare", doc, 2, prior=1, start=22, owner="base", name="x", before="+002.000", after="3")
    s.want(new, "saved", "set", doc, 2, "fresh", "base", "x", "3", "4", can_undo=True)
    s.source(new, doc, 3, PRIOR.replace(b"x=+002.000", b"x=4"))
    s.want(new, "saved", "undo", doc, 3, "done", revision=4)
    s.source(new, doc, 4, current)


def prior_fits(s, old, new, broken):
    # Same current bytes, operation and offset as only_prior. The spelling
    # before the set now fits the new byte limit exactly.
    original = PRIOR.replace(b"+002.000", b"+2.000")
    current = PRIOR.replace(b"x=+002.000", b"x=3")
    assert len(original) == 28 and len(current) == 23
    doc = s.want(old, "created", "init", data=original)["document"]
    s.source(old, doc, 1, original)
    s.want(old, "saved", "set", doc, 1, "old", "base", "x", "2", "3", can_undo=True)
    for reader in (new, broken):
        s.source(reader, doc, 2, current)
        s.want(reader, "compared", "compare", doc, 2, prior=1, start=22, owner="base", name="x",
               before="+2.000", after="3", can_compare=True, can_undo=True, needs_correction=False)
    s.want(new, "committed", "receipt", doc, "old", revision=2, applied=2,
           can_set=True, needs_correction=False, can_undo=True, can_compare=True)
    s.want(new, "duplicate", "set", doc, 1, "old", "base", "x", "2", "3", revision=2, applied=2,
           can_set=True, needs_correction=False, can_undo=True, can_compare=True)
    s.want(broken, "saved", "undo", doc, 2, "rollback", revision=3)
    for reader in (broken, new, old):
        s.source(reader, doc, 3, original)


def long_names(s, old, new, broken):
    # Earlier reader accepts a compact scene with the same number as the
    # base and the comment. Check the exact operation key and edited number.
    scene, field, op = "s" * 64, "n" * 64, "o" * 64
    prefix = (f"\ufeffglide 1\r\n# +002.000 3\r\n{field}\t=\t2\r\n"
              f"scene\t{scene}{{\t{field}=").encode()
    original = prefix + b"+002.000}#3"
    current = prefix + b"3}#3"
    doc = s.want(old, "created", "init", data=original)["document"]
    s.source(old, doc, 1, original)
    s.want(old, "saved", "set", doc, 1, op, scene, field, "2", "3", revision=2, can_undo=True)
    s.want(old, "compared", "compare", doc, 2, prior=1, start=len(prefix), owner=scene, name=field,
           before="+002.000", after="3")
    s.source(new, doc, 2, current)
    s.want(new, "committed", "receipt", doc, op, revision=2, applied=2, needs_correction=True)
    s.want(new, "duplicate", "set", doc, 1, op, scene, field, "2", "3", revision=2, applied=2,
           needs_correction=True, can_compare=False, can_undo=False)
    s.want(new, "correction", "undo", doc, 2, "restore")
    s.want(broken, "invalid_store", "source", doc, 2)
    s.want(old, "saved", "undo", doc, 2, "restore", revision=3)
    s.source(old, doc, 3, original)
    s.source(new, doc, 3, original)


def after_undo(s, old, new, broken):
    # Receipt order by name is deliberately different from revision order.
    # Back restores the exact spelling before the earlier reader stops.
    doc = s.want(old, "created", "init", data=GOOD)["document"]
    live = PRIOR.replace(b"x=+002.000", b"x=3")
    change = ("set", doc, 2, "rise", "base", "x", "2", "3")
    back = ("undo", doc, 3, "back")
    s.want(old, "saved", "replace", doc, 1, "zeta", data=PRIOR, revision=2)
    s.want(old, "saved", *change, revision=3)
    s.source(old, doc, 3, live)
    s.want(old, "saved", *back, revision=4)
    s.source(old, doc, 4, PRIOR)
    s.want(broken, "invalid_store", "status")
    s.source(new, doc, 4, PRIOR)
    s.want(new, "duplicate", *change, applied=3, revision=4, needs_correction=True, can_undo=False)
    s.want(new, "committed", "receipt", doc, "back", applied=4, revision=4, needs_correction=True)
    s.want(new, "duplicate", *back, applied=4, revision=4, needs_correction=True)
    s.want(new, "correction", "undo", doc, 4, "again")
    s.want(new, "absent", "receipt", doc, "again", revision=4)
    s.want(old, "saved", "set", doc, 4, "again", "base", "x", "2", "3", revision=5)
    s.source(new, doc, 5, live)
    s.want(new, "committed", "receipt", doc, "again", revision=5, applied=5, can_compare=False)
    s.want(new, "saved", "replace", doc, 5, "alpha", data=GOOD, revision=6, needs_correction=False)
    s.source(new, doc, 6, GOOD)
    s.want(new, "duplicate", "replace", doc, 1, "zeta", data=PRIOR, revision=6, applied=2)
    s.source(new, doc, 6, GOOD)


def saved_limits(s, old, new, broken):
    # The old and new drawings take 1211 and 11 bytes. The operation name
    # and the first number are also too long for the new drawing reader.
    long = "0" * 1200 + "2"
    prior = b"glide 1\nx=" + long.encode()
    current = b"glide 1\nx=3"
    doc = s.want(old, "created", "init", data=GOOD, revision=1)["document"]
    copy = ("replace", doc, 1, "preserved")
    edit = ("set", doc, 2, "operation", "base", "x", long, "3")
    s.want(old, "saved", *copy, data=prior, revision=2)
    s.want(old, "saved", *edit, revision=3)
    s.want(old, "compared", "compare", doc, 3, before=long, after="3", start=10)
    s.want(broken, "invalid_store", "status")
    s.want(new, "current", "status", document=doc, revision=3, needs_correction=False,
           can_write=True, can_set=True, can_compare=False, can_undo=False)
    s.source(new, doc, 3, current)
    s.want(new, "duplicate", *copy, data=prior, revision=3, applied=2)
    s.want(new, "duplicate", *edit, revision=3, applied=3)
    s.want(new, "committed", "receipt", doc, "operation", revision=3, applied=3)
    s.want(new, "duplicate", *edit[:-2], "2", "3.000", revision=3, applied=3)
    s.want(new, "operation", *copy, data=prior.replace(b"x=0", b"x=+"))
    s.want(new, "input", "replace", doc, 3, "large", data=prior)
    s.want(new, "comparison", "compare", doc, 3)
    s.want(new, "undo", "undo", doc, 3, "again")
    s.want(new, "absent", "receipt", doc, "again", revision=3)
    s.want(old, "saved", "undo", doc, 3, "again", revision=4)
    s.source(new, doc, 4, prior)
    s.want(new, "saved", "replace", doc, 4, "repair", data=GOOD, revision=5)
    s.source(old, doc, 5, GOOD)
    s.want(new, "duplicate", *copy, data=prior, revision=5, applied=2)
    s.want(new, "duplicate", *edit, revision=5, applied=3)


def shorter_names(s, old, new, broken):
    # Each of these sources fits the new byte limit. Only the field name
    # or only the number is outside the new reader's language.
    doc = s.want(old, "created", "init", data=GOOD, revision=1)["document"]
    rev = 1
    for name, before, after in (("longlabel", "2", "3"), ("x", "2", "-1000000")):
        source = f"glide 1\n{name}={before}".encode()
        target = f"glide 1\n{name}={after}".encode()
        assert max(len(source), len(target)) <= 28
        s.want(old, "saved", "replace", doc, rev, f"ready{rev}", data=source, revision=rev + 1)
        rev += 1
        command = ("set", doc, rev, f"update{rev}", "base", name, before, after)
        s.want(old, "saved", *command, revision=rev + 1)
        rev += 1
        s.want(broken, "invalid_store", "status")
        s.source(new, doc, rev, target)
        s.want(new, "current", "status", document=doc, revision=rev, needs_correction=True, can_set=False)
        s.want(new, "duplicate", *command, revision=rev, applied=rev, needs_correction=True)
        s.want(new, "correction", "undo", doc, rev, "refused")
        s.want(new, "input", "replace", doc, rev, "refused", data=target)
        s.want(new, "saved", "replace", doc, rev, f"fix{rev}", data=GOOD, revision=rev + 1)
        rev += 1
        s.source(old, doc, rev, GOOD)


def same_zero(s, old, new, broken, before, fits):
    initial = f"glide 1\nscene={before}#0".encode()
    assert len(initial) == 28
    current = b"glide 1\nscene=0#0"
    doc = s.want(old, "created", "init", data=initial, revision=1)["document"]
    key = ("set", doc, 1, "rise", "base", "scene")
    s.want(old, "saved", *key, before, "-0.000", revision=2)
    s.source(old, doc, 2, current)
    s.want(new, "current", "status", revision=2, needs_correction=False, can_set=True,
           can_compare=fits, can_undo=fits)
    s.source(new, doc, 2, current)
    s.want(new, "duplicate", *key, str(int(before.split(".")[0])), "0", revision=2, applied=2)
    s.want(new, "operation", *key, before, "0.001")
    if fits:
        s.want(broken, "compared", "compare", doc, 2, start=14, before=before, after="0")
        s.want(new, "compared", "compare", doc, 2, start=14, before=before, after="0")
        s.want(new, "saved", "undo", doc, 2, "back", revision=3)
    else:
        s.want(broken, "invalid_store", "status")
        s.want(new, "comparison", "compare", doc, 2)
        s.want(new, "undo", "undo", doc, 2, "back")
        s.want(new, "absent", "receipt", doc, "back", revision=2)
        s.want(old, "saved", "undo", doc, 2, "back", revision=3)
    s.source(new, doc, 3, initial)


def run(old):
    assert (len(GRAPH), len(SAVED), len(CHANGED), len(PRIOR)) == (29, 72, 65, 30)
    assert SAVED[39:47] == b"+002.000" and CHANGED[39:40] == b"3"
    with TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        new = build(root / "new", False)
        broken = build(root / "restored", True)
        assert len({hashlib.sha256(p.read_bytes()).digest() for p in [old, new, broken]}) == 3
        launches = Counter()
        edge = (GOOD + b"\n#").ljust(28, b"-")
        for i, program in enumerate((new, broken)):
            s = Session(root / f"boundary{i}", launches)
            s.want(program, "input", "init", data=GRAPH)
            doc = s.want(program, "created", "init", data=edge, needs_correction=False)["document"]
            s.source(program, doc, 1, edge)
            assert s.calls == 3
        assert launches == {new: 3, broken: 3}
        first = Session(root / "graph", launches)
        four_lines(first, old, new, broken)
        second = Session(root / "edited", launches)
        undo_saved(second, old, new, broken)
        third = Session(root / "prior", launches)
        only_prior(third, old, new, broken)
        fourth = Session(root / "shorter", launches)
        prior_fits(fourth, old, new, broken)
        fifth = Session(root / "names", launches)
        long_names(fifth, old, new, broken)
        sixth = Session(root / "undo", launches)
        after_undo(sixth, old, new, broken)
        seventh = Session(root / "operation", launches)
        saved_limits(seventh, old, new, broken)
        eighth = Session(root / "limits", launches)
        shorter_names(eighth, old, new, broken)
        ninth = Session(root / "outside", launches)
        same_zero(ninth, old, new, broken, "-1000000.000", False)
        tenth = Session(root / "inside", launches)
        same_zero(tenth, old, new, broken, "-0000008.000", True)
        assert (first.calls, second.calls, third.calls, fourth.calls) == (13, 52, 18, 13)
        assert (fifth.calls, sixth.calls, seventh.calls, eighth.calls) == (12, 20, 22, 21)
        assert (ninth.calls, tenth.calls) == (13, 11)
        contract = Session(root / "contract", launches)
        for tool in (old, new, broken):
            answer = contract.run(tool, "schema")
            assert answer.returncode == 0 and not answer.stderr
            check_catalog(json.loads(answer.stdout))
        assert contract.calls == 3
        assert launches == {old: 57, new: 125, broken: 22} and sum(launches.values()) == 204
    print("PASS  204 store calls, 3 programs, exact source, receipts, correction and a refused prior.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2 or not Path(sys.argv[1]).is_absolute():
        raise SystemExit("Run python check_store_language.py ABSOLUTE_EXE_PATH with assertions enabled.")
    run(Path(sys.argv[1]))
