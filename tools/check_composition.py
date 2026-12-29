"""Exercise the compiled composition reader, occurrence paths and source provenance."""

import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

EXAMPLES = Path(__file__).resolve().parents[1] / "examples/composition"
SCHEMA = "glide-trial/1"
PETAL = "outerLeft outerRight bodyLeft bodyRight cutLeft cutRight veinLeft veinRight".split()


def catalog(schema):
    trial = schema["trial"]
    assert trial["format"] == "glide trial 1" and trial["schema"] == SCHEMA
    assert trial["read_only"] is True and trial["writes_files"] is False
    assert (trial["max_frames"], trial["max_repeat"], trial["max_expanded_items"]) == (8, 64, 1024)
    assert trial["max_source_items"] == 1024 and trial["max_label_bytes"] == 256
    assert (trial["min_display_label_px"], trial["max_display_label_px"], trial["min_label_contrast"]) == (11, 128, 4.5)
    commands = trial["commands"]
    assert commands.keys() == {"check", "inspect", "render"}
    for verb, cmd in commands.items():
        assert cmd["args"] == ["FILE"] and cmd["writes_files"] is False
        assert cmd["stdout"] == ("svg" if verb == "render" else "json")
        flags = cmd["flags"]
        assert not {"--scene", "--preview", "--source"}.intersection(flags)
        assert ("--at" in flags) == (verb == "inspect")
        assert ("--pick" in flags) == (verb != "check")
    flags = commands["inspect"]["flags"]
    assert flags["--pick"]["args"] == ["PICK", "KEY"]
    at = flags["--at"]
    assert at["args"] == ["FRAME", "PATH"] and at["required"] is False
    assert (at["first_frame"], at["last_frame"], at["first_index"]) == (1, 8, 0)
    assert at["example"] == "flower.leaf[1].tip" and at["example"] in schema["usage"]
    for other in (schema, schema["rows"]):
        assert "--at" not in other["commands"]["inspect"]["flags"]


def spelling(data, span):
    a, b = span["start"], span["end"]
    assert 0 <= a < b <= len(data)
    assert span["line"] == 1 + data.count(b"\n", 0, a)
    assert span["column"] == a - data.rfind(b"\n", 0, a)
    return data[a:b].decode()


def trace(report, data):
    """Walk complete reports against the bytes supplied to this invocation."""
    lines = data.splitlines()
    swatches = {}
    for entry in report["swatches"]:
        name = spelling(data, entry["span"])
        value = spelling(data, entry["value_span"])
        assert name == entry["name"] and value.startswith("rgb(") and value.endswith(")")
        assert entry["hex"] == "#%02X%02X%02X" % tuple(map(int, value[4:-1].split(",")))
        swatches[name] = entry["hex"]
    assert len(swatches) == report["swatch_count"]

    def paint(ink):
        assert spelling(data, ink["origin"]) == ink["name"]
        assert ink.get("hex") == swatches.get(ink["name"])
        return spelling(data, ink["span"])

    assert report["caption"] == "".join(w["text"] for w in report["words"])
    for word in report["words"]:
        token = spelling(data, word["span"])
        assert token == ("{exhibit." + word["cell"]["column"] + "}" if "cell" in word else word["text"])
    assert len(report["frames"]) == report["frame_count"]
    for number, frame in enumerate(report["frames"], 1):
        assert frame["number"] == number
        body = spelling(data, frame["span"])
        assert body.startswith("frame ") and body.endswith("}")
        assert body.splitlines()[0].endswith("fill " + paint(frame["ground"]) + " {")
        paths = set()
        for kind in ("instance", "anchor", "mark"):
            assert frame[kind + "_count"] == len(frame[kind + "s"])
            for obj in frame[kind + "s"]:
                path, parent = obj["path"], obj["parent"]
                assert path not in paths and (not parent or parent in paths)
                paths.add(path)
                name = spelling(data, obj["span"])
                expected = (parent + "." if parent else "") + name
                if "index" in obj:
                    expected += f'[{obj["index"]}]'
                    assert spelling(data, obj["repeat_span"]) == ("32" if name == "orbit" else "n")
                assert path == expected
                statement = spelling(data, obj["statement"])
                assert statement == lines[obj["span"]["line"] - 1].strip().decode()
                assert statement.startswith(("anchor " if kind == "anchor" else "") + name + " = ")
                for link in obj["links"]:
                    local = "".join(spelling(data, link["span"]).split())
                    assert link["path"] == (parent + "." if parent else "") + local
                    assert any(anchor["path"] == link["path"] for anchor in frame["anchors"])
                    assert link["span"]["line"] == obj["span"]["line"]
                if kind == "mark":
                    assert paint(obj["ink"]) in statement.split()
                    assert obj["ink"]["span"]["line"] == obj["span"]["line"]
                if kind != "instance":
                    continue
                assert spelling(data, obj["call"]) == spelling(data, obj["definition"]) == obj["part"]
                assert obj["call"]["line"] == obj["span"]["line"]
                assert lines[obj["definition"]["line"] - 1].startswith(b"part " + obj["part"].encode() + b"(")
                for arg in obj["arguments"]:
                    assert spelling(data, arg["parameter"]) == arg["name"]
                    assert arg["parameter"]["line"] == obj["definition"]["line"]
                    token = spelling(data, arg["argument"])
                    assert arg["argument"]["line"] == obj["span"]["line"]
                    if arg["kind"] == "count":
                        assert spelling(data, arg["origin"]) == str(arg["value"])
                    else:
                        assert paint(arg["value"]) == token and arg["origin"] == arg["value"]["origin"]


