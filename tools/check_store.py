"""Run with Python 3.9+ and the absolute path to the store executable."""

import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from uuid import UUID


def run(folder, *args, data=b""):
    return subprocess.run(
        [sys.argv[1], *map(str, args)], cwd=folder, input=data,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15,
    )


def check(result, outcome, **fields):
    status = outcome in {"created", "current", "saved", "duplicate", "committed", "absent", "compared"}
    exit_code = 0 if status else {"usage": 2, "unavailable": 3}.get(outcome, 1)
    assert result.returncode == exit_code, result
    assert (result.stderr if status else result.stdout) == b"", result
    obj = json.loads(result.stdout if status else result.stderr)
    assert obj["schema"] == "glide-store/1" and obj["ok"] is status, obj
    assert obj["status" if status else "code"] == outcome, obj
    if status:
        assert UUID(obj["document"]).int != 0, obj
        ceiling = 9007199254740991
        assert obj["max_revision"] == ceiling, obj
        assert type(obj["revision"]) is int and 1 <= obj["revision"] <= ceiling, obj
        assert obj["can_pause"] is (obj["editing"] and obj["revision"] < ceiling), obj
        assert obj["can_resume"] is (not obj["editing"] and obj["revision"] < ceiling - 1), obj
        assert obj["pause_reversible"] is (obj["editing"] and obj["revision"] < ceiling - 2), obj
        assert obj["can_fence"] is (obj["revision"] < ceiling - int(obj["editing"])), obj
        assert type(obj["can_compare"]) is bool, obj
        assert obj["can_undo"] is (obj["can_compare"] and obj["revision"] < 256), obj
        assert type(obj["applied"]) is int and 0 <= obj["applied"] <= obj["revision"], obj
        assert type(obj["editing"]) is bool and type(obj["can_undo"]) is bool, obj
        assert obj["limit"] == 256 and obj["can_write"] is (obj["editing"] and obj["revision"] < 256), obj
        assert isinstance(obj["op"], str), obj
    for key, value in fields.items():
        assert obj[key] == value, (key, value, obj)
    return obj


def expect(folder, outcome, *args, data=b"", **fields):
    return check(run(folder, *args, data=data), outcome, **fields)


def original(east="+5.000", west="+1.000", comment=""):
    # Independent expected bytes, including a decoy number and no final newline.
    return ("\ufeffglide 1\r\n# café 2\r\n"
            "east = input 2.000 m in 0..5 m step 0.5 m\r\n"
            f"west = {west} m\r\n{comment}"
            f"scene later {{ east = {east} m }}\r\n"
            'say "Écart {east} / {west}."').encode("utf-8")


def snapshot(folder, doc, rev, expected, *, editing=True, undo=False):
    expect(folder, "current", "status", document=doc, revision=rev, editing=editing, can_undo=undo)
    if not editing:
        expect(folder, "paused", "source", doc, rev)
        return
    result = run(folder, "source", doc, rev)
    assert result.returncode == 0 and result.stderr == b"" and result.stdout == expected, result


def create(folder):
    reply = expect(folder, "created", "init", data=original(), revision=1, applied=0)
    assert (Path(folder) / "glide.session").exists()
    doc = reply["document"]
    snapshot(folder, doc, 1, original())
    return doc


def receipt(folder, doc, rev, op, applied=0):
    expect(folder, "committed" if applied else "absent", "receipt", doc, op,
           document=doc, revision=rev, op=op, applied=applied)


def save(folder, verb, doc, rev, op, *args, data=b""):
    expect(folder, "saved", verb, doc, rev, op, *args, data=data,
           document=doc, revision=rev + 1, op=op, applied=rev + 1)


