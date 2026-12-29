"""Exercise an agent's schema, preview and edit loop through the compiled CLI."""

from decimal import Decimal
import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile


def catalog(schema):
    assert schema["writes_files"] is False and schema["format"] == "glide 1"
    assert (schema["max_bytes"], schema["extension"], schema["stdin"]) == (262144, ".glide", "-")
    for field in ("quantities", "numbers", "spans", "source", "usage", "graph"):
        assert isinstance(schema[field], str) and schema[field]
    assert all(key in schema["graph"] for key in ("from_span", "arrow_span", "to_span"))
    assert schema["status"] == {"0": "ok", "1": "document_or_operation", "2": "usage", "3": "io"}
    assert schema["stderr"] == "json"
    assert schema["usage_error_override"] == {
        "argument": "--text", "stderr": "text", "even_if_unsupported": True,
    }
    assert schema["units"] == ["", "m", "cm", "min"]
    assert schema["max_name_bytes"] == 64
    assert re.fullmatch(schema["name_pattern"], "east_1") and not re.fullmatch(schema["name_pattern"], "_x")
    decimal = schema["decimal"]
    assert (decimal["minimum"], decimal["maximum"], decimal["max_fraction_digits"]) == ("-1000000", "1000000", 3)
    assert all(re.fullmatch(decimal["pattern"], v) for v in ("+002.000", "-2.5", "12"))
    assert all(not re.fullmatch(decimal["pattern"], v) for v in ("2e1", ".5", "2.5000", "1."))
    select = {"--scene": "NAME", "--preview": "NAME NUMBER"}
    contract = {
        "check": ("FILE", "json", {"--text": ""}),
        "inspect": ("FILE", "json", {**select, "--text": ""}),
        "set": ("FILE NAME NUMBER", "json", {
            "--scene": "OWNER", "--expect": "OLD", "--text": "", "--source": "",
        }),
        "render": ("FILE", "svg", {**select, "--theme": "THEME", "--width": "WIDTH", "--frame": "NUMBER WIDTH HEIGHT"}),
        "schema": ("", "json", {}),
        "help": ("", "text", {}),
    }
    commands = schema["commands"]
    assert commands.keys() == contract.keys()
    for verb, (args, output, flags) in contract.items():
        cmd = commands[verb]
        assert cmd["args"] == args.split() and cmd["stdout"] == output, verb
        assert cmd["writes_files"] is False and cmd["flags"].keys() == flags.keys(), verb
        for flag, names in flags.items():
            spec = cmd["flags"][flag]
            assert spec["args"] == names.split(), (verb, flag)
            assert spec["required"] is (flag == "--expect")
            assert spec.get("stdout", output) == (output if names else flag[2:])
            if flag == "--text":
                assert spec["stderr"] == "text"
            if flag == "--scene":
                assert spec["default"] == "base"
    assert commands["help"]["aliases"] == ["-h", "--help"]
    formats = commands["set"]["flags"]
    assert formats["--text"]["excludes"] == ["--source"]
    assert formats["--source"]["excludes"] == ["--text"]
    render = commands["render"]["flags"]
    assert set(render["--theme"]["choices"]) == {"auto", "light", "dark"}
    assert (render["--width"]["minimum"], render["--width"]["maximum"]) == (320, 1600)
    assert render["--width"]["default"] == 960 and render["--theme"]["default"] == "auto"
    return commands