def paint_fields(data, report, number, path):
    """Derive the focused mark's paint sites from the full inspection and original bytes."""
    assert "paint_scope" not in report
    page, = [frame for frame in report["frames"] if frame["number"] == number]
    inks = [mark["ink"] for mark in page["marks"] if mark["path"] == path]
    if not inks:
        return {}
    ink, = inks
    sites = []
    for role, field in (("token", "span"), ("origin", "origin")):
        span = ink[field]
        readers = [{"frame": frame["number"], "path": mark["path"]}
                   for frame in report["frames"] for mark in frame["marks"]
                   if mark["ink"][field] == span]
        if sites and sites[0]["span"] == span:
            assert sites[0]["readers"] == readers
            sites[0]["roles"].append(role)
        else:
            sites.append(dict(roles=[role], spelling=spelling(data, span), span=dict(span), readers=readers))
    return {"paint_scope": dict(scope="all_frames_current_pick_and_sample", frame=number, path=path, sites=sites)}


def focus(run, data, report, number, path, *flags):
    """An exact selection keeps its ancestors and totals, without siblings or descendants."""
    page = report["frames"][number - 1]
    expected = dict(page)
    for key in ("instances", "anchors", "marks"):
        expected[key] = [obj for obj in page[key] if obj["path"] == path or
                         (key == "instances" and path.startswith(obj["path"] + "."))]
    result = run("inspect", "-", "--at", str(number), path, *flags, data=data)
    fields = paint_fields(data, report, number, path)
    assert result == {**report, "frames": [expected], **fields}, (number, path)


def point(actual, cx, cy, angle, x, y):
    s, c = math.sin(angle), math.cos(angle)
    assert abs(actual["x"] - (cx + c * x - s * y)) < 1e-7, actual
    assert abs(actual["y"] - (cy + s * x + c * y)) < 1e-7, actual


def garden_paths(n):
    yield from ("border." + side for side in ("top", "left", "right", "bottom"))
    sky = "border.night."
    yield from (f"{sky}orbit[{i}].point" for i in range(32))
    yield from (sky + name for name in ("moon", "shadow"))
    for star in ("dawn", "dusk", "north", "south"):
        yield from (sky + star + "." + side for side in ("ne", "se", "sw", "nw"))
    yield from (sky + name for name in "first second third fourth west east".split())
    for i in range(n):
        yield from (f"flower.leaf[{i}]." + name for name in PETAL)
    yield from ("flower." + name for name in "heart halo well eye pupil".split())
    yield from ("studio", "edition", "title", "event")