def discover(folder):
    result = run(folder, "schema")
    assert result.returncode == 0 and result.stderr == b"", result
    spec = json.loads(result.stdout)
    assert spec["schema"] == "glide-store/1" and spec["ok"] is True and spec["status"] == "schema"
    assert spec["root"] == "glide.session" and spec["source"] == "glide 1"
    assert spec["limit"] == 256 and spec["max_revision"] == 9007199254740991
    assert set(spec["exit"]) == {"0", "1", "2", "3"}
    for key in ("init_has_receipt", "auto_adopt_after_lost_init", "receipt_confirms_payload",
                "absent_rules_out_late_commit"):
        assert spec["recovery"][key] is False, key
    commands = spec["commands"]
    wanted = {
        "schema": [], "status": [], "init": [], "receipt": ["DOC", "OP"],
        "source": ["DOC", "REV"], "compare": ["DOC", "REV"],
        "set": ["DOC", "REV", "OP", "OWNER", "NAME", "OLD", "NEW"],
    }
    for name in ("replace", "undo", "pause", "resume", "fence"):
        wanted[name] = ["DOC", "REV", "OP"]
    assert set(commands) == set(wanted)
    for name, args in wanted.items():
        verb = commands[name]
        assert verb["args"] == args, verb
        assert verb["stdin"] == ("source" if name in {"init", "replace"} else "none"), verb
        assert verb["stdout"] == ("source" if name == "source" else "json"), verb
        assert verb["advances_revision"] is ("OP" in args and "REV" in args), verb
        expect(folder, "usage", name, *args, "extra")
    assert not list(Path(folder).iterdir())
    # Use only catalog names and parsed values in the actual argument vector.
    first = expect(folder, "created", "init", data=original())
    values = dict(DOC=first["document"], REV=first["revision"], OP="step1", OWNER="later",
                  NAME="east", OLD="+5", NEW="4")
    args = [values[k] for k in commands["set"]["args"]]
    edit = expect(folder, "saved", "set", *args, can_compare=True, can_undo=True)
    # A second spelling of the same two numbers has the same normalized request.
    expect(folder, "duplicate", "set", *args[:-2], "5.000", "+4.000", applied=2)
    values["REV"] = edit["revision"]
    expect(folder, "compared", "compare", *(values[k] for k in commands["compare"]["args"]),
           before="+5.000", after="4")
    snapshot(folder, first["document"], 2, original("4"), undo=True)
    repeated = run(folder, "schema")
    assert repeated.returncode == 0 and repeated.stdout == result.stdout


def limits(folder):
    # Count bytes, including non-ASCII content. A refused body must not create
    # a directory or consume the operation name in an existing session.
    prefix = original() + b"\r\n# "
    bound = 262144
    data = prefix + b"x" * (bound - len(prefix))
    assert len(data) == bound
    expect(folder, "input", "init", data=data + b"x")
    assert not (Path(folder) / "glide.session").exists()
    doc = expect(folder, "created", "init", data=data)["document"]
    snapshot(folder, doc, 1, data)
    for invalid in (data + b"y", data[:-1] + b"\xff", b"glide rows 1\n", b"mail: Mail"):
        expect(folder, "input", "replace", doc, 1, "redraw", data=invalid)
    receipt(folder, doc, 1, "redraw")
    snapshot(folder, doc, 1, data)
    replacement = data[:-1] + b"y"
    save(folder, "replace", doc, 1, "redraw", data=replacement)
    expect(folder, "duplicate", "replace", doc, 1, "redraw", data=replacement, applied=2)
    expect(folder, "operation", "replace", doc, 1, "redraw", data=data)
    snapshot(folder, doc, 2, replacement)


