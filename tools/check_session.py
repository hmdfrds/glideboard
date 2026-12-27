"""Follow reviewed proposals from the read-only CLI to an isolated session."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from check_store import expect, receipt, run, snapshot


def verify(folder, cli):
    def query(*args, data=b""):
        proc = subprocess.run([cli, *args], cwd=folder, input=data, capture_output=True, timeout=15)
        assert proc.returncode == 0 and not proc.stderr, (args, proc)
        value = json.loads(proc.stdout)
        assert value["schema"] == "glide/1" and value["ok"] is True, value
        return value

    def east(data, scene):
        view = query("inspect", "-", "--scene", scene, data=data)
        assert view["scene"] == scene
        west, = [b for b in view["bindings"] if b["name"] == "west"]
        assert west["value"] == {"base": "1", "dusk": "2", "later": "1", "dawn": "3"}[scene]
        binding, = [b for b in view["bindings"] if b["name"] == "east"]
        return binding

    # The base, comment and independent override all spell the same token.
    sample = ("\ufeffglide 1\r\n# Café +2.00\r\n"
              "east = input +2.00 m in 0..5 m step 0.5 m\r\n"
              "west = 1 m\r\n"
              "scene dusk { west = 2 m }\r\n"
              "scene later { east = +2.00 m }\r\n"
              "scene dawn { west = 3 m }\r\n"
              'say "East {east}."').encode()
    store = json.loads(run(folder, "schema").stdout)
    schema = query("schema")
    assert store["source"] == schema["format"] and store["decimal"] == schema["decimal"]
    assert store["max_bytes"] == schema["max_bytes"]
    first = expect(folder, "created", "init", data=sample, can_write=True, revision=1)
    doc = first["document"]

    def current(revision):
        result = run(folder, "source", doc, revision)
        assert result.returncode == 0 and not result.stderr
        return result.stdout

    for rev, selected, owner, readers, prefix in [
        (1, "later", "later", ["later"], b"scene later { east = "),
        (3, "dusk", "base", ["base", "dusk", "dawn"], b"east = input "),
    ]:
        source = current(rev)
        assert source == sample
        original = east(source, selected)
        assert original["inherited"] is (selected != owner) and original["owner"] == owner
        assert original["original"] == "2" and original["unit"] == "m"
        if selected != owner:
            # An inherited no-op must still fail ownership validation.
            expect(folder, "edit_owner", "set", doc, rev, "wrongOwner", selected, "east", 2, 2)
            receipt(folder, doc, rev, "wrongOwner")
            snapshot(folder, doc, rev, sample)

        patch = query("set", "-", "east", "3.5", "--expect", original["original"],
                      "--scene", original["owner"], data=source)
        assert patch["read_by"] == readers and patch["changed"] is True
        assert patch["owner"] == owner and patch["span"] == original["span"]
        assert (patch["name"], patch["expected"], patch["value"]) == ("east", "2", "3.5")
        start, end = patch["span"]["start"], patch["span"]["end"]
        assert source[start:end] == patch["before"].encode() == b"+2.00"
        after = source[:start] + patch["after"].encode() + source[end:]
        assert after == sample.replace(prefix + b"+2.00", prefix + b"3.5")
        snapshot(folder, doc, rev, source)

        fields = dict(DOC=doc, REV=rev, OP="set" + owner, OWNER=patch["owner"], NAME=patch["name"],
                      OLD=patch["expected"], NEW=patch["value"])
        edit = [fields[k] for k in store["commands"]["set"]["args"]]
        saved = expect(folder, "saved", "set", *edit, document=doc, applied=rev + 1, revision=rev + 1)
        updated = saved["revision"]
        expect(folder, "compared", "compare", doc, updated, prior=rev, start=start, before=patch["before"],
               after=patch["after"], owner=owner, name="east")
        actual = current(updated)
        assert actual == after and query("check", "-", data=actual)["bytes"] == len(after)
        for scene in ("base", "dusk", "later", "dawn"):
            binding = east(actual, scene)
            assert binding["owner"] == ("later" if scene == "later" else "base")
            assert binding["inherited"] is (scene in ("dusk", "dawn"))
            assert binding["value"] == ("3.5" if scene in readers else "2")
        expect(folder, "saved", "undo", doc, updated, "undo" + owner, revision=rev + 2)
        snapshot(folder, doc, rev + 2, sample)
    # Revision 6 repeats the bytes and inverse of revision 2. An undo queued
    # from that earlier state still has no authority over this one.
    replay = sample.replace(b"scene later { east = +2.00", b"scene later { east = 3.5")
    expect(folder, "saved", "set", doc, 5, "repeatLater", "later", "east", 2, "3.5", revision=6)
    snapshot(folder, doc, 6, replay, undo=True)
    expect(folder, "revision", "undo", doc, 2, "delayedUndo")
    receipt(folder, doc, 6, "delayedUndo")
    snapshot(folder, doc, 6, replay, undo=True)
    expect(folder, "saved", "undo", doc, 6, "freshUndo", revision=7)
    snapshot(folder, doc, 7, sample)
    print("PASS  CLI proposal scope, stored bytes, comparison and undo for inherited and explicit readers.")
    print("PASS  Equal bytes and inverse at a newer revision still reject a delayed undo.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3 or not all(Path(s).is_absolute() for s in sys.argv[1:]):
        raise SystemExit("Run python check_session.py STORE_EXE GLIDE_EXE with absolute paths and assertions.")
    with TemporaryDirectory() as scratch:
        verify(scratch, sys.argv[2])
