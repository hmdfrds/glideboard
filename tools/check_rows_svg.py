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


# Twelve pixels to an em. A digit takes 0.68 of it, a space 0.38, most letters
# 0.72, an i 0.42 and an m 1.15. Round up and add one pixel on each side.
NUMBER_WIDTHS = {"0": 11, "14": 19, "0 m": 29, "2 m": 29, "5 m": 29, "63 m": 37, "0 cm": 38, "20 cm": 46,
                 "0 min": 43, "5 min": 43, "6 min": 43, "7 min": 43, "24 min": 51}


def end_numbers(drawing):
    """Text, width and position in the drawing for the low and high ends of time, then of level."""
    ends = []
    for axis in (drawing["axes"]["x"], drawing["axes"]["y"]):
        for value, place in (("low", "first"), ("high", "last")):
            text = axis[value] + (" " + axis["unit"] if axis["unit"] else "")
            ends.append((text, NUMBER_WIDTHS[text], axis[place]))
    return ends


def number_bands(drawing):
    """Beside the plot. A horizontal number is centred on its end, a vertical one keeps 12 away."""
    a, b, c, d = [width for _, width, _ in end_numbers(drawing)]
    half = (max(a, b) + 1) // 2
    return max(max(c, d) + 12, half), half


def check_ends(group, drawing, column, room):
    """Numbers stand at their own ends, clear of the ring, of each other and of the page edge."""
    left, right = number_bands(drawing)
    factor = min((room - left - right) / drawing["width"], 540 / drawing["height"])
    width, height = drawing["width"] * factor, drawing["height"] * factor
    x, y = transform(group, "translate", 2)
    assert abs(x - column - left - (room - left - right - width) / 2) < 1e-6
    numbers = group.findall(NS + "text")
    ends = end_numbers(drawing)
    assert [n.text for n in numbers] == [text for text, _, _ in ends], "numbers at the ends"
    boxes = []
    for i, (number, (_, wide, at)) in enumerate(zip(numbers, ends)):
        centre = (at * factor, height + 20) if i < 2 else (-12 - wide / 2, at * factor)
        assert number.get("font-size") == "12" and number.get("text-anchor") == "middle"
        assert abs(float(number.get("x")) - centre[0]) < 1e-6
        # The baseline is four below the middle of a digit.
        assert abs(float(number.get("y")) - centre[1] - 4) < 1e-6
        box = (centre[0] - wide / 2, centre[1] - 8, centre[0] + wide / 2, centre[1] + 8)
        # The selection ring ends 7.5 outside of a point that touches the edge.
        assert box[1] > height + 7.5 if i < 2 else box[2] < -7.5
        assert column <= x + box[0] and x + box[2] <= column + room and y + box[1] > 0
        assert all(box[0] >= b[2] or box[2] <= b[0] or box[1] >= b[3] or box[3] <= b[1] for b in boxes)
        boxes.append(box)
    return y + height + 28


def transform(element, kind, count):
    value = element.get("transform")
    match = re.fullmatch(rf"{kind}\(([^()]+)\)", value)
    assert match, value
    numbers = tuple(map(float, match[1].split()))
    assert len(numbers) == count
    return numbers


def check_readings(text, rows, selected, width):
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
    expected = " ".join([heading, *readings]) + " "
    lines = text[[item.text for item in text].index(heading) + 1:]
    if width == 960:
        assert [item.text for item in lines] == readings
        return expected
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
    return expected