def exercise(folder):
    expect(folder, "missing", "status")
    expect(folder, "usage", "status", "extra")
    assert not (Path(folder) / "glide.session").exists()
    for invalid in (b"glide 1\nx =", b"glide 1\n# \xff"):
        expect(folder, "input", "init", data=invalid)
    doc = create(folder)
    expect(folder, "exists", "init", data=original("4"))
    first = ("set", doc, 1, "equal", "later", "east", 5, 2)
    expect(folder, "usage", *first, "extra")
    expect(folder, "usage", "pause", doc, 1, "bad-op")
    expect(folder, "unchanged", "set", doc, 1, "same", "later", "east", 5, 5)
    expect(folder, "input", "replace", doc, 1, "invalid", data=b"glide 1\nsay \"{unknown}\"")
    receipt(folder, doc, 1, "invalid")
    snapshot(folder, doc, 1, original())

    save(folder, *first)
    snapshot(folder, doc, 2, original("2"), undo=True)
    comment = "# deuxième 2\r\n"
    other = original("2", "3", comment)
    save(folder, "replace", doc, 2, "west", data=other)
    expect(folder, "revision", "source", doc, 2)
    expect(folder, "revision", "set", doc, 2, "stale", "later", "east", 2, 4)
    receipt(folder, doc, 3, "stale")
    snapshot(folder, doc, 3, other)
    save(folder, "set", doc, 3, "retry", "later", "east", 2, 4)
    final = original("4", "3", comment)
    snapshot(folder, doc, 4, final, undo=True)
    expect(folder, "duplicate", *first, document=doc, revision=4, op="equal", applied=2)
    expect(folder, "operation", *first[:-1], 3)
    expect(folder, "operation", "pause", doc, 4, "equal")
    # A receipt only proves the name is occupied. Payload confirmation needs a replay.
    receipt(folder, doc, 4, "equal", 2)
    expect(folder, "duplicate", *first, applied=2, revision=4)
    expect(folder, "duplicate", "replace", doc, 2, "west", data=other, revision=4, applied=3)
    expect(folder, "operation", "replace", doc, 2, "west", data=other + b"\r\n")
    receipt(folder, doc, 4, "equal", 2)
    receipt(folder, doc, 4, "west", 3)
    snapshot(folder, doc, 4, final, undo=True)

    save(folder, "pause", doc, 4, "stop")
    expect(folder, "paused", "set", doc, 5, "blocked", "later", "east", 4, 3)
    expect(folder, "paused", "replace", doc, 5, "blockedText", data=original())
    expect(folder, "paused", "undo", doc, 5, "blockedUndo")
    receipt(folder, doc, 5, "blocked")
    snapshot(folder, doc, 5, final, editing=False)
    save(folder, "resume", doc, 5, "start")
    expect(folder, "revision", "set", doc, 4, "delayed", "later", "east", 4, 3)
    save(folder, "fence", doc, 6, "barrier")
    expect(folder, "revision", "set", doc, 6, "late", "later", "east", 4, 3)
    receipt(folder, doc, 7, "late")
    snapshot(folder, doc, 7, final)
    return doc


def recreate(folder, old_doc):
    doc = create(folder)
    assert doc != old_doc
    expect(folder, "document", "set", old_doc, 1, "equal", "later", "east", 5, 2)
    receipt(folder, doc, 1, "equal")
    save(folder, "set", doc, 1, "change", "later", "east", 5, 4)
    snapshot(folder, doc, 2, original("4"), undo=True)
    save(folder, "undo", doc, 2, "restore")
    # Undo restores the bytes, never the earlier writer's authority.
    expect(folder, "revision", "set", doc, 1, "preUndo", "later", "east", 5, 2)
    receipt(folder, doc, 3, "preUndo")
    expect(folder, "undo", "undo", doc, 3, "twice")
    expect(folder, "duplicate", "undo", doc, 2, "restore", revision=3, applied=3)
    snapshot(folder, doc, 3, original())


def identity(folder):
    root = Path(folder) / "glide.session"
    root.mkdir()
    (root / "note").write_bytes(b"untouched")
    expect(folder, "identity", "status")
    expect(folder, "exists", "init", data=original())
    assert list(root.iterdir()) == [root / "note"] and (root / "note").read_bytes() == b"untouched"
    with TemporaryDirectory() as source, TemporaryDirectory() as copy:
        doc = create(source)
        copied = Path(copy) / "glide.session"
        shutil.copytree(Path(source) / "glide.session", copied)
        expect(copy, "identity", "status")
        expect(copy, "identity", "set", doc, 1, "copy", "base", "west", 1, 2)
        snapshot(source, doc, 1, original())


