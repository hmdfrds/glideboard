"""Check the wash reading and all ten seam settings in a printed SVG."""

from copy import deepcopy
from xml.etree import ElementTree as ET

from check_art_svg import NS, PALETTE, frame_checks
from check_print_view import rgb
from check_questions import cell_nodes, check_positions, heading_nodes, reject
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


def _words(nodes, expected, size, weight, ink, top, reason):
    assert "".join(n.text or "" for n in nodes) == expected, reason
    for n in nodes:
        assert n.tag == NS + "text" and not len(n)
        assert n.attrib == {"x": "24", "y": str(top + size), "font-size": str(size),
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
    assert frame.get("transform").endswith(f" {top + 14})")
    described = [banner, selected, fields, sample, report["caption"], sentence, "Frame 1.", *[s + "." for s in labels]]
    tail = frame
    if grid:
        heading, cells = grid
        assert not missing
        lines = heading_nodes(root)
        drawing = min(540, ((width - 48) * 274 + 319) // 320)
        top = _words(lines, heading, 17, 600, ink, top + 14 + drawing + 20, "wrong visible seam heading")
        check_positions(root, cells, width, theme)
        tail = root.find(f"{NS}g[@id='comparison']")
        note = "Value in cm. Steps from the current input. Best marks each nearest match."
        notes = children[children.index(frame) + 1 + len(lines):children.index(tail)]
        _words(notes, note, 14, 400, ink, top, "wrong seam note")
        described.extend([heading, note, *cells])

    # Each legend chip has a visible name and RGB code, even in the grey edition.
    colours = [(name, "#" + inks[name]) for name in INKS]
    assert [(s["name"], s["hex"]) for s in report["swatches"]] == colours
    legend = children[children.index(tail) + 1:]
    assert legend[0].text == "Fixed inks" and len(legend) == 1 + 3 * len(colours)
    described.append("Fixed inks")
    for i, (name, code) in enumerate(colours):
        chip, label, hexcode = legend[1 + 3 * i:4 + 3 * i]
        assert chip.tag == NS + "rect" and chip.get("fill") == code, "wrong swatch"
        x, y = int(chip.get("x")), int(chip.get("y"))
        assert 24 <= x and x + 27 <= width and 0 <= y and y + 34 <= height, "off-page swatch"
        assert (chip.get("width"), chip.get("height")) == ("27", "34")
        for line, baseline in ((label, y + 12), (hexcode, y + 33)):
            assert line.tag == NS + "text" and line.get("x") == str(x + 36) and x + 36 < width
            assert line.get("y") == str(baseline)
        assert (label.text, hexcode.text) == (name, code) and label.get("fill") == hexcode.get("fill") == ink
        described.extend([name, code])
    desc = root.findtext(NS + "desc")
    assert desc.rstrip() == " ".join(described), "wrong seam description"


def plain(svg, report, inks, theme, width):
    """Check a print without a question, including faded or the changed result at 46 cm."""
    root = ET.fromstring(svg)
    fixed_inks(report, inks)
    assert "comparison" not in report and root.find(f".//{NS}g[@id='comparison']") is None
    high = int(report["classification"]["high"]["value"])
    _sheet(root, report, inks, theme, width, int(report["sample"]["input"]), high)
    frame_checks(root.find(f"{NS}g[@id='frame-1']"), report["frames"][0], theme)


def _changes(root, inks):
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
    root = ET.fromstring(svg)
    fixed_inks(report, inks)
    args = report, inks, theme, width, 42, 45 if tie else 46, _grid(tie, guarantee)
    _sheet(root, *args)
    frame_checks(root.find(f"{NS}g[@id='frame-1']"), report["frames"][0], theme)
    count = 0
    for reason, changed in _changes(root, inks):
        reject(reason, _sheet, changed, *args)
        count += 1
    return count
