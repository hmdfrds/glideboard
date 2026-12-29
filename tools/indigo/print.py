"""Check the wash reading and all ten seam settings in a printed SVG."""

from copy import deepcopy
from math import isclose

from check_art_svg import NS, PALETTE, coords, frame_checks
from check_print_view import rgb
from check_questions import cell_nodes, check_backings, check_positions, corrupt_backing, heading_nodes, reject
from check_single_frame import fitted
from static_svg import static_svg
from .readings import EN, GREY, INKS, KEY, MS, prepared


def _grid(tie, guarantee):
    goal = "Find where all qualify." if guarantee else "Find a different class."
    nearest = "38 cm and 46 cm" if tie else "38 cm"
    heading = (f"Start · seam at 42 cm · some qualify. {goal} "
               f"Nearest {nearest} · 4 steps. Checked all 10 settings.")
    cells = ["Value", "Class", "Steps", "Goal"]
    for value, state, _ in KEY:
        if tie and value == 46:
            state = "none"
        tag = "Best" if value == 38 or (tie and value == 46) else "Yes" if value == 47 and not guarantee else "No"
        cells.extend([str(value), state, str(abs(value - 42)), tag])
    return heading, cells


def _before(root, size):
    children = list(root)
    frame = root.find(f"{NS}g[@id='frame-1']")
    return [n for n in children[:children.index(frame)] if n.get("font-size") == str(size)]


def _words(nodes, expected, size, weight, ink, top, reason, x=24):
    assert "".join(n.text or "" for n in nodes) == expected, reason
    for n in nodes:
        assert n.tag == NS + "text" and not len(n)
        assert n.attrib == {"x": str(x), "y": str(top + size), "font-size": str(size),
                            "font-weight": str(weight), "fill": ink,
                            "{http://www.w3.org/XML/1998/namespace}space": "preserve"}, reason
        top += size + 8
    return top


def fixed_inks(report, inks):
    frame, = report["frames"]
    used = [frame["ground"], *(m["ink"] for m in frame["marks"])]
    for paint in used:
        name = paint["name"]
        assert name in inks and paint.get("hex") == "#" + inks[name], "unexpected cloth ink"
        if inks == GREY:
            assert len(set(rgb(paint["hex"]))) == 1, "colour on grey cloth"
    assert {p["name"] for p in used} == inks.keys()


def _legend(nodes, colours, theme, width, height, top):
    """Hold every visible chip and its two lines to the same place and colour."""
    assert len(nodes) == 1 + 3 * len(colours)
    ink = PALETTE[theme]["ink"]
    reason = "wrong visible legend"
    bottom = _words(nodes[:1], "Fixed inks", 16, 600, PALETTE[theme]["teal"], top + 14, reason)
    columns = {320: 2, 960: 4}[width]
    for i, (name, code) in enumerate(colours):
        column = i % columns
        if column == 0:
            row = bottom + 8
        chip, label, hexcode = nodes[1 + 3 * i:4 + 3 * i]
        x = 24 + (width - 48) * column // columns
        assert chip.tag == NS + "rect" and chip.get("fill") == code, "wrong swatch"
        assert coords(chip, "x", "y", "width", "height") == [x, row + 2, 27, 34], "off-page swatch"
        at = _words([label], name, 14, 600, ink, row, reason, x + 36)
        bottom = _words([hexcode], code, 13, 400, ink, at, reason, x + 36)
    assert bottom + 24 == height


