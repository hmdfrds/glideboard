"""Follow one reviewed proposal from the read-only CLI to an isolated session."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from check_store import expect, run, snapshot


def verify(folder, cli):
    def query(*args, data=b""):
        proc = subprocess.run([cli, *args], cwd=folder, input=data, capture_output=True, timeout=15)
        assert proc.returncode == 0 and not proc.stderr, (args, proc)
        value = json.loads(proc.stdout)
        assert value["schema"] == "glide/1" and value["ok"] is True, value
        return value

    def east(data, scene):
        view = query("inspect", "-", "--scene", scene, data=data)
        binding, = [b for b in view["bindings"] if b["name"] == "east"]
        return binding

    # Same initial number in base, in the override and in an unrelated comment.
    sample = ("\ufeffglide 1\r\n# Café 2.00\r\n"
              "east = input 2 m in 0..5 m step 0.5 m\r\n"
              "scene later { east = +2.00 m }\r\n"
              'say "East {east}."').encode()
    store = json.loads(run(folder, "schema").stdout)
    schema = query("schema")
    assert store["source"] == schema["format"] and store["decimal"] == schema["decimal"]
    assert store["max_bytes"] == schema["max_bytes"]
    first = expect(folder, "created", "init", data=sample, can_write=True)
    doc, rev = first["document"], first["revision"]
    result = run(folder, "source", doc, rev)
    assert result.returncode == 0 and result.stdout == sample and not result.stderr
    source = result.stdout
    original = east(source, "later")
    assert not original["inherited"] and original["owner"] == "later"
    assert original["original"] == "2" and original["unit"] == "m"
    old, new = original["original"], "3.5"
    patch = query("set", "-", "east", new, "--expect", old, "--scene", original["owner"], data=source)
    assert patch["read_by"] == ["later"] and patch["changed"] is True
    assert patch["owner"] == original["owner"] and patch["span"] == original["span"]
    start, end = patch["span"]["start"], patch["span"]["end"]
    assert source[start:end] == patch["before"].encode() == b"+2.00"
    after = source[:start] + patch["after"].encode() + source[end:]
    assert after == sample.replace(b"+2.00", b"3.5")
    snapshot(folder, doc, rev, source)
    fields = dict(DOC=doc, REV=rev, OP="eastLater", OWNER=patch["owner"], NAME="east", OLD=old, NEW=new)
    edit = [fields[k] for k in store["commands"]["set"]["args"]]
    saved = expect(folder, "saved", "set", *edit, document=doc, applied=2, revision=2)
    rev = saved["revision"]
    expect(folder, "compared", "compare", doc, rev, prior=1, start=start, before=patch["before"],
           after=patch["after"], owner=patch["owner"], name="east")
    result = run(folder, "source", doc, rev)
    assert result.returncode == 0 and not result.stderr and result.stdout == after
    assert query("check", "-", data=result.stdout)["bytes"] == len(after)
    assert east(result.stdout, "later")["value"] == new and east(result.stdout, "base")["value"] == old
    expect(folder, "saved", "undo", doc, rev, "restoreLater", revision=3)
    snapshot(folder, doc, 3, sample)
    print("PASS  CLI proposal, exact stored change, comparison, both scenes and undo agree.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3 or not all(Path(s).is_absolute() for s in sys.argv[1:]):
        raise SystemExit("Run python check_session.py STORE_EXE GLIDE_EXE with absolute paths and assertions.")
    with TemporaryDirectory() as scratch:
        verify(scratch, sys.argv[2])