def garden(run, data, path):
    summary = run("check", path)
    base = run("inspect", "-", data=data)
    assert base["frame_count"] == 3 and base["swatch_count"] == 12 and "pick" not in base
    assert [p["mark_count"] for p in summary["frames"]] == [117, 149, 197]
    assert all("marks" not in p for p in summary["frames"])
    # Same-length edits allow exact comparisons of unrelated source addresses.
    curve = data.replace(b"(-46,-39)", b"(-42,-39)")
    changed = run("inspect", "-", data=curve)
    flower = next(obj for obj in base["frames"][1]["instances"] if obj["path"] == "flower")
    tint = flower["arguments"][1]["argument"]
    assert spelling(data, tint) == "rose"
    recoloured = run("inspect", "-", data=data[:tint["start"]] + b"plum" + data[tint["end"]:])
    for k, n in enumerate((6, 10, 16)):
        page = base["frames"][k]
        assert (page["width"], page["height"]) == (354, 455)
        assert (page["instance_count"], page["anchor_count"]) == (39 + n, n)
        assert [m["path"] for m in page["marks"]] == list(garden_paths(n))
        calls = page["instances"][-n:]
        new = changed["frames"][k]
        other = recoloured["frames"][k]
        assert page["anchors"] == new["anchors"] == other["anchors"]
        assert page["instances"] == new["instances"]
        if k != 1:
            assert page == other
        for i, tip in enumerate(page["anchors"]):
            name = f"flower.leaf[{i}]"
            assert tip["path"] == name + ".tip" and calls[i]["path"] == name
            assert (calls[i]["index"], calls[i]["count"], calls[i]["stretch_x"]) == (i, n, 6 / n)
            assert calls[i]["turn"] == 360 * i / n and calls[i]["stretch_y"] == 1
            angle = math.tau * i / n
            point(tip["position"], 177, 203, angle, 0, -116)
            focus(run, data, base, k + 1, tip["path"])
        painted = 0
        for j, old in enumerate(page["marks"]):
            moved, dyed = new["marks"][j], other["marks"][j]
            if old["path"].endswith(".outerLeft"):
                i = (j - 60) // len(PETAL)
                assert old["b"] == page["anchors"][i]["position"]
                for mark, x in [(old, -46), (moved, -42)]:
                    point(mark["control"], 177, 203, math.tau * i / n, x * 6 / n, -39)
                assert moved == {**old, "control": moved["control"]}
            else:
                assert old == moved
            local = old["path"].rsplit(".", 1)[-1]
            if k == 1 and old["path"].startswith("flower.leaf[") and not local.startswith("cut"):
                assert old["ink"]["origin"] == tint
                assert dyed == {**old, "ink": {**old["ink"], "name": "plum", "hex": "#49213A"}}
                painted += 1
            else:
                assert old == dyed
        assert painted == (60 if k == 1 else 0)
    for selected in ("flower", "flower.leaf[1]", "flower.leaf[1].outerLeft", "title"):
        focus(run, data, base, 3, selected)
    text = run("inspect", "-", "--at", "3", "flower.leaf[1].tip", "--text", data=data)
    assert base["caption"] in text and "rose  #B62D41" in text
    assert "Frame 3  •  197 marks  •  55 calls  •  16 anchors" in text
    assert "flower  ←  bloom" in text and "flower.leaf[1]  ←  petal" in text and "flower.leaf[1].tip  (" in text
    assert "Frame 2" not in text and "leaf[0]" not in text and "outerLeft" not in text


