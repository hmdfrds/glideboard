"""Read the visible account and its drawing separately from the SVG description."""

from collections import Counter
from itertools import groupby
import json
import re
from xml.etree import ElementTree as ET

from check_art_svg import NS, PALETTE, coords, near, page
from check_questions import reject
from check_rows_svg import transform


SPACE = "{http://www.w3.org/XML/1998/namespace}space"
LINE = {"x", "y", "font-size", "font-weight", "fill", SPACE}
GLASS, BRASS, IVORY, MIDNIGHT = "#071326", "#FFB94A", "#FFF2CD", "#161F40"


def _advance(c):
    """Hundredths of an em for the characters in these two examples."""
    if c in " ·.,ilrtf=":
        return {" ": 38, "·": 55, "=": 90}.get(c, 42 if c in ".,il" else 55)
    if not c.isascii():
        return 125
    if c.isdigit():
        return 68
    if c.isalpha() and c not in "mwMW":
        return 72 if c.islower() else 88
    return 115


def _reading(root, lines, report, theme, fields, labels):
    table = report["table"]["name"]
    pick = report["pick"]
    key = f"{pick['name']} = {pick['key']}"
    title = f"{table} · {key}"
    details = "  ·  ".join(f"{name} = " + ("not recorded" if text is None else json.dumps(text, ensure_ascii=False))
                           for name, text in fields.items())
    parts = [(14, 600, "Illustration · " + theme.title()), (20, 600, title), (15, 400, details)]
    if "lina" in fields:
        value = report["sample"]["input"]
        model = f"Model · speaker = {value} · {int(value) + 1} of 2"
        parts.append((15, 600, model))
        title += " · " + model
    parts.append((18, 400, report["caption"]))
    assert root[0].text == title
    inks = [f"{s['name']} {s['hex']}" for s in report["swatches"]]
    description = [text for _, _, text in parts] + ["Frame 1."] + [s + "." for s in labels]
    assert root[1].text == " ".join([*description, "Fixed inks", *inks, ""]), "described account"

    y = 16
    for line in lines:
        assert line.tag == NS + "text" and not len(line) and set(line.attrib) == LINE, "visible line"
        size = int(line.get("font-size"))
        assert line.get(SPACE) == "preserve" and coords(line, "x", "y") == [24, y + size]
        assert line.get("fill") == PALETTE[theme]["teal" if size == 14 else "ink"], "line ink"
        y += size + 8
    # A narrow page can give the table a line of its own, without the separator.
    if lines[1].text == table:
        parts[1] = (20, 600, table + key)
    groups = groupby(lines, lambda t: coords(t, "font-size", "font-weight"))
    actual = [(*pair, "".join(t.text for t in group)) for pair, group in groups]
    assert actual == parts, "visible account"
    available = (int(root.get("width")) - 48) * 100
    for line in lines:
        assert int(line.get("font-size")) * sum(map(_advance, line.text)) <= available, "clipped words"
    return y + 14


def _frame(group, width, top, w, h, paper):
    definitions, ground, clip = group
    assert [node.tag for node in group] == [NS + "defs", NS + "rect", NS + "g"]
    assert definitions[0].tag == NS + "clipPath" and definitions[0][0].tag == NS + "rect"
    assert clip[0].tag == NS + "g"
    scale = min((width - 48) / w, 540 / h)
    near(transform(group, "translate", 2), [(width - w * scale) / 2, top])
    near(transform(clip[0], "scale", 1), [scale])
    near(coords(ground, "width", "height"), [w * scale, h * scale])
    assert set(group.attrib) == {"id", "transform"} and set(clip.attrib) == {"clip-path"}
    assert set(clip[0].attrib) == {"transform", "fill", "stroke-linecap"}
    assert not definitions.attrib and len(definitions) == len(definitions[0]) == 1
    assert set(definitions[0].attrib) == {"id"} and set(definitions[0][0].attrib) == {"width", "height"}
    assert ground.get("fill") == paper and set(ground.attrib) == {"width", "height", "fill"}
    attrs = {
        NS + "path": {"id", "data-path", "d", "stroke", "stroke-width"},
        NS + "circle": {"id", "data-path", "cx", "cy", "r", "fill"},
        NS + "text": {"id", "data-path", "x", "y", "font-size", "fill", "text-anchor", SPACE},
        NS + "rect": {"x", "y", "width", "height", "fill"},
    }
    for node in [*clip[0], *clip[1:]]:
        assert not len(node) and set(node.attrib) == attrs.get(node.tag), "visible mark"
    # The opaque label backgrounds must stay clear of the sky, travel and log.
    for box in clip[1::2]:
        y, height = coords(box, "y", "height")
        assert y + height < 50 * scale or y > 185 * scale, "label cover"
    return top + h * scale