def placement(root, frame, width, top, value):
    """Only the frame translates. Only the shapes scale. The labels paint last."""
    clip = frame[2]
    shapes = clip[0]
    zoom = min((width - 48) / 320, 540 / 274)
    assert [n for n in root.iter() if "transform" in n.attrib] == [frame, shapes], "moved cloth mark"
    position = frame.get("transform")
    assert position.startswith("translate(") and position.endswith(")")
    left, y = map(float, position[10:-1].split())
    assert y == top and isclose(left, (width - zoom * 320) / 2, abs_tol=1e-6), "moved cloth frame"
    assert clip.attrib == {"clip-path": "url(#clip-1)"}
    assert fitted(frame, 320 * zoom, 274 * zoom, zoom), "wrong cloth clip"

    dot, = shapes.findall(f"{NS}circle[@data-path='marker.point']")
    x = 25 + (value - 38) * 30
    assert dot.attrib.keys() == {"id", "data-path", "cx", "cy", "r", "fill"}, "overpainted seam dot"
    assert coords(dot, "cx", "cy", "r") == [x, 202, 4]
    later = shapes[list(shapes).index(dot) + 1:]
    assert [n.get("data-path") for n in later] == ["leftRule", "rightRule"]
    for line, ends in zip(later, ((25, 254, 130, 254), (190, 254, 295, 254))):
        start, end = line.get("d").split(" L")
        assert start.startswith("M") and tuple(map(float, (start[1:] + " " + end).split())) == ends
        assert float(line.get("stroke-width")) == 2
    # The unit paints last, below all ten numbers. All eleven backings
    # must leave the visible seam dot clear.
    backings = clip[1::2]
    unit_top = float(backings[-1].get("y"))
    for rect in backings:
        assert rect.attrib.keys() == {"x", "y", "width", "height", "fill"}
        a, b, w, h = coords(rect, "x", "y", "width", "height")
        if rect is not backings[-1]:
            assert b + h <= unit_top, "unit covers scale numbers"
        assert (a + w <= (x - 4) * zoom or a >= (x + 4) * zoom or
                b + h <= 198 * zoom or b >= 206 * zoom), "covered seam dot"


