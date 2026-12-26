"""Compare the compiled observation export with the model and independent coordinates."""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from check_svg import NS, ROLES, contrast, page

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples" / "observations"
PICTURES = ROOT / "docs" / "design" / "pictures"


def check_readings(text, desc, rows, selected, width):
    """Both fixtures have two measurements and one literal annotation per row."""
    headings, measurements, notes, readings = [], [], [], []
    for row in rows:
        key = row["key"]
        label = "Selected · " + key if key == selected else key
        first, second, note = row["cells"]
        assert first["kind"] == second["kind"] == "number" and note["kind"] == "text"
        pair = [f"{c['column']} = {c['value']}" + (" " + c["unit"] if c["unit"] else "")
                for c in (first, second)]
        quoted = note["column"] + " = " + json.dumps(note["value"], ensure_ascii=False)
        headings.append(label)
        measurements.append(pair)
        notes.append(quoted)
        readings.append(label + "    " + "  ·  ".join([*pair, quoted]))

    heading = f"Readings · {len(rows)} rows"
    assert " ".join([heading, *readings]) in desc
    lines = text[[item.text for item in text].index(heading) + 1:]
    if width == 960:
        assert [item.text for item in lines] == readings
        return
    starts = [i for i, item in enumerate(lines) if item.get("font-weight") == "600"]
    assert starts[0] == 0 and [lines[i].text for i in starts] == headings
    for start, end, pair, note in zip(starts, starts[1:] + [len(lines)], measurements, notes):
        body = [item.text for item in lines[start + 1:end]]
        if body[0] == "  ·  ".join(pair):
            body = body[1:]
        else:
            assert body[:2] == pair
            body = body[2:]
        assert "".join(body) == note, body


