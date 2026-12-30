"""Black-box checks for the compiled Glide CLI. Only invented UTF-8 sources."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile


def smoke(program, examples):
    calls = 0

    def run(*words, data=b"", code=0, raw=False):
        nonlocal calls
        calls += 1
        process = subprocess.run(
            [program, *words], input=data, capture_output=True, timeout=10
        )
        err = process.stderr
        out = process.stdout
        assert process.returncode == code, (words, process.returncode, err[:600])
        assert not (out if code else err), (words, out[:200], err[:200])
        answer = err if code else out
        if raw:
            return answer
        record = json.loads(answer.decode("utf-8"))
        assert record["schema"] == "glide/1" and record["ok"] == (code == 0)
        if code:
            assert record["diagnostics"][0]["message"]
            return record["diagnostics"][0]
        return record

    assert run("schema")["writes_files"] is False
    assert b"--expect" in run("--help", raw=True)
    initial = {p: p.read_bytes() for p in sorted(examples.glob("*.glide"))}
    assert len(initial) >= 4
    for path, data in initial.items():
        record = run("check", path)
        assert record["bytes"] == len(data)
        assert run("check", "-", data=data) == record

    gauge = examples / "gauges.glide"
    trial = run("inspect", gauge, "--scene", "later", "--preview", "east", "4")
    east, west = trial["bindings"]
    assert (east["owner"], east["value"], east["original"]) == ("later", "4", "5")
    assert east["temporary"] and east["grid"] == {"low": "0", "high": "5", "step": "0.5"}
    assert west["value"] == "1" and not west["temporary"]
    frame, caption = trial["panels"]
    assert [e["name"] for e in frame["elements"]] == ["left", "right", "pull"]
    assert frame["elements"][0]["a"]["y"] == frame["elements"][2]["point"]["y"] == 32
    assert caption["text"] == "East 4 m. West 1 m."
    assert trial == run("inspect", gauge, "--preview", "east", "4", "--scene", "later")
    plant = run("inspect", examples / "shoot.glide", "--preview", "height", "7")
    assert plant["panels"][0]["elements"][1]["centre"]["y"] == 40
    assert plant["panels"][1]["text"] == "The shoot is 7 cm tall."
    loom = run("inspect", examples / "loom.glide")["panels"][0]
    assert len(loom["nodes"]) == 4 and len(loom["edges"]) == 3
    assert sum(e["to"] == ["loom"] for e in loom["edges"]) == 2
    warp, cloth, weft = loom["edges"]
    assert warp["to_span"] == cloth["from_span"] == loom["nodes"][1]["span"]
    assert warp["to_span"] == dict(start=16, end=20, line=2, column=9)
    assert weft["to_span"] == dict(start=38, end=42, line=3, column=9)

    joined = b"glide 1\na -> b\nb -> c\n"
    split = joined.replace(b"\nb ", b"\n\nb ")
    label = "Graph · panel ".encode()
    for sample in (joined, split):
        assert len(run("inspect", "-", data=sample)["panels"]) == 1
        plain = run("inspect", "-", "--text", data=sample, raw=True)
        assert plain.count(label) == 1 and label + b"1" in plain
    late = run("check", "-", data=b"glide 1\na -> b\nsay \"x\"\nb -> c\n", code=1)
    assert late["code"] == "graph_order" and late["span"]["line"] == 4

    port = b'glide 1\nrate = 2\ndock = "Dock" {\n a = "A"\n one = a -> park.a "{rate} boats"\n}\npark = "Park" {\n a = "A"\n}\n'
    graph, = run("inspect", "-", data=port)["panels"]
    assert [(n["path"], n["made_by"], n["text"]) for n in graph["nodes"]] == [
        (["dock"], "line", "Dock"), (["dock", "a"], "line", "A"), (["park"], "line", "Park"), (["park", "a"], "line", "A")]
    link, = graph["edges"]
    assert (link["path"], link["group"]) == (["dock", "one"], ["dock"])
    assert (link["from"], link["to"]) == (["dock", "a"], ["park", "a"])
    assert (link["text"], link["uses"]) == ("2 boats", ["rate"])
    wrong = run("check", "-", data=port.replace(b"-> park.a", b"-> park.b"), code=1)
    assert wrong["code"] == "unknown_thing" and wrong["span"]["line"] == 5
    twice = run("check", "-", data=port + b'dock = 3\n', code=1)
    assert twice["code"] == "duplicate_name" and [r["span"]["line"] for r in twice["related"]] == [3]

    source = b"\xef\xbb\xbf" + initial[gauge].replace(b"\n", b"\r\n").rstrip(b"\r\n")
    source = source.replace(b"east = input", "# 水 2\r\neast = input".encode())
    with tempfile.TemporaryDirectory(prefix="glide-test-") as d:
        path = Path(d) / "two readings.glide"
        path.write_bytes(source)
        equal = run("set", path, "east", "2", "--scene", "later", "--expect", "5", "--source", raw=True)
        assert path.read_bytes() == source
        assert equal == source.replace(b"later { east = 5", b"later { east = 2")
        newest = equal.replace(b"west = 1", b"# 2\r\nwest = 3")
        args = ("set", "-", "east", "4", "--expect", "2", "--scene", "later")
        patch = run(*args, data=newest)
        start, end = patch["span"]["start"], patch["span"]["end"]
        assert patch["owner"] == "later" and patch["changed"] is True
        assert newest[start:end] == patch["before"].encode() == b"2"
        final = run(*args, "--source", data=newest, raw=True)
        assert final == newest[:start] + patch["after"].encode() + newest[end:]
        assert final == newest.replace(b"later { east = 2", b"later { east = 4")
        assert run(*args, "--source", data=final, code=1)["code"] == "edit_conflict"
        assert run("inspect", "-", data=final)["panels"][1]["text"] == "East 2 m. West 3 m."
        later = run("inspect", "-", "--scene", "later", data=final)
        assert later["panels"][1]["text"] == "East 4 m. West 3 m."
        assert run("set", "-", "east", "4", "--expect", "4", "--scene", "later", data=final)["changed"] is False
        assert run("set", gauge, "west", "3", "--expect", "1", "--scene", "later", code=1)["code"] == "edit_owner"
        assert run("check", Path(d) / "missing.glide", code=3)["code"] == "input"

    bad = run("check", "-", data=b"glide 1\n# \xff", code=1)
    assert bad["span"] == {"start": 10, "end": 11, "line": 2, "column": 3}
    assert run("check", "-", data=b"glide 1\n#" + b"x" * (262144 - 9))["bytes"] == 262144
    assert run("check", "-", data=b"x" * 262145, code=3)["code"] == "input"
    assert run("check", "-", data=b"glide 2\nseed -> tree\n", code=1)["code"] == "syntax_header"
    assert run("check", "legacy.board", code=2)["code"] == "usage"
    assert run("inspect", "-", "--scene", "--text", code=2, raw=True).startswith(b"1:1")
    assert run("set", "-", "--source", "2", "--expect", "1", code=2)["code"] == "usage"
    assert run("set", gauge, "east", "2.25", "--expect", "2", code=1)["code"] == "edit_invalid"
    text = run("inspect", gauge, "--text", "--preview", "east", "2.25", code=1, raw=True)
    assert b"[off_grid]" in text and b"2:" in text
    for path, original in initial.items():
        assert path.read_bytes() == original, path
    print(f"PASS  {calls} command checks, {len(initial)} examples, source bytes unchanged")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run the smoke checks without -O.")
    smoke(Path(sys.argv[1]).resolve(), Path(__file__).resolve().parents[1] / "examples")