def _bounds(node):
    """Outer bounds in drawing units, including the stroke and any control point."""
    if node.tag == NS + "circle":
        x, y, r = coords(node, "cx", "cy", "r")
        return x - r, y - r, x + r, y + r
    assert node.tag == NS + "path"
    points = list(map(float, node.get("d")[1:].replace("Q", "").replace("L", "").split()))
    x, y = points[::2], points[1::2]
    r = float(node.get("stroke-width")) / 2
    return min(x) - r, min(y) - r, max(x) + r, max(y) + r


def _ink(marks, branches, erased):
    def path(name, d, width, colour):
        mark = marks[name]
        assert (mark.get("d"), mark.get("stroke-width"), mark.get("stroke")) == (d, str(width), colour), name

    names = list(marks)
    drawn = [b["path"] for b in branches if b["drawn"]]
    for b in branches:
        assert any(n.startswith(b["path"] + ".") for n in names) == b["drawn"], b["path"]
    if "sun" in marks:
        assert not erased and len(names) == 48 + sum({"crossing": 11, "footpath": 25}[p] for p in drawn)
        # Each jetty must end on its bank, at any height. Keep the middle
        # of the bay and the strip between the two landings free of other ink.
        for name in names[names.index("bay") + 1:]:
            if name.startswith(("crossing.", "footpath.")):
                continue
            x1, y1, x2, y2 = _bounds(marks[name])
            if name.startswith("quay."):
                assert x2 <= 84, "jetty crosses bank"
            if name.startswith("pier."):
                assert x1 >= 276, "jetty crosses bank"
            assert x2 <= 156 or x1 >= 204, "obstructed water"
            assert x2 <= 84 or x1 >= 276 or y2 <= 110 or y1 >= 130, "obstructed water"
        if "crossing" in drawn:
            path("crossing.route", "M68 118 Q180 164 292 118", 5, "#AF3620")
        if "footpath" in drawn:
            path("footpath.coat", "M180 184 L182 169", 9, "#AF3620")
        return

    lens = marks["dial.lens"]
    assert coords(lens, "cx", "cy", "r") == [95, 96, 60] and lens.get("fill") == GLASS
    for name in names[names.index("dial.lens") + 1:]:
        if not name.startswith(("arch.", "band.")):
            assert _bounds(marks[name])[0] >= 155, "obstructed glass"
    if "arch" in drawn:
        path("arch.bow", "M55 91 Q95 155 135 91", 12, "#63CDFF")
    if "band" in drawn:
        assert names[28:30] == ["band.rim", "band.centre"]
        for name, radius, ink in (("band.rim", 34, BRASS), ("band.centre", 20, GLASS)):
            assert coords(marks[name], "cx", "cy", "r") == [95, 96, radius]
            assert marks[name].get("fill") == ink, name
    path("sheet", "M217 154 L285 154", 42, IVORY)
    # Nothing can follow the spine except the three ordered entry strokes.
    entries = [name + "." + part for name in drawn if name.endswith("Note") for part in ("first", "second", "last")]
    assert names[names.index("sheet"):] == ["sheet", "spine", *entries], "logbook"
    assert not erased or drawn == ["denialNote"]
    if entries:
        first, second, last = entries
        path(first, "M230 145 L269 145", 3, MIDNIGHT)
        path(second, "M230 155 L272 155", 8, MIDNIGHT)
        if erased:
            assert last == "denialNote.last"
            reject(last, path, last, "M230 165 L257 165", 3, MIDNIGHT)
        path(last, "M230 165 L257 165", 3, IVORY if erased else MIDNIGHT)