def check_samples(frame, drawing, index, items, theme):
    """A measurement and its decorative strokes paint together inside the frame clip."""
    samples = [mark for mark in drawing["marks"] if mark["row"]]
    layers = [g for g in frame.findall(NS + "g") if g.get("clip-path")]
    assert len(layers) == (2 if samples else 1)
    assert all(g.get("clip-path") == f"url(#clip-{index})" for g in layers)
    if not samples:
        return
    assert frame[-1] is layers[1]
    fixed, points = (layer.find(NS + "g") for layer in layers)
    assert points.get("transform") == fixed.get("transform")
    factor, = transform(points, "scale", 1)
    clip = items[f"clip-{index}"].find(NS + "rect")
    for dimension in ("width", "height"):
        assert abs(float(clip.get(dimension)) - drawing[dimension] * factor) < 1e-6
    paper, ink, *_ = ROLES[theme]
    fills = dict(zip(("paper", "ink", "teal", "moss", "gold", "coral"), ROLES[theme]))
    assert contrast(paper, ink) >= 4.5
    assert len(points) == 2 * len(samples)
    for i, mark in enumerate(samples):
        point, rim = points[2 * i:2 * i + 2]
        suffix = f"{mark['name']}-{mark['row']}"
        assert point is items[f"mark-{index}-{suffix}"]
        assert mark["kind"] == "circle" and point.tag == NS + "circle"
        assert point.get("fill") == fills[mark["fill"]] and point.get("stroke") is None
        assert float(point.get("r")) == mark["radius"]
        centre = (mark["centre"]["x"], mark["centre"]["y"])
        assert (float(point.get("cx")), float(point.get("cy"))) == centre
        assert rim.tag == NS + "g" and rim.get("fill") == "none"
        assert set(rim.attrib) == {"transform", "fill", "aria-hidden", "pointer-events"}
        assert rim.get("aria-hidden") == "true" and rim.get("pointer-events") == "none"
        assert all("id" not in node.attrib for node in rim.iter())
        assert transform(rim, "translate", 2) == centre
        assert len(rim) == 2
        for edge, colour, thickness in zip(rim, (paper, ink), (3, 1.5)):
            assert edge.tag == NS + "circle" and edge.get("stroke") == colour
            assert len(edge) == 0 and set(edge.attrib) == {"r", "stroke", "stroke-width"}
            assert abs(float(edge.get("stroke-width")) * factor - thickness) < 1e-6
            assert abs(float(edge.get("r")) * factor - max(1.25, mark["radius"] * factor)) < 1e-6


def check_selection(frame, drawing, index, key, items, theme):
    """The selected ring sits between the fixed artwork and the measured points."""
    cues = [obj for name, obj in items.items() if name.startswith("selected-")]
    if key is None:
        assert not cues
        return
    assert len(cues) == 1 and cues[0].get("id") == f"selected-{index}-{key}"
    cue = cues[0]
    layers = frame.findall(NS + "g")
    assert len(layers) == 3 and layers[1] is cue
    assert set(cue.attrib) == {"id", "transform", "fill", "aria-hidden", "pointer-events"}
    assert cue.get("aria-hidden") == "true" and cue.get("pointer-events") == "none" and cue.get("fill") == "none"
    rings = cue.findall(NS + "circle")
    assert len(cue) == len(rings) == 2, "selection rings"
    assert all(len(r) == 0 and set(r.attrib) == {"r", "stroke", "stroke-width"} for r in rings)
    paper, ink, *_ = ROLES[theme]
    assert [r.get("stroke") for r in rings] == [paper, ink]
    assert [float(r.get("stroke-width")) for r in rings] == [5, 2.5]
    point, = [m for m in drawing["marks"] if m["row"] == key]
    factor, = transform(layers[0].find(NS + "g"), "scale", 1)
    cx, cy = transform(cue, "translate", 2)
    assert abs(cx - point["centre"]["x"] * factor) < 1e-6
    assert abs(cy - point["centre"]["y"] * factor) < 1e-6
    assert all(abs(float(r.get("r")) - (point["radius"] * factor + 5)) < 1e-6 for r in rings)