def check(program, folder):
    bays = [f"bay{i:03}" for i in range(258, 0, -1)]
    note = 'glide set - west 9 --expect 1 --source "--scene earlier"'
    source = "\r\n".join([
        "\ufeffglide 1", "# 水 +002.000", "east = input +002.000 m in 0..5 m step 0.5 m",
        "west = 1 m", "scene later { east = 2.0 m }",
        *(f"scene {bay} {{ west = 1 m }}" for bay in bays),
        "scene earlier { east = 5 m }", 'say "' + note.replace('"', '\\"') + ' / {east}"',
    ]).encode()
    path = folder / "agent trial.glide"
    path.write_bytes(source)

    def run(*args, data=source, code=0, raw=False):
        p = subprocess.run([program, *args], cwd=folder, input=data, capture_output=True, timeout=10)
        assert p.returncode == code, (args, p.returncode, p.stderr[:300])
        assert not (p.stdout if code else p.stderr), args
        assert path.read_bytes() == source and list(folder.iterdir()) == [path]
        if raw:
            return p.stderr if code else p.stdout
        record = json.loads((p.stderr if code else p.stdout).decode("utf-8"))
        assert record["schema"] == "glide/1" and record["ok"] is (code == 0)
        if code:
            assert not {"read_by", "before", "after", "changed"}.intersection(record)
            return record["diagnostics"][0]["code"]
        return record

    schema = run("schema", data=b"")
    commands = catalog(schema)
    stdin = schema["stdin"]
    for verb in ["help", *commands["help"]["aliases"]]:
        assert run(verb, raw=True).decode("utf-8") == schema["usage"]
    for args in [("schema",), ("render", stdin), ("unknown",)]:
        text_flag = schema["usage_error_override"]["argument"]
        assert b"[usage]" in run(*args, text_flag, data=b"", code=2, raw=True)
        assert run(*args, "--textual", data=b"", code=2) == "usage"
    assert run("check", "absent.glide", data=b"", code=3) == "input"
    assert run("inspect", stdin, "--preview", "west", "1", code=1) == "expected_input"
    for invalid in ("1000000.001", "-1000001", "0.0000"):
        assert run("set", stdin, "west", invalid, "--expect", "1", data=b"", code=2) == "usage"
    for bound in ("minimum", "maximum"):
        value = schema["decimal"][bound]
        assert run("set", stdin, "west", value, "--expect", "1")["after"] == value

    def command(verb, *args, output="json", **options):
        cmd = commands[verb]
        assert len(args) == len(cmd["args"])
        words = [verb, *args]
        if output != cmd["stdout"]:
            flag, = [k for k, v in cmd["flags"].items() if v.get("stdout") == output]
            words.append(flag)
        for flag, spec in cmd["flags"].items():
            if spec["required"] or flag[2:] in options:
                value = options.pop(flag[2:])
                values = (value,) if isinstance(value, str) else value
                assert len(values) == len(spec["args"])
                words.extend([flag, *values])
        assert not options
        return words

    assert run(*command("check", stdin))["bytes"] == len(source)
    base = run(*command("inspect", stdin))
    assert base["scenes"] == ["base", "later", *bays, "earlier"]
    assert all(b["inherited"] is False and b["owner"] == "base" for b in base["bindings"])
    assert base["panels"][0]["text"] == note + " / 2 m"
    for scene, owner, readers, spelling in [
        (base["scenes"][2], "base", ["base", *bays], "+002.000"),
        (base["scenes"][1], "later", ["later"], "2.0"),
    ]:
        inspect = command("inspect", stdin, scene=scene)
        view = run(*inspect)
        east, = [b for b in view["bindings"] if b["previewable"]]
        for b in view["bindings"]:
            assert b["previewable"] is ("grid" in b)
            assert b["inherited"] is (b["owner"] != scene)
        assert (east["owner"], east["spelling"], east["value"]) == (owner, spelling, "2")
        unchanged = run(*command("inspect", stdin, scene=scene, preview=(east["name"], spelling)))
        original, = [b for b in unchanged["bindings"] if b["temporary"]]
        assert original["owner"] == owner and original["value"] == original["original"]
        step = str(Decimal(east["value"]) + Decimal(east["grid"]["step"]))
        trial = run(*command("inspect", stdin, scene=scene, preview=(east["name"], step)))
        new, = [b for b in trial["bindings"] if b["temporary"]]
        assert new["value"] == "2.5" and new["original"] == east["value"]
        assert new["owner"] == owner and new["inherited"] is east["inherited"]
        opts = dict(expect=new["original"], scene=new["owner"])
        args = (new["name"], new["value"])
        request = command("set", stdin, *args, **opts)
        patch = run(*request)
        assert patch["read_by"] == readers and patch["changed"] is True
        assert patch["span"] == east["span"] and patch["owner"] == owner
        assert (patch["before"], patch["after"]) == (spelling, step)
        same = run(*command("set", stdin, new["name"], new["original"], **opts))
        assert same["read_by"] == readers and same["changed"] is False
        assert same["before"] == same["after"] == spelling
        for value in (new["value"], new["original"]):
            text = command("set", stdin, new["name"], value, output="text", **opts)
            assert run(*text, raw=True).decode().rstrip().endswith(", ".join(readers))
        proposed = run(*command("set", path, *args, output="source", **opts), data=b"", raw=True)
        assert proposed == source.replace(f" {spelling} m".encode(), b" 2.5 m", 1)
        assert run(*inspect, data=proposed)["panels"][0]["text"] == note + " / 2.5 m"
        assert run(*request, data=proposed, code=1) == "edit_conflict"
        if new["inherited"]:
            wrong = command("set", stdin, *args, expect=new["original"], scene=scene)
            assert run(*wrong, code=1) == "edit_owner"
            for invalid in [(), ("--expect", "--source"), ("--expect", "2.0000")]:
                assert run("set", stdin, *args, *invalid, code=2) == "usage"
    print(f"PASS  Agent workflow across {len(base['scenes'])} scenes, source bytes unchanged")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run the agent checks without -O.")
    with tempfile.TemporaryDirectory(prefix="glide-agent-") as temp:
        check(Path(sys.argv[1]).resolve(), Path(temp))