def compare_and_pause(folder):
    doc = create(folder)
    expect(folder, "comparison", "compare", doc, 1)
    save(folder, "set", doc, 1, "two", "later", "east", 5, 2)
    pin = ("compare", doc, 2)
    expect(folder, "compared", *pin, document=doc, revision=2, prior=1, name="east",
           owner="later", start=original().index(b"+5.000"), before="+5.000", after="2")
    save(folder, "pause", doc, 2, "revoke")
    # The old pin and a request that knows the latest revision both fail.
    expect(folder, "revision", *pin)
    expect(folder, "paused", "compare", doc, 3)
    expect(folder, "paused", "source", doc, 3)
    expect(folder, "revision", "undo", doc, 2, "queued")
    receipt(folder, doc, 3, "two", 2)
    save(folder, "resume", doc, 3, "back")
    expect(folder, "revision", *pin)
    expect(folder, "comparison", "compare", doc, 4)
    snapshot(folder, doc, 4, original("2"))


def reuse_path(folder):
    doc = create(folder)
    root = Path(folder) / "glide.session"
    save(folder, "set", doc, 1, "prior", "later", "east", 5, 3)
    # Retire this disposable session while no process has it open.
    root.rename(Path(folder) / "retired")
    fresh = create(folder)
    assert doc != fresh
    expect(folder, "document", "source", doc, 1)
    expect(folder, "document", "receipt", doc, "prior")
    expect(folder, "document", "set", doc, 1, "prior", "later", "east", 5, 3)
    receipt(folder, fresh, 1, "prior")
    snapshot(folder, fresh, 1, original())

    current = root / "records" / "CURRENT"
    current.rename(root / "retired-current")
    before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    expect(folder, "identity", "status")
    expect(folder, "identity", "set", fresh, 1, "retry", "later", "east", 5, 3)
    expect(folder, "exists", "init", data=original())
    assert not current.exists()
    assert before == {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def compete_for_creation(folder):
    start = Barrier(2, timeout=15)
    sources = [original("4"), original("3")]

    def initialize(source):
        start.wait()
        return run(folder, "init", data=source)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(initialize, sources))
    winners = [i for i, result in enumerate(results) if result.returncode == 0]
    assert len(winners) == 1, results
    winner = winners[0]
    doc = check(results[winner], "created", revision=1, applied=0)["document"]
    other = results[1 - winner]
    check(other, "unavailable" if other.returncode == 3 else "exists")
    snapshot(folder, doc, 1, sources[winner])


def race(folder):
    doc = create(folder)
    edits = [("left", "later", "east", 5, 2), ("right", "base", "west", 1, 3)]
    start = Barrier(2, timeout=15)

    def writer(edit):
        start.wait()
        return run(folder, "set", doc, 1, *edit)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(writer, edits))
    winners = [i for i, result in enumerate(results) if result.returncode == 0]
    assert len(winners) == 1, results
    winner = winners[0]
    loser = 1 - winner
    check(results[winner], "saved", document=doc, revision=2, applied=2, op=edits[winner][0])
    check(results[loser], "unavailable" if results[loser].returncode == 3 else "revision")
    receipt(folder, doc, 2, edits[winner][0], 2)
    receipt(folder, doc, 2, edits[loser][0])
    snapshot(folder, doc, 2, [original("2"), original(west="3")][winner], undo=True)
    save(folder, "set", doc, 2, "retry", *edits[loser][1:])
    snapshot(folder, doc, 3, original("2", "3"), undo=True)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2 or not Path(sys.argv[1]).is_absolute():
        raise SystemExit("Run python check_store.py ABSOLUTE_EXE_PATH with assertions enabled.")
    with TemporaryDirectory() as scratch:
        discover(scratch)
    with TemporaryDirectory() as scratch:
        limits(scratch)
    with TemporaryDirectory() as first, TemporaryDirectory() as second:
        recreate(second, exercise(first))
    with TemporaryDirectory() as scratch:
        identity(scratch)
    with TemporaryDirectory() as scratch:
        race(scratch)
    with TemporaryDirectory() as scratch:
        compete_for_creation(scratch)
    with TemporaryDirectory() as scratch:
        reuse_path(scratch)
    with TemporaryDirectory() as scratch:
        compare_and_pause(scratch)
    print("PASS  Store discovery, byte limits, receipts, same-path replacement, competing creators and writers.")
