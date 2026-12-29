"""Compare the real CLI, printed grid and transcript with a fixed ten-setting answer key."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

sys.dont_write_bytecode = True
from check_art_svg import NS, PALETTE, coords, frame_checks
from check_composition import EXAMPLES, SCHEMA, paint_fields, spelling
from check_conditions import span
from static_svg import static_svg

# Independently transcribed from the 38–45 m example in docs/design/language.md.
# Current input, class, nearest change, nearest guarantee, nearest impossibility.
KEY = [
    ("38", "all",  "39",    "38", "46"),
    ("39", "some", "38",    "38", "46"),
    ("40", "some", "38",    "38", "46"),
    ("41", "some", "38",    "38", "46"),
    ("42", "some", "38 46", "38", "46"),
    ("43", "some", "46",    "38", "46"),
    ("44", "some", "46",    "38", "46"),
    ("45", "some", "46",    "38", "46"),
    ("46", "none", "45",    "38", "46"),
    ("47", "none", "45",    "38", "47"),
]
GOALS = {"change": "Find a different class", "all": "Find where all qualify", "none": "Find where none qualify"}
GRID = [r[0] for r in KEY]
CLASSES = [r[1] for r in KEY]
YARD_CLASSES = ["all"] + ["some"] * 8 + ["none"]
COMPARE = ("--compare", "coverage", "change")


def reject(reason, check, *args):
    """A negative control must fail for the intended reason."""
    try:
        check(*args)
    except AssertionError as error:
        assert str(error) == reason, error
    else:
        raise AssertionError(f"missed {reason}")


def scale_check(report, current, y, centre):
    """Require the printed number, tick centre and moving marker to agree."""
    page, = report["frames"]
    marks = {m["path"]: m for m in page["marks"]}
    for i, value in enumerate(GRID):
        x = 25 + i * 30
        tick, label = marks[f"tick{value}.notch"], marks["label" + value]
        assert tick["a"] == dict(x=x, y=y-7) and tick["b"] == dict(x=x, y=y+7)
        assert [link["path"] for link in label["links"]] == [f"tick{value}.centre"]
        assert label["text"] == value and label["at"] == dict(x=x, y=y)
        if label["offset"] != dict(x=0, y=30):
            raise AssertionError(f"displaced label {value}")
        if str(current) == value:
            assert marks[centre]["centre"] == label["at"]
    assert str(current) in GRID


def reject_drift(data, inspect, y, centre):
    # One unit of horizontal drift keeps the words and their order intact.
    before = b'tick46.centre offset (0,30)'
    assert data.count(before) == 1
    changed = data.replace(before, b'tick46.centre offset (1,30)')
    reject("displaced label 46", scale_check, inspect(changed), 42, y, centre)


def evidence(data, report, current, result, key="park"):
    scale_check(report, current, 218, "marker.dot")
    q = report["classification"]
    assert q["name"] == "coverage" and q["inclusive"] is True and q["result"] == result
    statement = span(data, "classify coverage = view.low .. view.high >= ribbon")
    assert q["statement"] == statement and q["span"] == span(data, "coverage", statement["start"])
    assert q["operator"] == ">=" and q["operator_span"] == span(data, ">=", statement["start"])
    assert report["pick"] == dict(name="view", initial="park", key=key)
    pos = span(data, "  " + key + " ")["end"]
    values = {"park": ("38", "45"), "yard": ("38", "46"), "fog": ("_", "45")}
    for col, token in zip(("low", "high"), values[key]):
        cell = dict(key=key, column=col, span=span(data, token, pos))
        pos = cell["span"]["end"]
        kind, value = ("missing", None) if token == "_" else ("number", token)
        assert q[col] == dict(source="pick", span=span(data, "view." + col, statement["start"]),
                              cell=cell, unit="m", kind=kind, value=value)
    site = span(data, "ribbon", statement["start"])
    drive = dict(name="ribbon", span=site, declaration=span(data, "ribbon", data.index(b"drive ")))
    assert q["input"] == dict(source="drive", span=site, drive=drive, kind="number", unit="m", value=current)
    assert report["sample"]["span"] == drive["declaration"] and report["sample"]["input"] == current


def expected(current, goal, best, classes=CLASSES, grid=GRID):
    i = grid.index(current)
    rows = []
    for j, (value, state) in enumerate(zip(grid, classes)):
        matches = state != classes[i] if goal == "change" else state == goal
        rows.append(dict(value=value, result=state, distance=abs(i - j), matches=matches))
    distance = abs(i - grid.index(best[0])) if best else None
    return dict(name="coverage", goal=goal, drive="ribbon", unit="m", current=current,
                result=classes[i], complete=True, checked=len(grid), distance=distance, nearest=best, rows=rows)


def check_table(report, answer, temporary=True):
    table = report["comparison"]
    assert table == answer, "wrong comparison table"
    assert table["complete"] is True and report["sample"]["temporary"] is temporary
    assert type(report["sample"]["steps"]) is int and report["sample"]["steps"] == table["checked"] == len(table["rows"])
    assert type(table["checked"]) is int
    if table["nearest"]:
        assert type(table["distance"]) is int, "invalid distance type"
    else:
        assert table["distance"] is None
    assert all(type(r["distance"]) is int and type(r["matches"]) is bool for r in table["rows"])


def check_signed(data, report, answer):
    check_table(report, answer, temporary=False)
    start = data.index(b"classify ")
    for key, raw, value in (("low", "-0.500 m", "-0.5"), ("high", "-0.001 m", "-0.001")):
        operand = report["classification"][key]
        assert operand == dict(source="literal", span=span(data, raw, start), value=value,
                               unit="m", kind="number"), "wrong signed endpoint"
        assert spelling(data, operand["span"]) == raw


def print_key(a):
    current, n = a["current"], a["distance"]
    heading = f"Start · ribbon at {current} m · {a['result']} qualify. {GOALS[a['goal']]}."
    if n is None:
        heading += " No setting matches."
    else:
        values = " and ".join(v + " m" for v in a["nearest"])
        steps = "already satisfied" if not n else "1 step" if n == 1 else f"{n} steps"
        heading += f" Nearest {values} · {steps}."
    heading += f" Checked all {a['checked']} settings."
    lines, cells = [], ["Value", "Class", "Steps", "Goal"]
    for row in a["rows"]:
        v, state, d = row["value"], row["result"], row["distance"]
        tag = "Best" if v in a["nearest"] else "Yes" if row["matches"] else "No"
        lines.append(f"  {v} m · {state} · {d} {'step' if d == 1 else 'steps'} · {tag}")
        cells.extend([v, state, str(d), tag])
    return heading, lines, cells


def current_class(report):
    q = report["classification"]
    low, high = q["low"]["value"], q["high"]["value"]
    word = {"all": "All", "some": "Some", "none": "No"}[report["comparison"]["result"]]
    return f"coverage · {low} m to {high} m · >= {report['sample']['input']} m. {word} values qualify."


def marker_focus(data, whole, focused):
    # A full result has the right answer too. Only the marker's ancestry belongs here.
    page, = whole["frames"]
    dot, = [m for m in page["marks"] if m["path"] == "marker.dot"]
    marker, = [i for i in page["instances"] if i["path"] == "marker"]
    selection = dict(page, marks=[dot], instances=[marker], anchors=[])
    fields = paint_fields(data, whole, 1, "marker.dot")
    assert focused == dict(whole, frames=[selection], **fields), "wrong occurrence"


def check_text(transcript, report, heading, lines):
    key = report["pick"]["key"]
    assert any(line.startswith(f"Selected  view = {key}  •") for line in transcript)
    assert report["caption"] in transcript and report["sample"]["reading"] in transcript
    assert transcript.count(heading) == 1
    first = transcript.index(heading) + 1
    assert transcript[first - 3:first - 1] == [report["caption"], current_class(report)], "wrong transcript reading"
    assert transcript.count(current_class(report)) == 1
    assert transcript[first:first + len(lines)] == lines, "wrong transcript rows"
    return first


def heading_nodes(root):
    # svg_words preserves spaces at each wrap. Read the bold lines between
    # the drawing and grid, independently of the accessible description.
    children = list(root)
    frame = root.find(f"{NS}g[@id='frame-1']")
    table = root.find(f"{NS}g[@id='comparison']")
    between = children[children.index(frame) + 1:children.index(table)]
    return [t for t in between if t.tag == NS + "text" and t.get("font-weight") == "600"]


def cell_nodes(root):
    table, = root.findall(f".//{NS}g[@id='comparison']")
    return list(table.iter(NS + "text"))


def check_positions(root, cells, width, theme):
    """Match each four-cell row to its rule and reserve space for the printed text."""
    height = int(root.attrib["height"])
    assert root.get("width") == str(width) and root.get("viewBox") == f"0 0 {width} {height}"
    assert 320 <= width <= 1600 and 0 < height <= 16384
    table, = root.findall(f"{NS}g[@id='comparison']")
    assert table.attrib == {"id": "comparison"}, "hidden comparison"
    assert root[2].get("fill") == PALETTE[theme]["paper"]
    assert cells[:4] == ["Value", "Class", "Steps", "Goal"] and len(cells) % 4 == 0
    assert [n.text for n in cell_nodes(root)] == cells, "wrong printed cells"
    assert len(table) == 5 * (len(cells) // 4)
    span = min(width - 48, 620)
    edges = [24 + span * percent // 100 for percent in (0, 39, 61, 82, 100)]
    size = 12 if width - 48 < 420 else 16
    shifts = {"transform", "style", "dx", "dy", "text-anchor", "textLength", "opacity", "display", "visibility", "clip-path", "mask"}
    assert all(shifts.isdisjoint(n.attrib) for n in (root, table))
    note = root[list(root).index(table) - 1]
    assert note.tag == NS + "text"
    bottom = int(note.attrib["y"]) + 8
    for start in range(0, len(table), 5):
        rule, *row = table[start:start + 5]
        y = int(row[0].attrib["y"])
        top = y - size - 5
        assert rule.tag == NS + "path" and rule.get("d") == f"M24 {top} h{span}"
        assert shifts.isdisjoint(rule.attrib) and bottom <= top, "overlapping comparison rows"
        strong = start == 0 or row[-1].text == "Best"
        ink = PALETTE[theme]["teal" if strong else "ink"]
        assert rule.get("stroke") == ink and rule.get("stroke-opacity") == ("0.32" if strong else "0.12")
        bottom = y + 10
        for col, node in enumerate(row):
            assert node.tag == NS + "text" and not len(node)
            assert set(node.attrib) == {"x", "y", "font-size", "font-weight", "fill",
                                        "{http://www.w3.org/XML/1998/namespace}space"}
            assert node.get("fill") == ink, "wrong cell ink"
            assert node.get("font-weight") == ("600" if strong else "400")
            assert node.get("y") == str(y), "misaligned comparison cell"
            assert node.get("x") == str(edges[col]) and node.get("font-size") == str(size)
            # Conservative hundredths of an em for this table's ASCII vocabulary.
            advance = sum(68 if c.isdigit() else 115 if c == "-" else 42 if c == "."
                          else 90 if c.isupper() else 75 for c in node.text)
            assert size * advance <= 100 * (edges[col + 1] - edges[col] - 4), "wide comparison cell"
    assert bottom <= height, "clipped comparison table"


def shift_best(root, cells, width, theme):
    """Keep both ties in the text and description but put the second on the first row."""
    check_positions(root, cells, width, theme)
    shifted = ET.fromstring(ET.tostring(root))
    first, second = (node for node in cell_nodes(shifted) if node.text == "Best")
    assert int(first.attrib["y"]) < int(second.attrib["y"])
    second.set("y", first.attrib["y"])
    reject("misaligned comparison cell", check_positions, shifted, cells, width, theme)
    hidden = ET.fromstring(ET.tostring(root))
    hidden.find(f"{NS}g[@id='comparison']").set("opacity", "0")
    reject("hidden comparison", check_positions, hidden, cells, width, theme)
    blank = ET.fromstring(ET.tostring(root))
    cell_nodes(blank)[-1].set("fill", PALETTE[theme]["paper"])
    reject("wrong cell ink", check_positions, blank, cells, width, theme)


def large_table(run):
    """Only the second setting equals the point interval. Its neighbours tie."""
    drive = "ribbon" + "W" * 58
    data = f"""glide trial 1