def plot_limits(run):
    """A full expansion and extreme frame scales retain both outlines."""
    def plot(rows, size, axis, radius, fixed=""):
        return (f"glide rows 1\nrows pond(level m) {{\n{rows}\n}}\npick now from pond at a0\n"
                f"frame {size} {size} {{\n u = scale {axis}\n{fixed}"
                f" each r in pond {{\n dot = circle (u(r.level),u(r.level)) radius {radius} fill ink select now\n"
                " }\n}\nsay \"{now.level}\"").encode()

    dense = "\n".join(f" a{i} {i}" for i in range(64))
    # 7 shared items plus a row, cell and visible point per key leave room for 825 lines.
    lines = "".join(f" l{i} = line (10,1) (10,9) stroke ink width 1\n" for i in range(825))
    for source, count in [
        (plot(dense, "100", "0..63 m to 10..90", "2", lines), 64),
        (plot(" a0 1", "0.002", "0..2 m to 0..0.002", "0.001"), 1),
        (plot(" a0 1", "1000000", "0..2 m to 0..1000000", "0.001"), 1),
    ]:
        drawing, = json.loads(run("inspect", source))["frames"]
        assert sum(bool(m["row"]) for m in drawing["marks"]) == count
        for width in (320, 1600):
            raw = run("render", source, "--width", str(width), "--theme", "light")
            root = page(raw, width, "light")
            items = {e.get("id"): e for e in root.iter() if e.get("id")}
            frame, = [g for g in root.findall(NS + "g") if g.find(NS + "defs") is not None]
            check_samples(frame, drawing, 0, items, "light")
            check_selection(frame, drawing, 0, "a0", items, "light")
            check_ends(frame, drawing, 24, width - 48)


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
        table = check_readings(text, observed["table"]["rows"], key, width)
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
        paper = ROLES[theme][0]
        for item in root.iter(NS + "text"):
            assert contrast(paper, item.get("fill")) >= 4.5
            assert 0 < float(item.get("y")) < int(root.get("height"))
        items = {element.get("id"): element for element in root.iter() if element.get("id")}
        frames = [g for g in root.findall(NS + "g") if g.find(NS + "defs") is not None]
        assert len(frames) == len(observed["frames"]) == 2
        positions = [transform(f, "translate", 2) for f in frames]
        if width == 320:
            assert positions[1][1] > positions[0][1]
        else:
            assert positions[1][0] > positions[0][0] and positions[0][1] == positions[1][1]
        expected = set()
        description = f"Observations · {theme.title()} {title} {observed['caption']} "
        for index, frame in enumerate(observed["frames"]):
            check_samples(frames[index], frame, index, items, theme)
            description += "Drawing. "
            for mark in frame["marks"]:
                suffix = "-" + mark["row"] if mark["row"] else ""
                mid = f"mark-{index}-{mark['name']}{suffix}"
                expected.add(mid)
                description += mark["name"] + suffix + ". "
        # An author can also write a mark name in the caption or a note.
        axes = observed["frames"][1]["axes"]
        assert not frames[0].findall(NS + "text")
        words, = [t for t in text if t.text in (axes["x"]["label"], axes["x"]["label"].split("  ·  ")[0])]
        column = int(words.get("x"))
        assert column == 24 if width == 320 else column > 264
        bottom = check_ends(frames[1], observed["frames"][1], column, width - 24 - column)
        assert float(words.get("y")) - 14 >= bottom
        if width == 960:
            heights = [float(f.find(NS + "rect").get("height")) for f in frames]
            assert abs(heights[0] - heights[1]) < 1.5
        description += axes["x"]["label"] + " " + axes["y"]["label"] + " "
        description += "".join(n["message"] + " " for n in observed["notices"])
        assert desc == description + table, desc
        assert expected == {key for key in items if key.startswith("mark-")}
        check_selection(frames[1], observed["frames"][1], 1, None if hidden else key, items, theme)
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
    # docs/words-or-drawing.md copies these readings into a table of its own (#275).
    # The whole block is compared, so a wrong heading or an extra row fails too.
    copied = "\n| Visit | Day | Height |\n|---|---:|---:|\n"
    for visit in json.loads(run("inspect", plant))["table"]["rows"]:
        day, height = visit["cells"][:2]
        copied += f"| {visit['key']} | {day['value']} | {height['value']} {height['unit']} |\n"
    assert copied + "\n" in (ROOT / "docs" / "words-or-drawing.md").read_text("utf-8"), copied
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
    check(source.replace(b'say "At ', b'say "dot-go. At '), "now", "wait", 320, "light")
    # Only the range changes here. Its number follows, and so does each point.
    wider = source.replace(b"0..5 min", b"0..6 min")
    for width in (320, 960):
        marks, data = check(wider, "now", "wait", width, "light")
        assert marks["mark-1-dot-wait"].get("cx") == "200"
        assert b">6 min</text>" in data and b">5 min</text>" not in data
        group, = [g for g in page(data, width, "light").findall(NS + "g") if g.find(NS + "text") is not None]
        drawing = json.loads(run("inspect", wider))["frames"][1]
        column = 24 if width == 320 else 534
        check_ends(group, drawing, column, width - 24 - column)
        low, high = group.findall(NS + "text")[:2]
        low.text, high.text = high.text, low.text
        try:
            check_ends(group, drawing, column, width - 24 - column)
        except AssertionError as error:
            assert error.args == ("numbers at the ends",)
        else:
            raise AssertionError("Swapped numbers passed.")
    # Beside the lock this plot would have 212 of its own and one with close ends no numbers.
    # Both get the full width below the lock.
    for size, ends in ((b"154 220", b"10..144"), (b"310 220", b"100..140")):
        slim = source.replace(b"frame 310 220", b"frame " + size).replace(b"20..290", ends)
        data = run("render", slim, "--width", "960", "--theme", "dark")
        frames = [g for g in page(data, 960, "dark").findall(NS + "g") if g.find(NS + "defs") is not None]
        assert transform(frames[1], "translate", 2)[1] > transform(frames[0], "translate", 2)[1] + 400
        check_ends(frames[1], json.loads(run("inspect", slim))["frames"][1], 24, 912)
    # These ends touch at any width. The plot stays beside the lock and uses the whole column, as it did before.
    data = run("render", source.replace(b"190..10", b"100..95"), "--width", "960", "--theme", "light")
    frames = [g for g in page(data, 960, "light").findall(NS + "g") if g.find(NS + "defs") is not None]
    assert [transform(g, "translate", 2)[0] for g in frames] == [24, 571]
    assert all(g.find(NS + "text") is None for g in frames)
    # Without room between its ends, or with an end outside, the words stay alone.
    for scale in (b"5..5.001 min to 290..290.001", b"0..6 min to 20..360"):
        data = run("render", source.replace(b"0..5 min to 20..290", scale), "--width", "320", "--theme", "light")
        root = page(data, 320, "light")
        assert all(g.find(NS + "text") is None for g in root.findall(NS + "g"))
        assert b">level  0 to 5 m" in data and b"left to right" in data
    # On ink the unselected go point needs paper between its fill and the bed.
    each = b"  each row in lock {"
    bed = source.replace(each, b"  bed = rect (260,20) (305,75) fill ink\n" + each)
    tangent = source.replace(b"20..290", b"20..304")
    near = edit("time", b"4.844").replace(b"radius 6 fill ink select", b"radius 1 fill ink select")
    for theme in ("light", "dark"):
        marks, data = check(bed, "now", "wait", 960, theme)
        point = marks["mark-1-dot-go"]
        assert marks["mark-1-bed"].get("fill") == point.get("fill") == ROLES[theme][1]
        assert (point.get("cx"), point.get("cy")) == ("290", "46")
        # The wrong stroke still has the right colour, size and location.
        root = page(data, 960, theme)
        frame = [g for g in root.findall(NS + "g") if g.find(NS + "defs") is not None][1]
        items = {e.get("id"): e for e in frame.iter() if e.get("id")}
        drawing = json.loads(run("inspect", bed))["frames"][1]
        points = frame[-1].find(NS + "g")
        idx = list(points).index(items["mark-1-dot-go"])
        check_samples(frame, drawing, 1, items, theme)
        rim = points[idx + 1]
        place = rim.get("transform")
        # Same numbers and prefix length as translate(290 46), wrong operation.
        rim.set("transform", place.replace("translate(", "scale(    "))
        try:
            check_samples(frame, drawing, 1, items, theme)
        except AssertionError as error:
            assert error.args == (rim.get("transform"),)
        else:
            raise AssertionError("A scaled rim passed as a translation.")
        rim.set("transform", place)
        rim[0].set("stroke-opacity", "0")
        try:
            check_samples(frame, drawing, 1, items, theme)
        except AssertionError:
            pass
        else:
            raise AssertionError("An invisible rim passed the ink-bed check.")
        marks, _ = check(tangent, "now", "wait", 320, theme)
        point = marks["mark-1-dot-go"]
        assert float(point.get("cx")) + float(point.get("r")) == 310
        # The neighbour lies on the selection ring. The numbers leave 209 px to the plot.
        marks, _ = check(near, "now", "wait", 320, theme)
        selected, neighbour = marks["mark-1-dot-wait"], marks["mark-1-dot-go"]
        assert selected.get("cy") == neighbour.get("cy") and float(selected.get("r")) == 1
        distance = (float(neighbour.get("cx")) - float(selected.get("cx"))) * 209 / 310
        ring = marks["selected-1-wait"].find(NS + "circle")
        assert abs(distance - float(ring.get("r"))) < 0.05
    plot_limits(run)
    assert not list(folder.iterdir())
    print(f"PASS  {calls} observation inspections and SVG exports, both themes, ink edges and scale limits.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_rows_svg.py PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-observation-svg-") as temp:
        verify(Path(sys.argv[1]).resolve(), Path(temp))