def _sheet(root, report, inks, theme, width, value, high, grid=None):
    assert root.tag == NS + "svg" and root.get("width") == str(width)
    height = int(root.get("height"))
    assert 0 < height <= 16384 and root.get("viewBox") == f"0 0 {width} {height}"
    assert root.get("role") == "img" and root.get("aria-describedby") == "desc" and root[1].get("id") == "desc"
    children = list(root)
    ink = PALETTE[theme]["ink"]
    assert root[2].get("fill") == PALETTE[theme]["paper"]
    frame, = root.findall(f"{NS}g[@id='frame-1']")
    hidden = {"opacity", "display", "visibility", "fill-opacity", "style", "mask"}
    assert all(hidden.isdisjoint(n.attrib) for n in root.iter()), "hidden reading"
    assert all("stroke-opacity" not in n.attrib for n in frame.iter()), "faded cloth"
    cloth, = frame.findall(f".//{NS}path[@data-path='cloth']")
    assert cloth.get("stroke") == "#" + inks["indigo"], "wrong cloth ink"
    labels = [str(v) for v, _, _ in KEY] + ["cm"]
    assert [n.text for n in frame.iter(NS + "text")] == labels

    pick = report["pick"]["key"]
    banner = f"Illustration · {theme.title()}"
    selected = f"wash · reading = {pick}"
    sample = f"Model · seam = {value} cm · {value - 37} of 10"
    assert report["sample"]["reading"] == sample
    assert root.findtext(NS + "title") == f"{selected} · {sample}"
    missing = report["classification"]["low"]["kind"] == "missing"
    low = "not recorded" if missing else "38 cm"
    answer = "All" if value <= 38 else "Some" if value <= high else "No"
    claim = "Missing evidence. The answer is unavailable." if missing else f"{answer} values qualify."
    sentence = f"reach · {low} to {high} cm · >= {value} cm. {claim}"
    assert report["caption"] in [prepared(s, value, None if missing else 38, high) for s in (EN, MS)]
    fields = f"low = {low}  ·  high = {high} cm"
    top = _words(_before(root, 14), banner, 14, 600, PALETTE[theme]["teal"], 16, "wrong theme")
    identity = _before(root, 20)
    # A narrow binding can move to its own line, dropping only the separator.
    if len(identity) > 1:
        top = _words(identity[:1], "wash", 20, 600, ink, top, "wrong visible record")
        top = _words(identity[1:], f"reading = {pick}", 20, 600, ink, top, "wrong visible record")
    else:
        top = _words(identity, selected, 20, 600, ink, top, "wrong visible record")
    details = _before(root, 15)
    top = _words([n for n in details if n.get("font-weight") == "400"], fields, 15, 400, ink, top,
                 "wrong visible limits")
    top = _words([n for n in details if n.get("font-weight") == "600"], sample, 15, 600, ink, top, "wrong sample")
    top = _words(_before(root, 18), report["caption"], 18, 400, ink, top, "wrong visible caption")
    top = _words(_before(root, 16), sentence, 16, 600, ink, top, "wrong visible classification")
    placement(root, frame, width, top + 14, value)
    check_backings(root, report, width)
    bottom = top + 14 + min(540, ((width - 48) * 274 + 319) // 320)
    described = [banner, selected, fields, sample, report["caption"], sentence, "Frame 1.", *[s + "." for s in labels]]
    tail = frame
    if grid:
        heading, cells = grid
        assert not missing
        lines = heading_nodes(root)
        top = _words(lines, heading, 17, 600, ink, bottom + 20, "wrong visible seam heading")
        check_positions(root, cells, width, theme)
        tail = root.find(f"{NS}g[@id='comparison']")
        bottom = int(tail[-1].get("y")) + 10
        note = "Value in cm. Steps from the current input. Best marks each nearest match."
        notes = children[children.index(frame) + 1 + len(lines):children.index(tail)]
        _words(notes, note, 14, 400, ink, top, "wrong seam note")
        described.extend([heading, note, *cells])

    colours = [(name, "#" + inks[name]) for name in INKS]
    assert [(s["name"], s["hex"]) for s in report["swatches"]] == colours
    _legend(children[children.index(tail) + 1:], colours, theme, width, height, bottom)
    described.append("Fixed inks")
    for name, code in colours:
        described.extend([name, code])
    desc = root.findtext(NS + "desc")
    assert desc.rstrip() == " ".join(described), "wrong seam description"


def plain(svg, report, inks, theme, width):
    """Check a print without a question, including faded or the changed result at 46 cm."""
    root = static_svg(svg)
    fixed_inks(report, inks)
    assert "comparison" not in report and root.find(f".//{NS}g[@id='comparison']") is None
    high = int(report["classification"]["high"]["value"])
    _sheet(root, report, inks, theme, width, int(report["sample"]["input"]), high)
    frame_checks(root.find(f"{NS}g[@id='frame-1']"), report["frames"][0], theme)


def _changes(root, inks):
    changed = deepcopy(root)
    changed[-1].set("font-size", "0")
    yield "wrong visible legend", changed
    changed = deepcopy(root)
    changed.find(f".//{NS}circle[@data-path='marker.point']").set("transform", "translate(30 0)")
    yield "moved cloth mark", changed
    changed = deepcopy(root)
    frame = changed.find(f"{NS}g[@id='frame-1']")
    frame.set("transform", "translate(0 " + frame.get("transform").split()[1])
    yield "moved cloth frame", changed
    changed = deepcopy(root)
    changed.find(f"{NS}g[@id='frame-1']")[2].set("transform", "translate(30 0)")
    yield "moved cloth mark", changed
    changed = deepcopy(root)
    changed.find(f"{NS}g[@id='frame-1']")[0][0][0].set("height", "1")
    yield "wrong cloth clip", changed
    changed = deepcopy(root)
    clip = changed.find(f"{NS}g[@id='frame-1']")[2]
    label = clip.find(f"{NS}text[@data-path='label42']")
    rect = clip[list(clip).index(label) - 1]
    zoom = float(clip[0].get("transform")[6:-1])
    left = float(rect.get("x"))
    assert left <= 141 * zoom and left + float(rect.get("width")) >= 149 * zoom
    assert float(rect.get("height")) >= 8 * zoom
    rect.set("y", str(202 * zoom - float(rect.get("height")) / 2))
    yield "covered seam dot", changed
    # Keep the unit itself in its panel as the panel obscures the numbers.
    changed = deepcopy(root)
    frame = changed.find(f"{NS}g[@id='frame-1']")
    panels = frame[2][1::2]
    unit = panels[-1]
    y = float(panels[0].get("y"))
    bottom = float(unit.get("y")) + float(unit.get("height"))
    unit.attrib.update(x="0", width=frame[1].get("width"), y=str(y), height=str(bottom - y))
    yield "unit covers scale numbers", changed
    # A thick stroke can hide every pixel of the original fill at radius four.
    changed = deepcopy(root)
    frame = changed.find(f"{NS}g[@id='frame-1']")
    point = frame.find(f".//{NS}circle[@data-path='marker.point']")
    point.set("stroke", frame[1].get("fill"))
    point.set("stroke-width", "10")
    yield "overpainted seam dot", changed
    changed = deepcopy(root)
    last = _before(changed, 20)[-1]
    last.text = last.text.replace("loom", "faded") if "loom" in last.text else last.text.replace("faded", "loom")
    yield "wrong visible record", changed
    changed = deepcopy(root)
    high = [n for n in _before(changed, 15) if n.get("font-weight") == "400"][-1]
    high.text = high.text.replace("46", "45") if "46" in high.text else high.text.replace("45", "46")
    yield "wrong visible limits", changed
    changed = deepcopy(root)
    changed.find(f".//{NS}circle[@data-path='marker.point']").set("opacity", "0")
    yield "hidden reading", changed
    changed = deepcopy(root)
    changed.set("display", "none")
    yield "hidden reading", changed
    changed = deepcopy(root)
    changed[-2].set("opacity", "0")
    yield "hidden reading", changed
    changed = deepcopy(root)
    changed[-3].set("x", root.get("width"))
    yield "off-page swatch", changed
    for size, old, new, reason in ((18, "42", "47", "wrong visible caption"),
                                   (16, "Some", "All", "wrong visible classification")):
        changed = deepcopy(root)
        line, = [n for n in _before(changed, size) if old in n.text]
        line.text = line.text.replace(old, new, 1)
        yield reason, changed
    changed = deepcopy(root)
    heading_nodes(changed)[-1].text += " 47 cm"
    yield "wrong visible seam heading", changed
    changed = deepcopy(root)
    changed[1].text = changed[1].text.replace("Some values qualify.", "All values qualify.", 1)
    yield "wrong seam description", changed
    changed = deepcopy(root)
    [n for n in cell_nodes(changed) if n.text == "Best"][-1].text = "Yes"
    yield "wrong printed cells", changed
    changed = deepcopy(root)
    cells = cell_nodes(changed)
    best = [n for n in cells if n.text == "Best"][-1]
    best.set("y", cells[-1].get("y"))
    yield "misaligned comparison cell", changed
    changed = deepcopy(root)
    other = INKS if inks == GREY else GREY
    changed.find(f".//{NS}path[@data-path='cloth']").set("stroke", "#" + other["indigo"])
    yield "wrong cloth ink", changed
    changed = deepcopy(root)
    chip, = [r for r in changed.findall(NS + "rect") if r.get("fill") == "#" + inks["indigo"]]
    chip.set("fill", "#" + other["indigo"])
    yield "wrong swatch", changed


def printed(svg, report, inks, theme, width, *, tie=False, guarantee=False):
    """Read a comparison at 42 cm and count the damaged copies rejected."""
    root = static_svg(svg)
    fixed_inks(report, inks)
    args = report, inks, theme, width, 42, 45 if tie else 46, _grid(tie, guarantee)
    _sheet(root, *args)
    frame_checks(root.find(f"{NS}g[@id='frame-1']"), report["frames"][0], theme)
    corrupt_backing(root, report, width)
    count = 1  # The last tick's panel covers the other nine.
    for reason, changed in _changes(root, inks):
        reject(reason, _sheet, changed, *args)
        count += 1
    return count