drive {drive} = -999999.998 m in -999999.999..-999999.936 m step 0.001 m
classify coverage = -999999.998 m .. -999999.998 m == {drive}
frame 20 20 fill paper {{
 dot = circle (5,5) radius 1 fill ink
}}
say "Signed grid."
""".encode()
    grid = [f"-999999.{999 - i}".rstrip("0") for i in range(64)]
    answer = expected(grid[1], "change", [grid[0], grid[2]], ["none", "all"] + ["none"] * 62, grid)
    answer["drive"] = drive
    args = ("--sample", drive, grid[1], *COMPARE)
    check_table(run("inspect", *args, source=data, stdin=True), answer)
    heading, lines, cells = print_key(answer)
    heading = heading.replace("ribbon", drive, 1)
    transcript = run("inspect", *args, "--text", source=data, stdin=True)
    first = transcript.index(heading) + 1
    assert transcript[first:first + 64] == lines
    for width in (320, 1600):
        for theme in ("light", "dark"):
            output = run("render", *args, "--width", str(width), "--theme", theme, source=data, stdin=True)
            root = ET.fromstring(output)
            assert "".join(t.text for t in heading_nodes(root)) == heading
            desc = root.findtext(NS + "desc")
            assert heading in desc and " ".join(cells) in desc
            shift_best(root, cells, width, theme)
    extra = data.replace(b"-999999.936", b"-999999.935")
    for verb in ("inspect", "render"):
        run(verb, *args, source=extra, stdin=True, error="comparison_limit")


def _label_panels(root):
    frame, = root.findall(f"{NS}g[@id='frame-1']")
    _, ground, clip = frame
    # The scaled geometry comes first, then each opaque panel and its text.
    return ground, {text.attrib["data-path"]: panel
                    for panel, text in zip(clip[1::2], clip[2::2])}


def check_backings(root, report, width):
    """All ten numbers share a baseline. A later panel must leave earlier ones clear."""
    page, = report["frames"]
    ground, panels = _label_panels(root)
    frame_width, = coords(ground, "width")
    assert 0 < frame_width <= width - 48
    scale = frame_width / page["width"]
    marks = {mark["path"]: mark for mark in page["marks"]}
    right = 0
    for value in GRID:
        panel = panels["label" + value]
        assert panel.tag == NS + "rect" and panel.get("fill") == ground.get("fill")
        assert set(panel.attrib) == {"x", "y", "width", "height", "fill"}
        left, panel_width = coords(panel, "x", "width")
        centre = scale * marks[f"tick{value}.notch"]["a"]["x"]
        assert left < centre < left + panel_width <= frame_width
        assert right <= left, f"overlapping backing for label{value}"
        right = left + panel_width


def corrupt_backing(root, report, width):
    changed = ET.fromstring(ET.tostring(root))
    ground, panels = _label_panels(changed)
    panels["label47"].set("x", "0")
    panels["label47"].set("width", ground.attrib["width"])
    reject("overlapping backing for label47", check_backings, changed, report, width)


def visible_reading(root, report, width, theme, heading):
    """Read the direct text lines on either side of the kite, including their ink and position."""
    frame, = root.findall(f"{NS}g[@id='frame-1']")
    table, = root.findall(f"{NS}g[@id='comparison']")
    children = list(root)
    before = iter(children[3:children.index(frame)])
    after = iter(children[children.index(frame) + 1:children.index(table)])
    ink = PALETTE[theme]["ink"]

    def block(nodes, expected, size, weight, top, colour=ink):
        seen = ""
        while len(seen) < len(expected):
            node = next(nodes, None)
            assert node is not None and node.tag == NS + "text" and not len(node) and node.text, "lost reading"
            assert node.get("fill") == colour, "wrong reading ink"
            assert node.attrib == {"x": "24", "y": str(top + size), "font-size": str(size),
                                   "font-weight": str(weight), "fill": colour,
                                   "{http://www.w3.org/XML/1998/namespace}space": "preserve"}, "misplaced reading"
            top += size + 8
            seen += node.text
            assert expected.startswith(seen), "wrong visible reading"
        return top

    pick, q = report["pick"], report["classification"]
    top = block(before, "Illustration · " + theme.title(), 14, 600, 16, PALETTE[theme]["teal"])
    top = block(before, "sky · view = " + pick["key"], 20, 600, top)
    top = block(before, f"low = {q['low']['value']} m  ·  high = {q['high']['value']} m", 15, 400, top)
    top = block(before, report["sample"]["reading"], 15, 600, top)
    top = block(before, report["caption"], 18, 400, top)
    top = block(before, current_class(report), 16, 600, top)
    assert next(before, None) is None and frame.get("transform").endswith(f" {top + 14})")
    # This 320 by 264 drawing occupies 224.4 points at 320 and the 540-point cap at 960.
    drawing = {320: 225, 960: 540}[width]
    top = block(after, heading, 17, 600, top + 14 + drawing + 20)
    note = "Value in m. Steps from the current input. Best marks each nearest match."
    block(after, note, 14, 400, top)
    assert next(after, None) is None, "extra reading"


def printed(svg, report, width, theme, heading, cells):
    root = ET.fromstring(svg)
    assert root.tag == NS + "svg" and root.get("width") == str(width)
    assert root[2].get("fill") == PALETTE[theme]["paper"] and root.get("aria-describedby") == "desc"
    assert f"view = {report['pick']['key']} · " in root.findtext(NS + "title")
    desc = root.find(NS + "desc")
    assert desc.get("id") == "desc" and report["caption"] in desc.text
    reading = " ".join((report["sample"]["reading"], report["caption"], current_class(report)))
    assert desc.text.count(reading) == 1, "wrong description reading"
    assert desc.text.count(heading) == 1
    assert " ".join(cells) in desc.text
    assert "".join(t.text or "" for t in heading_nodes(root)) == heading, "wrong visible heading"
    visible_reading(root, report, width, theme, heading)
    check_positions(root, cells, width, theme)
    frame, = root.findall(f".//{NS}g[@id='frame-1']")
    frame_checks(frame, report["frames"][0], theme)
    check_backings(root, report, width)
    labels = ["Sunbird", "Kite design", "Ribbon height (m)", *GRID]
    assert [t.text for t in frame.iter(NS + "text")] == labels
    assert ". ".join(labels) in desc.text
    marker, = frame.findall(f".//{NS}circle[@data-path='marker.dot']")
    assert coords(marker, "cx", "cy") == [25 + 30 * GRID.index(report["comparison"]["current"]), 218]


def reject_lost_tie(svg, report, width, theme, heading, cells):
    # Delete only the second answer, even when it crosses a line break.
    root = ET.fromstring(svg)
    lost = " and 46 m"
    start = heading.index(lost)
    end = start + len(lost)
    offset = 0
    for node in heading_nodes(root):
        text = node.text
        node.text = "".join(ch for i, ch in enumerate(text, offset) if not start <= i < end)
        offset += len(text)
    assert "".join(t.text for t in heading_nodes(root)) == heading.replace(lost, "", 1)
    reject("wrong visible heading", printed, ET.tostring(root), report, width, theme, heading, cells)


def hide_heading(svg, report, width, theme, heading, cells):
    for attr, value, reason in (("fill", PALETTE[theme]["paper"], "wrong reading ink"),
                                ("opacity", "0", "misplaced reading"),
                                ("y", "18", "misplaced reading")):
        wrong = ET.fromstring(svg)
        line, = [node for node in heading_nodes(wrong) if "46 m" in node.text]
        line.set(attr, value)
        reject(reason, printed, ET.tostring(wrong), report, width, theme, heading, cells)


def combined_selectors(run, data):
    # The marker stays at 46. Both changes take one step, in opposite directions.
    park = expected("46", "change", ["45"])
    yard = expected("46", "change", ["47"], YARD_CLASSES)
    for key, answer in (("park", park), ("yard", yard)):
        args = ("--pick", "view", key, "--sample", "ribbon", "46", *COMPARE)
        report = run("inspect", *args)
        evidence(data, report, "46", answer["result"], key)
        check_table(report, answer)
        heading, lines, cells = print_key(answer)
        transcript = run("inspect", *args, "--text")
        first = check_text(transcript, report, heading, lines)
        svg = run("render", *args, "--width", "320", "--theme", "dark")
        printed(svg, report, 320, "dark", heading, cells)
        root = ET.fromstring(svg)
        if key == "park":
            park_reading = current_class(report)
            park_table = report["comparison"]["rows"]
            park_rows = transcript[first:first + len(lines)]
            park_cells = [t.text for t in cell_nodes(root)]
            continue

        # Check each channel separately. Both claims about 46 m are genuine,
        # but the "No" from park is wrong on the boundary of yard.
        stale = transcript.copy()
        stale[first - 2] = park_reading
        reject("wrong transcript reading", check_text, stale, report, heading, lines)
        wrong = ET.fromstring(svg)
        desc = wrong.find(NS + "desc")
        desc.text = desc.text.replace(current_class(report), park_reading, 1)
        reject("wrong description reading", printed, ET.tostring(wrong), report, 320, "dark", heading, cells)
        wrong = ET.fromstring(svg)
        boundary, = [node for node in wrong.findall(NS + "text")
                     if node.get("font-size") == "16" and "to 46 m" in node.text]
        boundary.text = boundary.text.replace("to 46 m", "to 45 m")
        reject("wrong visible reading", printed, ET.tostring(wrong), report, 320, "dark", heading, cells)

        # Keep the yard's evidence, headings and description intact. Replace
        # only the rows from one output at a time with the real park result.
        swapped = dict(report["comparison"], rows=park_table)
        reject("wrong comparison table", check_table, dict(report, comparison=swapped), yard)
        transcript[first:first + len(lines)] = park_rows
        reject("wrong transcript rows", check_text, transcript, report, heading, lines)
        for node, text in zip(cell_nodes(root), park_cells):
            node.text = text
        reject("wrong printed cells", printed, ET.tostring(root), report, 320, "dark", heading, cells)


def print_limits(run):
    turn = b"""glide trial 1