def wheels(run, data):
    pick = ("--pick", "exhibit", "dune")

    def reading(source, key, n, reach, site, *flags):
        report = run("inspect", "-", *flags, data=source)
        assert report["pick"] == {"name": "exhibit", "key": key, "initial": "kiln"}
        assert report["caption"].startswith(f"{site}. This wheel has {n} vanes. The recorded reach is {reach} cm.")
        row, = [r for r in report["table"]["rows"] if r["key"] == key]
        assert spelling(source, row["span"]) == key
        cells = {}
        for cell in row["cells"]:
            assert spelling(source, cell["span"]) == cell["spelling"]
            assert cell["span"]["line"] == row["span"]["line"]
            cells[cell["column"]] = {"column": cell["column"], "key": key, "span": cell["span"]}
        refs = [w["cell"] for w in report["words"] if "cell" in w]
        assert refs == [cells[col] for col in ("site", "vanes", "reach")]
        page, = report["frames"]
        tower, wheel, *sails = page["instances"]
        assert tower["path"] == "tower" and not tower["uses"]
        assert wheel["path"] == "wheel" and wheel["uses"] == [cells["vanes"]]
        count = wheel["arguments"][0]
        assert spelling(source, count["argument"]) == "exhibit.vanes"
        assert count["value"] == n and count["cell"] == cells["vanes"] and count["origin"] == count["cell"]["span"]
        hub, *tips, centre = page["anchors"]
        assert len(sails) == len(tips) == n
        assert hub["path"] == "tower.hub" and centre["path"] == "wheel.centre"
        assert hub["position"] == wheel["origin"] == centre["position"] == {"x": 202, "y": 188}
        assert [link["path"] for link in wheel["links"]] == [hub["path"]]
        paths = "sun far hill slope breeze tail tower.foot tower.left tower.right tower.brace".split()
        for i, sail in enumerate(sails):
            assert sail["path"] == f"wheel.sail[{i}]" and tips[i]["path"] == sail["path"] + ".tip"
            assert sail["uses"] == [cells["vanes"]] and sail["count"] == n
            point(tips[i]["position"], 202, 188, math.tau * i / n, 0, -125)
            paths.extend(sail["path"] + "." + name for name in "spar edge inner fold heel".split())
        paths.extend("wheel.rim wheel.washer wheel.cap wheel.axle guide stop tag title key".split())
        assert [m["path"] for m in page["marks"]] == paths
        guide, _, tag, _, _ = page["marks"][-5:]
        assert guide["a"] == tag["at"] == centre["position"] and tag["offset"] == {"x": 226, "y": 6}
        for mark in (guide, tag):
            assert [link["path"] for link in mark["links"]] == [centre["path"]]
        return report

    kiln = reading(data, "kiln", 8, 49, "Old kiln")
    dune = reading(data, "dune", 8, 52, "South dune", *pick)
    assert kiln["frames"][0]["marks"] == dune["frames"][0]["marks"]
    assert kiln["frames"][0]["anchors"] == dune["frames"][0]["anchors"]
    hub = dune["frames"][0]["instances"][1]["links"][0]["path"]
    for name in ("wheel", hub, "wheel.sail[7].tip", "tag", "wheel.centre"):
        focus(run, data, dune, 1, name, *pick)
    text = run("inspect", "-", *pick, "--at", "1", "wheel", "--text", data=data)
    assert 'Selected  exhibit = dune  •  vanes = 8  ·  reach = 52 cm  ·  site = "South dune"' in text
    assert dune["caption"] in text and "wheel  ←  rotor" in text and "wheel.sail" not in text
    reed = reading(data, "reed", 5, 34, "Reed bank", "--pick", "exhibit", "reed")
    assert reed["frames"][0]["mark_count"] == 44
    run("inspect", "-", "--pick", "exhibit", "reed", "--at", "1", "wheel.sail[7].tip",
        data=data, error="unknown_occurrence")
    # Only changing this row's count changes these blades. The tied row stays independent.
    count = dune["frames"][0]["instances"][1]["arguments"][0]["origin"]
    edit = data[:count["start"]] + b"9" + data[count["end"]:]
    reading(edit, "dune", 9, 52, "South dune", *pick)
    assert reading(edit, "kiln", 8, 49, "Old kiln")["frames"] == kiln["frames"]
    invalid = data[:count["start"]] + b"0" + data[count["end"]:]
    run("check", "-", data=invalid, error="count_range")

    # Try an independent day column in memory. Non-ASCII words before a field
    # distinguish byte offsets from character counts, including after CRLF.
    days = data.replace(b"reach cm", b"day number")
    days = days.replace(b"The recorded reach is {exhibit.reach}", "The register reads “Day {exhibit.day}”".encode())
    days = b"\xef\xbb\xbf" + b"\r\n".join(days.splitlines())
    before = run("inspect", "-", *pick, data=days)
    day, = [w["cell"] for w in before["words"] if w.get("cell", {}).get("column") == "day"]
    span = day["span"]
    assert day["key"] == "dune" and spelling(days, span) == "52"
    after = run("inspect", "-", *pick, data=days[:span["start"]] + b"53" + days[span["end"]:])
    assert "Day 52" in before["caption"] and "Day 53" in after["caption"]
    assert before["frames"] == after["frames"]
    for item in before["frames"][0]["instances"][1:]:
        assert [(cell["key"], cell["column"]) for cell in item["uses"]] == [("dune", "vanes")]

    lines = data.splitlines(keepends=True)
    row, = [line for line in lines if line.lstrip().startswith(b"dune ")]
    lines.remove(row)
    run("inspect", "-", *pick, data=b"".join(lines), error="unknown_row")
    lines.insert(next(i for i, line in enumerate(lines) if line.lstrip().startswith(b"reed ")), row)
    moved = reading(b"".join(lines), "dune", 8, 52, "South dune", *pick)
    assert [r["key"] for r in moved["table"]["rows"]] == ["dune", "reed", "kiln", "pier"]