def printed(svg, report, width, theme, fields, *, erased=False):
    root = ET.fromstring(svg)
    frame, = root.findall(NS + "g")
    i = list(root).index(frame)
    height = root.get("height")
    assert root.get("viewBox") == f"0 0 {width} {height}"
    assert root.get("aria-labelledby") == "title"
    assert set(root.attrib) == {"width", "height", "viewBox", "role", "aria-labelledby", "aria-describedby",
                                "font-family"}
    assert [t.tag for t in root[:3]] == [NS + "title", NS + "desc", NS + "rect"]
    assert root[0].attrib == {"id": "title"} and root[1].attrib == {"id": "desc"}
    assert root[2].attrib == dict(width=str(width), height=height, fill=PALETTE[theme]["paper"])
    labels = ["Sable Bay", "Old quay", "Beacon"] if "lina" in fields else ["Reported sky", "Logbook"]
    assert [t.text for t in frame[2].findall(NS + "text")] == labels
    top = _reading(root, root[3:i], report, theme, fields, labels)
    size = (360, 230, "#FFF9E7") if "lina" in fields else (330, 228, MIDNIGHT)
    bottom = _frame(frame, width, top, *size)
    assert bottom < int(height)
    legend = root[i + 1:]
    assert len(legend) == 1 + 3 * len(report["swatches"]), "overlay"
    chip = {"x", "y", "width", "height", "fill", "stroke", "stroke-opacity"}
    attrs = {NS + "text": LINE, NS + "rect": chip}
    for node in legend:
        assert not len(node) and set(node.attrib) == attrs.get(node.tag), "overlay"
        assert float(node.get("y")) - int(node.get("font-size", 0)) >= bottom, "overlay"
    data, = report["frames"]
    shapes = {s.get("data-path"): s for s in frame[2][0]}
    if erased:
        assert report["pick"]["key"] == "duskMira"
    _ink(shapes, data["branches"], erased)
    page(svg, report, width, theme)


def reject_print_changes(svg, report, width, theme, fields):
    """Leave both quotes, the source and the inspection untouched in every control."""
    rejected = Counter()

    def check(reason):
        reject(reason, printed, ET.tostring(root), report, width, theme, fields)
        rejected[reason] += 1

    _, first, second = fields
    swap = {first: second, second: first}
    label = re.compile(rf"\b({first}|{second})\b")
    for visible in (True, False):
        root = ET.fromstring(svg)
        nodes = root.findall(f"{NS}text[@font-size='15'][@font-weight='400']") if visible else [root[1]]
        assert [name for node in nodes for name in label.findall(node.text)] == [first, second]
        for node in nodes:
            node.text = label.sub(lambda m: swap[m[0]], node.text)
        check("visible account" if visible else "described account")
    root = ET.fromstring(svg)
    root.find(f"{NS}text[@font-size='18']").set("visibility", "hidden")
    check("visible line")
    if width == 320:
        # Keep every character and the same line count but crowd the first line.
        root = ET.fromstring(svg)
        lines = root.findall(f"{NS}text[@font-size='18']")
        words = "".join(line.text for line in lines)
        assert len(lines) > 1
        split = len(words) - len(lines) + 1
        lines[0].text = words[:split]
        for node, last in zip(lines[1:], words[split:]):
            node.text = last
        check("clipped words")
    root = ET.fromstring(svg)
    if "lina" not in fields:
        dot = root.find(f".//*[@data-path='spark']")
        dot.attrib.update(cx="103", cy="104", r="4", fill=BRASS)
        check("obstructed glass")
    elif report["sample"]["input"] == "1":
        root.find(f".//*[@data-path='west.crest']").set("d", "M68 118 L292 118")
        check("obstructed water")
    root = ET.fromstring(svg)
    ET.SubElement(root, NS + "rect", x="0", y="0", width=str(width), height=root.get("height"))
    check("overlay")
    for path in ("arcNote.last", "ringNote.last", "denialNote.last", "band.centre"):
        root = ET.fromstring(svg)
        node = root.find(f".//*[@data-path='{path}']")
        if node is not None:
            if path == "band.centre":
                node.set("fill", BRASS)
                check(path)
            else:
                node.set("stroke-opacity", "0")
                check("visible mark")
    return rejected