drive rotation = 180 deg in 179..181 deg step 1 deg
classify coverage = 180 deg .. 180 deg == rotation
frame 20 40 fill paper {
 dot = circle (5,5) radius 1 fill ink
}
say "Turn."
"""
    page = ET.fromstring(run("render", *COMPARE, "--width", "320", source=turn))
    lines = [node.text for node in heading_nodes(page)]
    assert "Start · rotation at 180 deg" in "".join(lines) and any("180 deg" in line for line in lines)

    # The ordinary page nearly fills the height budget. Adding the table must
    # either show every row or refuse the print, without losing the text answer.
    columns = ", ".join(c + " text" for c in "abcdef")
    cells = " ".join('"' + "W" * 256 + '"' for _ in range(6))
    tall = (f"glide trial 1\nrows tall({columns}) {{\n k {cells}\n}}\npick v from tall at k\n"
            "drive h = 1 in 0..63 step 1\nclassify coverage = 1 .. 1 == h\n"
            + "frame 20 40 fill paper {\n dot = circle (5,5) radius 1 fill ink\n}\n" * 8
            + 'say "' + "{v.a}" * 16 + '"\n').encode()
    plain = ET.fromstring(run("render", "--width", "320", source=tall))
    assert 14600 < int(plain.get("height")) <= 16384
    run("render", *COMPARE, "--width", "320", source=tall, error="render_limit")
    words = run("inspect", *COMPARE, "--text", source=tall)
    assert "  63 · none · 62 steps · Yes" in words
    wide = ET.fromstring(run("render", *COMPARE, "--width", "960", source=tall))
    assert len(cell_nodes(wide)) == 65 * 4
    assert [cell.text for cell in cell_nodes(wide)[-4:]] == ["63", "none", "62", "Yes"]


def verify(cli, folder):
    calls = tables = questions = 0
    fixture = EXAMPLES / "kite.glide"
    original = fixture.read_bytes()
    text = original.decode("utf-8-sig").replace("\r\n", "\n").rstrip("\n")
    data = ("\ufeff" + text.replace("\n", "\n# Café\n", 1).replace("\n", "\r\n")).encode()
    path = folder / "Fictional ribbon.glide"
    path.write_bytes(data)

    def run(verb, *args, source=data, stdin=False, error=None):
        nonlocal calls, tables
        calls += 1
        if not stdin:
            path.write_bytes(source)
        before = path.read_bytes()
        p = subprocess.run([cli, verb, "-" if stdin else path, *args], cwd=folder, capture_output=True,
                           input=source if stdin else b"", timeout=20)
        assert path.read_bytes() == before and set(folder.iterdir()) == {path}
        assert p.returncode == (2 if error == "usage" else int(bool(error))), (args, p.stderr[:400])
        if error:
            assert not p.stdout
            out = json.loads(p.stderr)
            assert out["schema"] == ("glide/1" if error in ("usage", "expected_trial") else SCHEMA)
            assert out["ok"] is False and out["diagnostics"][0]["code"] == error
            assert not {"frames", "sample", "comparison", "nearest", "rows"}.intersection(out)
            return out["diagnostics"]
        assert p.stdout and not p.stderr
        if verb == "render":
            static_svg(p.stdout)
            if "--compare" in args:
                tables += 1
            return p.stdout
        if "--text" in args:
            return p.stdout.decode().splitlines()
        out = json.loads(p.stdout)
        assert out["ok"] is True and out["schema"] == SCHEMA and out["bytes"] == len(source)
        return out

    calls += 1
    schema = json.loads(subprocess.check_output([cli, "schema"], cwd=folder, timeout=20))
    assert schema["ok"] is True and schema["schema"] == "glide/1" and schema["stdin"] == "-"
    trial = schema["trial"]
    assert trial["schema"] == SCHEMA and trial["read_only"] and not trial["writes_files"]
    assert (trial["max_candidates"], trial["max_comparison_rows"], trial["max_comparison_bytes"]) == (64, 128, 2097152)
    assert "--compare" not in trial["commands"]["check"]["flags"]
    for verb in ("inspect", "render"):
        flag = trial["commands"][verb]["flags"]["--compare"]
        assert flag["args"] == ["NAME", "GOAL"] and flag["goals"] == list(GOALS) and not flag["required"]
        assert "missing_evidence" in flag["result"] and "full grid" in flag["result"]
        for earlier in (schema, schema["rows"]):
            assert "--compare" not in earlier["commands"][verb]["flags"]

    reject_drift(data, lambda src: run("inspect", source=src), 218, "marker.dot")
    base = run("inspect")
    assert "comparison" not in base
    evidence(data, base, "42", "some")
    for current, state, *targets in KEY:
        for goal, best in zip(GOALS, targets):
            args = ("--sample", "ribbon", current, "--compare", "coverage", goal)
            report = run("inspect", *args)
            evidence(data, report, current, state)
            answer = expected(current, goal, best.split())
            check_table(report, answer)
            questions += 1
            if (current, goal) == ("41", "change"):
                earlier_sample = report
            if (current, goal) == ("42", "change"):
                assert run("inspect", *args, stdin=True) == report
                reject("wrong comparison table", check_table, earlier_sample, answer)
                focused = run("inspect", *args, "--at", "1", "marker.dot")
                check_table(focused, answer)
                marker_focus(data, report, focused)
                reject("wrong occurrence", marker_focus, data, report, report)
                reject("wrong occurrence", marker_focus, data, report, dict(focused, frames=report["frames"]))
                empty_scope = dict(focused["paint_scope"], sites=[])
                reject("wrong occurrence", marker_focus, data, report, dict(focused, paint_scope=empty_scope))
            if (current, goal) in (("42", "change"), ("42", "none"), ("45", "all"), ("46", "none")):
                heading, lines, cells = print_key(answer)
                transcript = run("inspect", *args, "--text")
                check_text(transcript, report, heading, lines)
                for width in (320, 960):
                    for theme in ("light", "dark"):
                        svg = run("render", *args, "--width", str(width), "--theme", theme)
                        printed(svg, report, width, theme, heading, cells)
                        if (current, goal, theme) == ("42", "change", "light"):
                            reject_lost_tie(svg, report, width, theme, heading, cells)
                            hide_heading(svg, report, width, theme, heading, cells)
                            corrupt_backing(ET.fromstring(svg), report, width)
                            shift_best(ET.fromstring(svg), cells, width, theme)

    combined_selectors(run, data)
    large_table(run)
    print_limits(run)
    yard = run("inspect", "--pick", "view", "yard", *COMPARE, stdin=True)
    evidence(data, yard, "42", "some", "yard")
    check_table(yard, expected("42", "change", ["38"], YARD_CLASSES), temporary=False)
    empty = data.replace(b"park 38 45", b"park 37 47")
    absent = expected("42", "change", [], ["some"] * 10)
    report = run("inspect", *COMPARE, source=empty)
    check_table(report, absent, temporary=False)
    heading, lines, cells = print_key(absent)
    check_text(run("inspect", *COMPARE, "--text", source=empty), report, heading, lines)
    for theme in ("light", "dark"):
        svg = run("render", *COMPARE, "--theme", theme, "--width", "320", source=empty)
        printed(svg, report, 320, theme, heading, cells)
    signed = b"""glide trial 1