def verify(program, folder):
    calls = 0

    def run(command, data, *flags):
        nonlocal calls
        calls += 1
        proc = subprocess.run([program, command, "-", *flags], input=data, cwd=folder,
                              capture_output=True, timeout=20)
        assert proc.returncode == 0 and proc.stderr == b"", (flags, proc.stderr[:300])
        return proc.stdout

    def check(source, name, key, width, theme, *, hidden=False):
        pick = ("--pick", name, key)
        observed = json.loads(run("inspect", source, *pick))
        assert observed["ok"] and observed["pick"]["key"] == key
        data = run("render", source, *pick, "--width", str(width), "--theme", theme)
        root = page(data, width, theme)
        title = root.findtext(NS + "title")
        desc = root.findtext(NS + "desc")
        text = list(root.iter(NS + "text"))
        labels = [part.text for part in text]
        assert title == f"{observed['table']['name']} · {name} = {key}"
        assert title in labels and title in desc and observed["caption"] in desc
        check_readings(text, desc, observed["table"]["rows"], key, width)
        visible = re.sub(r"\s+", "", "".join(labels))
        assert "Selected·" + key in visible
        assert re.sub(r"\s+", "", observed["caption"]) in visible
        for notice in observed["notices"]:
            assert notice["message"] in desc
            assert re.sub(r"\s+", "", notice["message"]) in visible
        for axis in observed["frames"][1]["axes"].values():
            extent = f"{axis['column']}  {axis['low']} to {axis['high']}"
            if axis["unit"]:
                extent += " " + axis["unit"]
            label = extent + "  ·  " + axis["direction"]
            assert label == axis["label"] and label in desc
            if label not in labels:
                assert width == 320 and labels[labels.index(extent) + 1] == axis["direction"]
        paper, ink, *_ = ROLES[theme]
        for item in root.iter(NS + "text"):
            assert contrast(paper, item.get("fill")) >= 4.5
            assert 0 < float(item.get("y")) < int(root.get("height"))
        items = {element.get("id"): element for element in root.iter() if element.get("id")}
        frames = [g for g in root.findall(NS + "g") if g.find(NS + "defs") is not None]
        assert len(frames) == len(observed["frames"]) == 2
        positions = [tuple(map(float, f.get("transform")[10:-1].split())) for f in frames]
        if width == 320:
            assert positions[1][1] > positions[0][1]
        else:
            assert positions[1][0] > positions[0][0] and positions[0][1] == positions[1][1]
        expected = set()
        for index, frame in enumerate(observed["frames"]):
            for mark in frame["marks"]:
                suffix = "-" + mark["row"] if mark["row"] else ""
                mid = f"mark-{index}-{mark['name']}{suffix}"
                expected.add(mid)
                if mark["row"]:
                    item = items[mid]
                    assert item.tag == NS + "circle" and item.get("stroke") == ink
                    assert float(item.get("cx")) == mark["centre"]["x"]
                    assert float(item.get("cy")) == mark["centre"]["y"]
        assert expected == {key for key in items if key.startswith("mark-")}
        cues = [obj for name, obj in items.items() if name.startswith("selected-")]
        if hidden:
            assert not cues
        else:
            assert len(cues) == 1 and cues[0].get("id") == "selected-1-" + key
            order = list(frames[1].iter())
            assert all(order.index(cues[0]) < order.index(obj)
                       for name, obj in items.items() if name.startswith("mark-1-")
                       and obj.tag == NS + "circle")
            rings = cues[0].findall(NS + "circle")
            assert [r.get("stroke") for r in rings] == [paper, ink]
            assert float(rings[0].get("stroke-width")) > float(rings[1].get("stroke-width")) >= 2
            point, = [m for m in observed["frames"][1]["marks"] if m["row"] == key]
            factor = float(frames[1].find(NS + "g").find(NS + "g").get("transform")[6:-1])
            cx, cy = map(float, cues[0].get("transform")[10:-1].split())
            assert abs(cx - point["centre"]["x"] * factor) < 1e-6
            assert abs(cy - point["centre"]["y"] * factor) < 1e-6
        return items, data

    source = (EXAMPLES / "lock.glide").read_bytes()
    plant = (EXAMPLES / "basil.glide").read_bytes()
    for theme in ("light", "dark"):
        for width in (320, 960):
            marks, _ = check(source, "now", "wait", width, theme)
            assert marks["mark-0-boat"].get("y1") == "180" and marks["mark-1-dot-wait"].get("cy") == "46"
            marks, _ = check(plant, "visit", "week", width, theme)
            assert marks["mark-0-tip"].get("cy") == "143"
            assert marks["mark-1-measurement-week"].get("cx") == "152"
    # The gallery is reproducible output of this command. A change to an
    # axis label or a layout needs the corresponding reviewed still.
    for original, name, key, theme, width, image in (
        (source, "now", "wait", "light", 960, "lock-wait"),
        (source, "now", "enter", "dark", 960, "lock-enter"),
        (plant, "visit", "week", "dark", 960, "basil-week"),
        (plant, "visit", "last", "light", 320, "basil-last"),
    ):
        rendered = run("render", original, "--pick", name, key, "--theme", theme, "--width", str(width))
        assert rendered == (PICTURES / (image + ".svg")).read_bytes(), image
    observed = json.loads(run("inspect", source))
    row, = [r for r in observed["table"]["rows"] if r["key"] == "wait"]

    def edit(column, replacement):
        span, = [c["span"] for c in row["cells"] if c["column"] == column]
        a, b = span["start"], span["end"]
        assert source[a:b] == b"4"
        return source[:a] + replacement + source[b:]

    lower = edit("level", b"3.5")
    marks, _ = check(lower, "now", "wait", 960, "light")
    assert marks["mark-0-boat"].get("y1") == "197" and marks["mark-1-dot-wait"].get("cy") == "64"
    for key in ("go", "wait"):
        check(edit("time", b"5"), "now", key, 320, "dark")
    marks, _ = check(edit("time", b"6"), "now", "wait", 960, "dark", hidden=True)
    assert "mark-1-dot-wait" not in marks
    escaped = source.replace(b"Upper open", b'<script> & {now.level}').replace(b"fill ink select", b"fill paper select")
    marks, data = check(escaped, "now", "go", 320, "light")
    assert b"&lt;script&gt; &amp;" in data and b"<script>" not in data
    assert marks["mark-1-dot-go"].get("fill") == ROLES["light"][0]
    hostile = json.dumps('Open  ·  level = 99 m & "x" \\ <tag>', ensure_ascii=False).encode()
    check(source.replace(b'"Upper open"', hostile), "now", "go", 320, "dark")
    check(plant, "visit", "last", 320, "light")
    empty = source.replace(b"0..5 min to", b"6..7 min to")
    check(empty, "now", "wait", 320, "light", hidden=True)
    reverse = source.replace(b"20..290", b"290..20").replace(b"190..10", b"10..190")
    check(reverse, "now", "wait", 960, "dark")
    # At 320 px the adjacent dot is about 6 px from the selected centre.
    near = edit("time", b"4.875").replace(b"radius 6 fill ink select", b"radius 1 fill ink select")
    marks, _ = check(near, "now", "wait", 320, "dark")
    assert float(marks["mark-1-dot-wait"].get("r")) == 1
    assert not list(folder.iterdir())
    print(f"PASS  {calls} observation inspections and SVG exports, two subjects, two widths and both themes.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_rows_svg.py PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-observation-svg-") as temp:
        verify(Path(sys.argv[1]).resolve(), Path(temp))