def nested_link(run):
    data = b"""glide trial 1
part arm() {
  anchor tip = (3,4)
  shaft = line (0,0) (3,4) stroke ink width 1
}
part joint() {
  spoke = arm() at (10,2)
  pin = circle spoke . tip radius 3 fill gold
}
frame 100 90 fill paper {
  left = joint() at (10,10)
  right = joint() at (50,10)
}
say "Each pin is at the end of its own arm."
""".replace(b"\n", b"\r\n")
    result = run("inspect", "-", data=data)
    frame, = result["frames"]
    first, second = [m for m in frame["marks"] if m["path"].endswith(".pin")]
    assert first["links"][0]["span"] == second["links"][0]["span"]
    for mark, call, x in [(first, "left", 23), (second, "right", 63)]:
        link, = mark["links"]
        assert spelling(data, link["span"]) == "spoke . tip"
        assert link["path"] == call + ".spoke.tip"
        assert mark["centre"] == {"x": x, "y": 16}
        focus(run, data, result, 1, mark["path"])
        focus(run, data, result, 1, link["path"])


def guide(run):
    guide_path = EXAMPLES.parents[1] / "docs/composition.md"
    source = guide_path.read_text(encoding="utf-8").split("```text\n", 1)[1].split("```", 1)[0].encode()
    report = run("inspect", "-", data=source)
    assert report["caption"] == "Eight leaves around a gold centre."
    f, = report["frames"]
    assert (f["instance_count"], f["anchor_count"], f["mark_count"]) == (9, 8, 17)
    for i, anchor in enumerate(f["anchors"]):
        assert anchor["path"] == f"flower.petal[{i}].tip"
        t = math.radians(45 * i)
        assert abs(anchor["position"]["x"] - 72 - 48 * math.sin(t)) < 1e-9
        assert abs(anchor["position"]["y"] - 62 + 48 * math.cos(t)) < 1e-9


def check(program, folder):
    source = (EXAMPLES / "garden.glide").read_bytes()
    path = folder / "Night Garden.glide"
    path.write_bytes(source)

    def run(*args, data=b"", error=None):
        process = subprocess.run([program, *args], cwd=folder, input=data, capture_output=True, timeout=10)
        status = 2 if error == "usage" else int(error is not None)
        assert process.returncode == status, (args, process.returncode, process.stderr[:300])
        assert not (process.stdout if error else process.stderr), args
        assert path.read_bytes() == source and list(folder.iterdir()) == [path]
        output = (process.stderr if error else process.stdout).decode()
        if "--text" in args:
            if error:
                assert "[" + error + "]" in output
            return output
        result = json.loads(output)
        assert result["ok"] is (error is None)
        general = args[0] == "schema" or error in ("usage", "expected_trial")
        assert result["schema"] == ("glide/1" if general else SCHEMA)
        if error:
            assert result["diagnostics"][0]["code"] == error, (args, result)
            assert not {"frames", "words", "table", "before", "after", "changed"}.intersection(result)
        elif not general:
            actual = source if args[1] == path else data
            assert result["bytes"] == len(actual) and result["command"] == args[0]
            if args[0] == "inspect" and "--at" not in args:
                trace(result, actual)
        return result

    catalog(run("schema"))
    guide(run)
    nested_link(run)
    garden(run, source, path)
    wheels(run, (EXAMPLES / "wheels.glide").read_bytes())
    for args in [("set", path, "n", "7", "--expect", "6", "--source"),
                 ("inspect", path, "--preview", "n", "7"), ("inspect", path, "--scene", "base")]:
        run(*args, error="read_only_trial")
    run("inspect", path, "--pick", "exhibit", "dune", error="unknown_pick")
    for frame, name in [("1", "flower.leaf[6]"), ("4", "flower"), ("2", "flower.leaf[1].missing")]:
        run("inspect", path, "--at", frame, name, error="unknown_occurrence")
    run("inspect", path, "--at", "1", "missing", "--text", error="unknown_occurrence")
    for frame, name in [("0", "flower"), ("9", "flower"), ("1", "flower.leaf[01]"), ("1", "leaf[64]"),
                        ("1", "flower.*"), ("1", "flower."), ("1", ".flower")]:
        run("inspect", path, "--at", frame, name, error="usage")
    run("check", path, "--at", "1", "flower", error="usage")
    run("inspect", path, "--at", "1", "flower", "--at", "2", "flower", error="usage")
    for header in (b"glide 1", b"glide rows 1"):
        run("inspect", "-", "--at", "1", "flower", data=header + b"\n", error="expected_trial")
    print("PASS  Composition paths, shared curves, local paint, tied rows, anchor links and source preservation")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_composition.py PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-composition-") as temp:
        check(Path(sys.argv[1]).resolve(), Path(temp))