drive ribbon = -0.25 m in -0.75..0.25 m step 0.25 m
classify coverage = -0.500 m .. -0.001 m >= ribbon
frame 20 20 fill paper {
 dot = circle (5,5) radius 1 fill ink
}
say "Signed grid."
"""
    fraction = run("inspect", *COMPARE, source=signed, stdin=True)
    key = expected("-0.25", "change", ["-0.5", "0"], ["all", "all", "some", "none", "none"],
                   ["-0.75", "-0.5", "-0.25", "0", "0.25"])
    check_signed(signed, fraction, key)
    # One thousandth below zero is a different neighbour from zero.
    changed = dict(fraction["classification"]["high"], value="0")
    bad = dict(fraction, classification=dict(fraction["classification"], high=changed))
    reject("wrong signed endpoint", check_signed, signed, bad, key)
    bad = dict(fraction, comparison=dict(fraction["comparison"], distance=True))
    reject("invalid distance type", check_signed, signed, bad, key)
    moved = run("inspect", *COMPARE, source=signed.replace(b"-0.001 m", b"0 m"), stdin=True)
    check_table(moved, expected("-0.25", "change", ["-0.5"], ["all", "all", "some", "some", "none"],
                                ["-0.75", "-0.5", "-0.25", "0", "0.25"]), temporary=False)

    # For two negative values, lexical ordering would reverse the nearest pair.
    negative = signed.replace(b"-0.500 m .. -0.001", b"-0.750 m .. -0.251")
    tied = run("inspect", "--sample", "ribbon", "-0.5", *COMPARE, source=negative, stdin=True)
    check_table(tied, expected("-0.5", "change", ["-0.75", "-0.25"],
                              ["all", "some", "none", "none", "none"],
                              ["-0.75", "-0.5", "-0.25", "0", "0.25"]))

    unitless = signed.replace(b" m", b"").replace(
        b"classify coverage", b"let clearance = sqrt(0 - ribbon)\nclassify coverage")
    errors = run("inspect", *COMPARE, source=unitless, error="invalid_pose")
    assert "Failed at 0.25. Checked 4 settings." in errors[0]["message"]

    fog = ("--pick", "view", "fog")
    evidence(data, run("inspect", *fog), "42", "missing", "fog")
    late = data.replace(b"classify coverage", b"let reach = sqrt(46 - ribbon/1 m)\r\nclassify coverage")
    for verb in ("inspect", "render"):
        run(verb, *fog, *COMPARE, error="missing_evidence")
        run(verb, *fog, "--compare", "coverage", "none", error="missing_evidence")
        fixed = data.replace(b"classify coverage = view.low", b"classify coverage = sky.fog.low")
        assert fixed != data
        errors = run(verb, "--pick", "view", "park", *COMPARE, source=fixed, error="missing_evidence")
        assert "only if the endpoint follows the pick" in errors[0]["message"]
        assert run(verb, "--pick", "view", "yard", *COMPARE, source=fixed, error="missing_evidence") == errors
        # Even an answer at zero distance must check the last, nonmatching setting.
        for args in (COMPARE, ("--sample", "ribbon", "38", "--compare", "coverage", "all")):
            errors = run(verb, *args, source=late, error="invalid_pose")
            assert "Failed at 47 m. Checked 9 settings." in errors[0]["message"]
            assert errors[1]["code"] == "sqrt_domain" and spelling(late, errors[1]["span"]) == "sqrt"
        run(verb, *COMPARE, source=b"glide 1\n", error="expected_trial")
        run(verb, *COMPARE, source=b"glide rows 1\n", error="expected_trial")
    run("inspect", *COMPARE, source=data.replace(b"38..47", b"0..64"), error="comparison_limit")
    run("inspect", *COMPARE, source=data.replace(b"38..47", b"0..42"), error="comparison_limit")
    run("inspect", *COMPARE, source=data + b"\r\n#" + b"x" * 210000, error="comparison_limit")
    sample = ("--sample", "ribbon", "42")
    focus = ("--at", "1", "marker.dot")
    errors = run("inspect", *COMPARE, *sample, *focus, source=b"glide 1\n", error="expected_trial")
    assert len(errors) == 3
    assert [e["message"].split()[1] for e in errors] == ["--compare", "--sample", "--at"]
    assert run("inspect", *focus, *sample, *COMPARE, source=b"glide 1\n", error="expected_trial") == errors
    run("inspect", "--compare", "other", "all", error="unknown_classification")
    run("inspect", "--compare", "coverage", "any", error="usage")
    run("inspect", *COMPARE, *COMPARE, error="usage")
    run("check", *COMPARE, error="usage")
    run("render", *COMPARE, "--at", "1", "marker.dot", error="usage")
    assert run("inspect") == base and fixture.read_bytes() == original
    assert (calls, questions, tables) == (111, 30, 26), (calls, questions, tables)
    print(f"PASS  {calls} commands, {questions} park questions, {tables} printed tables and a refused oversized print.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_questions.py PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-questions-") as tmp:
        verify(Path(sys.argv[1]).resolve(), Path(tmp))
