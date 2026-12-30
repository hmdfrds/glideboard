"""Check measured cells, comparisons, printed SVG geometry and selected native pixels."""
from copy import copy, deepcopy
import json
import re
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from arrow_probes import check_arrows, painted, wings
from check_arrows import point
from check_art_svg import PALETTE, checked_page, colour, coords, frame_checks, near, text_advance
from check_choices import check_table as check_records
from check_composition import paint_fields, spelling
from check_conditions import span
from check_discovery import Client, read
from check_print_view import EXAMPLES, Run, close, rgb
from check_questions import check_table, reject
from check_sampling import trace
from check_single_frame import fitted
from static_svg import NS, SPACE, static_svg

# Keep the answer key separate from the named formulas in the two sources.
# key, bounds, drawing positions of the two ends, nearest changes, first none
RIVER = [
    ("bank", 38, 45, 32, 242, ("38", "46"), "46"),
    ("ridge", 38, 46, 32, 272, ("38",), "47"),
    ("equal", 38, 45, 32, 242, ("38", "46"), "46"),
]
GARDEN = [
    ("basil", 9, 14, 308, 128, ("9", "15"), "15"),
    ("thyme", 9, 15, 308, 92, ("9",), "16"),
    ("sage", 10, 14, 272, 128, ("10",), "15"),
]


def statement(data, prefix, after=0):
    """Locate the whole source line independently of any reported byte offsets."""
    start = data.index(b"\n" + prefix.encode() + b" = ", after) + 1
    text = data[start:data.index(b"\n", start)].strip().decode()
    return span(data, text, start)


def reference(data, term, after):
    return dict(name=term["name"], span=span(data, term["name"], after), declaration=term["span"])


def check_term(data, term, name, value, unit=""):
    prefix = "drive " if unit else "let "
    line = statement(data, prefix + name)
    assert term["name"] == name and term["statement"] == line, "wrong formula statement"
    assert term["span"] == span(data, name, line["start"] + len(prefix)), "wrong term declaration"
    assert term["value"] == value and term["unit"] == unit, "wrong term value"
    assert term["display"] == str(value) + (" " + unit if unit else "")
    return line


def check_drive(data, report, name, value, unit):
    sample = report["sample"]
    drive = sample["terms"][0]
    check_term(data, drive, name, value, unit)
    assert drive["uses"] == [] and "cells" not in drive
    assert sample["name"] == name and sample["span"] == drive["span"]
    assert sample["input"] == str(value) and sample["current"] == value and sample["unit"] == unit
    token = span(data, "{" + name + "}", data.index(b'say "'))
    word, = [w for w in report["words"] if "term" in w]
    assert word == dict(text=f"{value} {unit}", span=token,
                        term=reference(data, drive, token["start"])), "wrong drive word"
    return drive


def check_inputs(data, report, item, river, value, marker):
    key, low, high, a, b, _, _ = item
    if river:
        table, pick, unit, driver, question, keys = "trip", "view", "m", "span", "coverage", RIVER
        columns, names = ("low", "high"), ("lowerX", "upperX", "spanX")
    else:
        table, pick, unit, driver, question, keys = "pots", "plant", "cm", "target", "height", GARDEN
        columns, names = ("minimum", "maximum"), ("bottomY", "topY", "goalY")
    assert report["pick"] == dict(name=pick, key=key, initial=keys[0][0])
    # Verify the whole table, including the key tokens, column types and source order.
    records = {k: (str(lo), str(hi)) for k, lo, hi, *_ in keys}
    records[key] = str(low), str(high)
    ordered = sorted(records, key=lambda k: data.index(f"\n  {k} ".encode()))
    check_records(data, report, table, dict.fromkeys(columns, unit), {k: records[k] for k in ordered})

    drive = check_drive(data, report, driver, value, unit)
    # Each coordinate uses five operands and four binary operators.
    assert report["sample"]["work"] == 3 * 9, "wrong ruler calculation cost"
    terms = report["sample"]["terms"]
    assert [t["name"] for t in terms] == [driver, *names], "wrong term order"
    mark = terms[3]
    check_term(data, mark, names[2], marker)
    assert "cells" not in mark
    assert mark["uses"] == [reference(data, drive, mark["span"]["end"])], "wrong marker drive"
    q = report["classification"]
    line = statement(data, "classify " + question)
    assert q["name"] == question and q["statement"] == line and q["span"] == span(data, question, line["start"])
    assert q["inclusive"] is True and q["operator"] == ">="
    assert q["operator_span"] == span(data, ">=", line["start"])
    assert q["result"] == ("all" if value <= low else "none" if value > high else "some")
    link = reference(data, drive, q["operator_span"]["end"])
    assert q["input"] == dict(source="drive", span=link["span"], drive=link,
                              kind="number", unit=unit, value=str(value)), "wrong comparison drive"

    row = span(data, f"  {key} ")["end"]
    words = []
    for index, (bound, number, coordinate) in enumerate((("low", low, a), ("high", high, b))):
        term, column = terms[index + 1], columns[index]
        check_term(data, term, names[index], coordinate)
        assert term["uses"] == []
        field = f"{pick}.{column}"
        cell = dict(column=column, key=key, span=span(data, str(number), row))
        row = cell["span"]["end"]
        evidence = dict(kind="number", source="pick", cell=cell, unit=unit, value=str(number))
        site = span(data, field, term["span"]["end"])
        assert site["end"] <= term["statement"]["end"]
        assert term["cells"] == [dict(evidence, span=site)], "wrong endpoint operand"
        assert q[bound] == dict(evidence, span=span(data, field, line["start"])), "wrong comparison endpoint"
        words.append(dict(text=f"{number} {unit}", span=span(data, "{" + field + "}"), cell=cell))
    assert [w for w in report["words"] if "cell" in w] == words, "wrong endpoint words"
    return terms[1:]


def check_links(data, obj, terms):
    """Line ends and part calls can use the same term at different source sites."""
    path = obj["path"]
    line = statement(data, "  " + path, data.index(b"\nframe "))
    assert obj["statement"] == line and obj["span"] == span(data, path, line["start"])
    after = obj["span"]["end"]
    wanted = []
    for term in terms:
        ref = reference(data, term, after)
        after = ref["span"]["end"]
        assert after <= line["end"], "missing term in source"
        wanted.append(ref)
    assert obj.get("terms", []) == wanted, "wrong term uses on " + path


def check_anchor(data, anchor, call, part, local, position):
    parent, name = anchor["path"].split(".")
    assert anchor["parent"] == parent == call["path"] and call["part"] == part
    definition = span(data, part, span(data, "part " + part + "(")["start"] + 5)
    assert call["definition"] == definition and call["call"] == span(data, part, call["span"]["end"])
    line = statement(data, "  anchor " + name, definition["end"])
    assert spelling(data, line) == f"anchor {name} = ({local[0]},{local[1]})"
    assert anchor["statement"] == line and anchor["span"] == span(data, name, line["start"] + 7)
    assert anchor["links"] == [] and "terms" not in anchor
    assert point(anchor, "position") == position, "wrong anchor position"


def check_ruler(data, marks, calls, anchors, river):
    if river:
        rail, ends, ticks = "rail", ((32, 221), (302, 221)), range(38, 48)
        part, shape, offset, unit, location = "division", "notch", (0, 30), "m", (333, 251)
    else:
        rail, ends, ticks = "rule", ((222, 56), (222, 344)), range(16, 7, -1)
        part, shape, offset, unit, location = "notch", "bar", (30, 6), "cm", (252, 27)
    axis = marks[rail]
    ink = "pine" if river else "ink"
    assert axis["ink"]["name"] == marks["unit"]["ink"]["name"] == ink, "wrong ruler ink"
    assert axis["kind"] == "line" and axis["width"] == 2
    assert (point(axis, "a"), point(axis, "b")) == ends, "wrong ruler ends"
    label = marks["unit"]
    assert label["kind"] == "text" and label["text"] == unit and label["size"] == 20, "wrong ruler unit"
    assert point(label, "at") == location and point(label, "offset") == (0, 0) and not label["links"]
    assert [p for p in calls if p.startswith("tick")] == [f"tick{n}" for n in ticks]
    assert [p for p in marks if p.startswith("label")] == [f"label{n}" for n in ticks]
    for i, n in enumerate(ticks):
        name = f"tick{n}"
        centre = (32 + 30 * i, 221) if river else (222, 56 + 36 * i)
        call, tick, label = calls[name], marks[f"{name}.{shape}"], marks[f"label{n}"]
        assert point(call, "origin") == centre and tick["parent"] == name
        assert tick["ink"]["name"] == label["ink"]["name"] == ink, "wrong tick ink"
        assert tick["kind"] == "line" and tick["width"] == 2
        for side, delta in (("a", -6), ("b", 6)):
            want = (centre[0], 221 + delta) if river else (222 + delta, centre[1])
            assert point(tick, side) == want, "wrong ruler tick"
        path = name + ".centre"
        check_anchor(data, anchors[path], call, part, (0, 0), centre)
        line = statement(data, f"  label{n}")
        assert label["statement"] == line
        assert label["links"] == [dict(path=path, span=span(data, path, line["start"]))]
        assert label["kind"] == "text" and label["text"] == str(n) and label["size"] == (18 if river else 22), "wrong tick number"
        assert point(label, "at") == centre and point(label, "offset") == offset, "wrong tick label position"


def linked_labels(data, marks, calls, anchors, river, lower, marker):
    """Predict text positions from the keys and input, independently of the returned marks."""
    if river:
        labels = (
            ("lowLabel", "lower.label", "openEnd", (0, -33), (lower, 167), "pine"),
            ("highLabel", "guide.label", "note", (-38, 6), (141, 167), "pine"),
            ("spanLabel", "marker.label", "diamond", (0, 36), (marker, 310), "poppy"),
        )
    else:
        labels = (
            ("lowLabel", "foot.caption", "rootMark", (-40, 6), (158, lower + 6), "ink"),
            ("highLabel", "key.caption", "tag", (-38, 6), (103, 44), "ink"),
            ("goalLabel", "marker.caption", "flag", (41, 6), (324, marker + 6), "coral"),
        )
    for name, path, part, local, expected, ink in labels:
        check_anchor(data, anchors[path], calls[path.split(".")[0]], part, local, expected)
        mark = marks[name]
        assert mark["kind"] == "text" and mark["size"] == 17 and mark["ink"]["name"] == ink
        assert point(mark, "at") == expected and point(mark, "offset") == (0, 0), "wrong position of " + name
        line = statement(data, "  " + name)
        assert mark["statement"] == line
        reason = "wrong anchor of " + name
        assert path in spelling(data, line), reason
        assert mark["links"] == [dict(path=path, span=span(data, path, line["start"]))], reason


def check_picture(data, report, item, river, value, marker):
    _, low, high, a, b, _, _ = item
    frame, = report["frames"]
    assert (frame["width"], frame["height"]) == ((352, 328) if river else (360, 392))
    marks, calls, anchors = ({m["path"]: m for m in frame[k]} for k in ("marks", "instances", "anchors"))
    assert frame["number"] == report["frame_count"] == 1
    for items, name in ((marks, "mark"), (calls, "instance"), (anchors, "anchor")):
        assert len(items) == frame[name + "_count"] == len(frame[name + "s"])
    if river:
        begin, finish = (a, 200), (b, 200)
        start, end = ("guide.start", (188, 161)), ("upper.tip", (b, 182))
        line, lower, upper = "interval", "lower", "upper"
        reading = (f"Cedar Bend. The rope could reach from {low} m to {high} m. "
                   f"The square marks the upper bound. River span {value} m.")
        control, fixed = "marker.eye", (marker, 274)
        rim, square, stone = "lower.edge", "upper.block", "marker.stone"
        guide, source, target, offset = "guide", "note", "squareEnd", 6
    else:
        begin, finish = (198, a), (198, b)
        start, end = ("key.start", (150, 38)), ("crown.tip", (198, b - 18))
        line, lower, upper = "range", "foot", "crown"
        reading = (f"The seedling is a sketch. Possible height runs from {low} cm to {high} cm. "
                   f"The square marks the upper bound. Growth goal {value} cm.")
        control, fixed = "marker.dot", (283, marker)
        rim, square, stone = "foot.rim", "crown.square", "marker.jewel"
        guide, source, target, offset = "key", "tag", "topMark", 5

    # The fixed-square control changes the arrowhead too. Test its tip first.
    arrow = marks["pointer"]
    assert point(arrow, "a") == start[1] and point(arrow, "b") == end[1], "wrong pointer endpoint"
    assert [m["path"] for m in frame["marks"] if m["kind"] == "arrow"] == ["pointer"]
    assert arrow["width"] == 3
    for side, xy in zip(("left", "right"), wings(start[1], end[1])):
        near(point(arrow, side), xy)
    pointer = statement(data, "  pointer")
    op = span(data, "->", pointer["start"])
    assert arrow["statement"] == pointer and arrow["arrow_span"] == op
    assert arrow["parent"] == "" and arrow["span"] == span(data, "pointer", pointer["start"]), "wrong pointer name"
    hue = "pine" if river else "ink"
    site = span(data, hue, op["end"])
    expected_ink = dict(name=hue, span=site, origin=site)
    if river:
        expected_ink["hex"] = "#0C3637"
    assert site["end"] <= pointer["end"] and arrow["ink"] == expected_ink, "wrong pointer paint"
    assert arrow["links"] == [dict(path=start[0], span=span(data, start[0], pointer["start"])),
                              dict(path=end[0], span=span(data, end[0], op["end"]))], "wrong pointer references"
    check_anchor(data, anchors[start[0]], calls[guide], source, (9, 0), start[1])
    check_anchor(data, anchors[end[0]], calls[upper], target, (0, -18), end[1])
    assert report["words"][-1] == dict(text=f" pointer from {start[0]} to {end[0]}.", span=pointer)
    assert report["caption"] == reading + report["words"][-1]["text"], "wrong ruler reading"
    assert "".join(word["text"] for word in report["words"]) == report["caption"], "wrong ruler words"

    terms = check_inputs(data, report, item, river, value, marker)
    assert [p for p in marks if "terms" in marks[p]] == [line]
    assert [p for p in calls if "terms" in calls[p]] == [lower, upper, "marker"]
    check_links(data, marks[line], terms[:2])
    assert marks[line]["kind"] == "line" and marks[line]["width"] == 6
    assert (point(marks[line], "a"), point(marks[line], "b")) == (begin, finish), "wrong interval ends"
    for call, term, origin in zip((lower, upper, "marker"), terms, (begin, finish, fixed)):
        assert point(calls[call], "origin") == origin
        check_links(data, calls[call], [term])
    trace(data, report)
    check_ruler(data, marks, calls, anchors, river)
    linked_labels(data, marks, calls, anchors, river, a, marker)

    expected = (["Low", "High", *map(str, range(38, 48)), "m", "Span"] if river else
                ["Seedling", "High", "Low", "cm", *map(str, range(16, 7, -1)), "Goal"])
    assert [m["text"] for m in frame["marks"] if m["kind"] == "text"] == expected, "wrong ruler labels"

    # The SVG and native probes below check where these marks actually print.
    assert marks[square]["ink"]["name"] == marks[rim]["ink"]["name"] == ("pine" if river else "ink")
    assert marks[stone]["ink"]["name"] == ("poppy" if river else "coral")
    assert marks[control]["ink"]["name"] == ("canvas" if river else "paper")
    assert marks[stone]["width"] == (16.971 if river else 14.142)
    assert point(marks[control], "centre") == fixed and marks[control]["radius"] == 3
    assert point(marks[rim], "centre") == begin and marks[rim]["radius"] == 9
    assert marks[square]["width"] == 16
    for side, sign in (("a", -1), ("b", 1)):
        assert point(marks[square], side) == (finish[0] + sign * 8, finish[1])
        assert point(marks[stone], side) == tuple(v + sign * offset for v in fixed)
    return {"pointer": (start, end)}


def altered_picture(data, report, item, river, value, marker):
    """Substitute real spans from the same source while retaining the old coordinates."""
    line, upper, first, unit = ("interval", "upper", 38, "cm") if river else ("range", "crown", 16, "m")

    def changed():
        copy = deepcopy(report)
        frame, = copy["frames"]
        objects = {m["path"]: m for m in frame["marks"] + frame["instances"]}
        return copy, objects

    def refused(reason, copy):
        reject(reason, check_picture, data, copy, item, river, value, marker)

    bad, marks = changed()
    marks[line]["terms"].reverse()
    refused("wrong term uses on " + line, bad)
    bad, marks = changed()
    marks[upper]["terms"][0]["span"] = marks[line]["terms"][1]["span"]
    refused("wrong term uses on " + upper, bad)
    bad, marks = changed()
    marks["marker"]["terms"][0]["declaration"] = marks[upper]["terms"][0]["declaration"]
    refused("wrong term uses on marker", bad)
    bad, marks = changed()
    arrow = marks["pointer"]
    arrow["span"] = arrow["arrow_span"]
    refused("wrong pointer name", bad)
    bad, marks = changed()
    marks["pointer"]["parent"] = upper
    refused("wrong pointer name", bad)
    bad, marks = changed()
    ink = marks["pointer"]["ink"]
    prior = span(data, "stroke " + ink["name"])
    site = span(data, ink["name"], prior["start"])
    assert site["end"] < ink["span"]["start"]
    ink["span"] = ink["origin"] = site
    refused("wrong pointer paint", bad)
    bad, marks = changed()
    marks["pointer"]["links"].reverse()
    refused("wrong pointer references", bad)
    bad, _ = changed()
    bad["sample"]["terms"][3]["uses"][0]["span"] = bad["classification"]["input"]["span"]
    refused("wrong marker drive", bad)
    bad, _ = changed()
    bad["classification"]["input"]["drive"]["declaration"] = bad["classification"]["input"]["span"]
    refused("wrong comparison drive", bad)
    bad, _ = changed()
    bad["classification"]["high"]["span"] = bad["sample"]["terms"][2]["cells"][0]["span"]
    refused("wrong comparison endpoint", bad)
    bad, marks = changed()
    marks["unit"]["text"] = unit
    refused("wrong ruler unit", bad)
    bad, marks = changed()
    word, = [w for w in bad["words"] if "the upper bound" in w["text"]]
    word["text"] = word["text"].replace("the upper bound", "the lower bound")
    refused("wrong ruler words", bad)
    bad, marks = changed()
    name = "spanLabel" if river else "goalLabel"
    marks[name]["links"] = marks["highLabel"]["links"]
    refused("wrong anchor of " + name, bad)
    bad, marks = changed()
    marks[name]["offset"]["x"] += 1
    refused("wrong position of " + name, bad)
    bad, marks = changed()
    marks["highLabel"]["text"] = "Low"
    refused("wrong ruler labels", bad)
    bad, marks = changed()
    marks[f"label{first}"]["offset"]["x"] += 1
    refused("wrong tick label position", bad)
    bad, marks = changed()
    tick = f"tick{first}." + ("notch" if river else "bar")
    marks[tick]["b"]["y"] += 1
    refused("wrong ruler tick", bad)


def compare(run, data, args, river, item):
    # One step per metre or centimetre. Both initial inputs lie inside every interval.
    name, driver, unit, current, grid = (("coverage", "span", "m", 42, range(38, 48)) if river else
                                         ("height", "target", "cm", 12, range(8, 17)))
    for goal, wanted in (("change", list(item[5])), ("none", [item[6]])):
        report = run.inspect(data, *args, "--compare", name, goal)
        check_picture(data, report, item, river, current, 152 if river else 200)
        rows = []
        for v in grid:
            state = "all" if v <= item[1] else "none" if v > item[2] else "some"
            match = state != "some" if goal == "change" else state == "none"
            rows.append(dict(value=str(v), result=state, distance=abs(v - current), matches=match))
        expected = dict(name=name, drive=driver, unit=unit, current=str(current), result="some",
                        goal=goal, complete=True, checked=len(grid), rows=rows,
                        nearest=wanted, distance=abs(int(wanted[0]) - current))
        check_table(report, expected, temporary=False)


def river_pixels(tile):
    # Read the same pixels regardless of which trip was selected.
    return dict(
        tip={x: painted(tile, x, 182, (12, 54, 55)) for x in (242, 272)},
        lower=(tile.at(32, 200), tile.at(39, 200)),
        gap=tile.at(260, 200),
        square={x: tile.at(x + 5, 200) for x in (242, 272)},
        trial={x: (tile.at(x, 274), tile.at(x + 7, 274)) for x in (152, 272)},
    )


def check_river(pixels, upper, span):
    # These authored swatches have the same value in either theme.
    canvas, pine = (255, 248, 226), (12, 54, 55)
    assert pixels["tip"] == {x: x == upper for x in (242, 272)}, "wrong river tip"
    hole, rim = pixels["lower"]
    assert close(hole, canvas, 32) and close(rim, pine, 42), "wrong open end"
    assert close(pixels["gap"], (21, 102, 88) if upper == 272 else canvas, 32), "wrong interval"
    for x in (242, 272):
        want = pine if x == upper else canvas
        if x < upper:
            want = (21, 102, 88)
        assert close(pixels["square"][x], want, 42), "wrong closed end"
    for x, (centre, flank) in pixels["trial"].items():
        assert close(centre, canvas, 32)
        assert close(flank, (180, 55, 32) if x == span else canvas, 42), "wrong span"


def check_ink(shapes):
    # A path may legally carry stroke-opacity elsewhere in the SVG dialect.
    # On the actual artwork it can erase an endpoint without moving it.
    attrs = {NS + "path": {"id", "data-path", "d", "stroke", "stroke-width"},
             NS + "circle": {"id", "data-path", "cx", "cy", "r", "fill"}}
    for node in shapes:
        if node.tag != NS + "g":  # frame_checks verifies both arrow layers separately.
            assert not len(node) and node.attrib.keys() == attrs[node.tag], "wrong ink on " + node.get("data-path")


def bounds(mark):
    if mark["kind"] == "circle":
        x, y = point(mark, "centre")
        r = mark["radius"]
        return x - r, y - r, x + r, y + r
    assert mark["kind"] == "line"
    x, y = point(mark, "a")
    u, v = point(mark, "b")
    r = mark["width"] / 2
    return min(x, u) - r, min(y, v) - r, max(x, u) + r, max(y, v) + r


def check_panels(group, frame):
    """Every opaque label must clear all measurement marks and earlier labels."""
    clip = group[2]
    scale = float(group[1].get("width")) / frame["width"]
    protected = []
    paths = [m["path"] for m in frame["marks"]]
    start = paths.index("interval" if "interval" in paths else "range")
    for mark in frame["marks"][start:paths.index("pointer")]:
        protected.append(tuple(n * scale for n in bounds(mark)))
    assert protected
    if "range" in paths:
        # Both possible ring positions must remain clear of labels, including
        # the empty spot used to detect a stale ring after changing rows.
        protected.extend((189 * scale, (y - 9) * scale, 207 * scale, (y + 9) * scale)
                         for y in (272, 308))
        protected.extend(tuple(n * scale for n in bounds(frame["marks"][paths.index(p)]))
                         for p in ("shelf", "divider"))
    for panel, label in zip(clip[1::2], clip[2::2]):
        assert not len(panel) and not len(label)
        assert label.attrib.keys() == {"id", "data-path", "x", "y", "font-size", "fill", "text-anchor", SPACE}
        x, y, w, h = coords(panel, "x", "y", "width", "height")
        for left, top, right, bottom in protected:
            assert x + w <= left or x >= right or y + h <= top or y >= bottom, \
                "overlapping backing on " + label.get("data-path")
        protected.append((x, y, x + w, y + h))


def visible_words(root, report, theme):
    """Compare the title, complete description and printed blocks independently."""
    group, = root.findall(NS + "g")
    lines = iter(list(root)[3:list(root).index(group)])
    ink = PALETTE[theme]["ink"]
    top = 16
    description = []
    available = (int(root.get("width")) - 48) * 100

    def block(expected, size, weight, colour=ink):
        nonlocal top
        description.append(expected)
        text = ""
        while len(text) < len(expected):
            node = next(lines, None)
            assert node is not None and node.tag == NS + "text" and node.text and not len(node), "lost page text"
            assert node.attrib == {"x": "24", "y": str(top + size), "font-size": str(size),
                                   "font-weight": str(weight), "fill": colour, SPACE: "preserve"}, "hidden page text"
            top += size + 8
            text += node.text
            assert expected.startswith(text), "wrong page text"
            assert size * sum(map(text_advance, node.text)) <= available, "overlong page line"

    q, sample, pick = report["classification"], report["sample"], report["pick"]
    unit, value = sample["unit"], sample["input"]
    table, left, right, start, total = (("trip", "low", "high", 38, 10) if unit == "m" else
                                        ("pots", "minimum", "maximum", 8, 9))
    low, high = q["low"]["value"], q["high"]["value"]
    answer = {"all": "All", "some": "Some", "none": "No"}[q["result"]]
    block("Illustration · " + theme.title(), 14, 600, PALETTE[theme]["teal"])
    block(f"{table} · {pick['name']} = {pick['key']}", 20, 600)
    block(f"{left} = {low} {unit}  ·  {right} = {high} {unit}", 15, 400)
    model = f"Model · {sample['name']} = {value} {unit} · {int(value) - start + 1} of {total}"
    assert sample["reading"] == model
    selection = f"{table} · {pick['name']} = {pick['key']}"
    assert root[0].tag == NS + "title" and root[0].text == f"{selection} · {model}", "wrong title"
    block(model, 15, 600)
    block(report["caption"], 18, 400)
    block(f"{q['name']} · {low} {unit} to {high} {unit} · >= {value} {unit}. {answer} values qualify.", 16, 600)
    assert next(lines, None) is None and group.get("transform").endswith(f" {top + 14})")
    frame, = report["frames"]
    description.append("Frame 1.")
    description.extend(m["text"] + "." for m in frame["marks"] if m["kind"] == "text")
    if report["swatches"]:
        description.append("Fixed inks")
        description.extend(f"{s['name']} {s['hex']}" for s in report["swatches"])
    assert root[1].tag == NS + "desc" and root[1].text == " ".join([*description, ""]), "wrong description"


def challenge_words(root, report, theme):
    visible_words(root, report, theme)
    key = report["pick"]["key"]
    high = report["classification"]["high"]["value"]
    for index, reason in enumerate(("wrong title", "wrong description")):
        wrong = deepcopy(root)
        binding = f"{report['pick']['name']} = {key}"
        wrong[index].text = wrong[index].text.replace(binding, binding + "x", 1)
        reject(reason, visible_words, wrong, report, theme)
    # Keep every visible number, change only the answer or the order read aloud.
    answer = {"all": "All", "some": "Some", "none": "No"}[report["classification"]["result"]]
    other = "Some" if answer == "No" else "No"
    river = report["sample"]["unit"] == "m"
    for before, after in ((answer + " values qualify.", other + " values qualify."),
                          ("38. 39.", "39. 38.") if river else ("9. 8.", "8. 9.")):
        wrong = deepcopy(root)
        wrong[1].text = replace_once(wrong[1].text, before, after)
        reject("wrong description", visible_words, wrong, report, theme)
    # Keep the caption bytes, line count and all baselines while pushing the first line off the page.
    if root.get("width") == "320":
        wrong = deepcopy(root)
        lines = [t for t in wrong.findall(NS + "text") if t.get("font-size") == "18"]
        assert len(lines) > 1
        joined = "".join(t.text for t in lines)
        lines[0].text = joined[:1 - len(lines)]
        for node, char in zip(lines[1:], joined[1 - len(lines):]):
            node.text = char
        reject("overlong page line", visible_words, wrong, report, theme)
    # Leave the description, drawing, inks and every y-coordinate intact.
    for size, token, replacement in (("20", key, "equal"), ("18", high, str(int(high) + 1))):
        wrong = deepcopy(root)
        candidates = [t for t in wrong.findall(NS + "text") if t.get("font-size") == size and token in t.text]
        assert candidates and token != replacement
        candidates[0].text = candidates[0].text.replace(token, replacement, 1)
        reject("wrong page text", visible_words, wrong, report, theme)
    wrong = deepcopy(root)
    next(t for t in wrong.findall(NS + "text") if t.get("font-weight") == "600" and
         t.get("font-size") == "15").set("font-size", "0")
    reject("hidden page text", visible_words, wrong, report, theme)


def check_print(svg, report, width, theme):
    root = static_svg(svg)
    assert len(svg) <= 4 * 1024 * 1024 and root.find(".//" + NS + "line") is None
    checked_page(root, report, width, theme)
    challenge_words(root, report, theme)
    group, = root.findall(NS + "g")
    frame, = report["frames"]
    check_ink(group[2][0])
    check_panels(group, frame)

    # Keep the text, shape coordinates and colours. Hide the square under
    # the matching number or make its stroke transparent.
    river = frame["width"] == 352
    path = "upper.block" if river else "crown.square"
    shapes = deepcopy(group[2][0])
    square, = shapes.findall(f"{NS}path[@data-path='{path}']")
    square.set("stroke-opacity", "0")
    reject("wrong ink on " + path, check_ink, shapes)
    cover = deepcopy(group)
    name = "label" + report["classification"]["high"]["value"]
    panel, = [p for p, t in zip(cover[2][1::2], cover[2][2::2]) if t.get("data-path") == name]
    axis, length, start = ("y", "height", 190) if river else ("x", "width", 188)
    end = float(panel.get(axis)) + float(panel.get(length))
    origin = start * float(cover[1].get("width")) / frame["width"]
    panel.set(axis, str(origin))
    panel.set(length, str(end - origin))
    reject("overlapping backing on " + name, check_panels, cover, frame)
    if not river and report["pick"]["key"] == "sage":
        wrong = deepcopy(group)
        panel, = [p for p, t in zip(wrong[2][1::2], wrong[2][2::2]) if t.get("data-path") == "lowLabel"]
        # Restore the previous offset (-11,38), changing no word or ring.
        scale = float(wrong[1].get("width")) / frame["width"]
        panel.set("x", str(float(panel.get("x")) + 29 * scale))
        panel.set("y", str(float(panel.get("y")) + 32 * scale))
        reject("overlapping backing on lowLabel", check_panels, wrong, frame)


def ruler_pixels(tile, frame, theme):
    """Keep the entire host surround out of the sample, even at 320 pixels."""
    paper = bytes(rgb(colour(frame["ground"], theme)))
    labels = [m for m in frame["marks"] if m["kind"] == "text"]
    assert sum(m["path"] == "unit" for m in labels) == 1
    for mark in labels:
        x, y = (mark["at"][d] + mark["offset"][d] for d in "xy")
        ink = rgb(colour(mark["ink"], theme))
        left, right = (int(tile.left + i * tile.k) for i in (x - 12, x + 12))
        top, bottom = (int(tile.top + i * tile.k) for i in (y - 14, y))
        assert round(tile.left) + 2 <= left < right <= round(tile.left + tile.width) - 2
        assert round(tile.top) + 2 <= top < bottom <= round(tile.top + tile.height) - 2

        def present(view):
            hits = [(u, v) for v in range(top, bottom) for u in range(left, right)
                    if close(view.pixel(u, v), ink, 32)]
            assert len(hits) > 4, "missing ruler ink " + mark["path"]
            assert len({v for _, v in hits}) >= 2, "flat ruler ink " + mark["path"]

        present(tile)
        # Blank only this label in the real image. Leave nearby strokes and host pixels intact.
        blank = copy(tile)
        blank.rows = tile.rows.copy()
        l, r = (int(tile.left + i * tile.k) for i in (x - 14, x + 14))
        for v in range(int(tile.top + (y - 18) * tile.k), int(tile.top + (y + 3) * tile.k)):
            row = tile.rows[v]
            blank.rows[v] = row[:3*l] + paper * (r - l) + row[3*r:]
        reject("missing ruler ink " + mark["path"], present, blank)
        # Put five fully inked pixels back in one row. The count alone passes.
        v = (top + bottom) // 2
        row = blank.rows[v]
        assert right - left >= 5
        blank.rows[v] = row[:3*left] + bytes(ink) * 5 + row[3*(left+5):]
        reject("flat ruler ink " + mark["path"], present, blank)


def pictures(run, data, args, report, key, width, theme, height=1180):
    svg = run.invoke(data, run.cli, "render", run.path, *args, "--width", str(width), "--theme", theme)
    assert svg.returncode == 0 and not svg.stderr, (theme, width, svg.stderr[:200])
    check_print(svg.stdout, report, width, theme)
    frame, = report["frames"]
    png = run.capture(data, *args, width=width, height=height, theme=theme)
    tile = check_arrows(png, frame, key, width, theme)
    ruler_pixels(tile, frame, theme)
    return svg.stdout, png, tile


def pairs(run, data, args, report, key, item, width, height, theme, span):
    svg, png, tile = pictures(run, data, args, report, key, width, theme, height)
    if key["pointer"][0][0] == "guide.start":
        pixels = river_pixels(tile)
        check_river(pixels, item[4], span)
    else:
        pixels = garden_pixels(tile, theme)
        check_garden(pixels, item, span, theme)
    return svg, png, pixels


class Refusals:
    """Count only changes rejected by the expected assertion."""

    def __init__(self):
        self.cells = self.pixels = self.readings = 0

    def reading(self, reason, *args):
        reject(reason, check_picture, *args)
        self.readings += 1

    def pixel(self, reason, check, *args):
        reject(reason, check, *args)
        self.pixels += 1

    def address(self, *args):
        reject("wrong measured cell", assert_uses, *args)
        self.cells += 1


def river_swaps(count, bank, ridge, trial):
    for actual, donor, upper in ((bank, ridge, 242), (ridge, bank, 272)):
        count.pixel("wrong interval", check_river, dict(actual, gap=donor["gap"]), upper, 152)
        count.pixel("wrong closed end", check_river, dict(actual, square=donor["square"]), upper, 152)
        # Leave both squares intact. Erase one tip or add just the stale one.
        for x in (242, 272):
            tips = {**actual["tip"], x: donor["tip"][x]}
            count.pixel("wrong river tip", check_river, dict(actual, tip=tips), upper, 152)
    count.pixel("wrong span", check_river, dict(trial, trial=bank["trial"]), 242, 272)


def garden_pixels(p, theme):
    ink = rgb(PALETTE[theme]["ink"])
    return dict(tip={y: painted(p, 198, y - 18, ink) for y in (92, 128)},
                gap=p.at(198, 290),
                foot={y: (p.at(198, y), p.at(205, y)) for y in (272, 308)},
                crown={y: p.at(203, y) for y in (92, 128)},
                goal={y: (p.at(283, y), p.at(289, y)) for y in (92, 200)})


def check_garden(pixels, item, marker, theme):
    colours = PALETTE[theme]
    ink, paper = rgb(colours["ink"]), rgb(colours["paper"])
    bottom, top = item[3:5]
    assert pixels["tip"] == {y: y == top for y in (92, 128)}, "wrong garden tip"
    # At y = 272 the longer interval is solid teal and the shorter one has a hollow foot.
    teal = rgb(colours["teal"])
    assert close(pixels["gap"], teal if bottom == 308 else paper, 32), "wrong lower interval"
    foot = pixels["foot"]
    assert close(foot[272][0], teal if bottom == 308 else paper, 32), "wrong lower ring"
    assert close(foot[bottom][0], paper, 32) and close(foot[bottom][1], ink, 42), "wrong lower ring"
    for y in (92, 128):
        assert close(pixels["crown"][y], ink if y == top else paper, 32), "wrong upper square"
    if bottom == 272:
        assert all(close(p, paper, 32) for p in foot[308]), "stale lower ring"
    # The goal has a paper centre. Its coral flank must leave the previous setting clear.
    for y in (92, 200):
        centre, flank = pixels["goal"][y]
        assert close(centre, paper, 32)
        assert close(flank, rgb(colours["coral"]) if y == marker else paper, 42), "wrong goal"


def swaps(count, basil, thyme, sage, trial, theme):
    # Substitute only the sampled region. Both sides must first pass in their own right.
    for actual, donor, item in ((basil, sage, GARDEN[0]), (sage, basil, GARDEN[2])):
        count.pixel("wrong lower interval", check_garden, dict(actual, gap=donor["gap"]), item, 200, theme)
        count.pixel("wrong lower ring", check_garden, dict(actual, foot=donor["foot"]), item, 200, theme)
    foot = {**sage["foot"], 308: basil["foot"][308]}
    count.pixel("stale lower ring", check_garden, dict(sage, foot=foot), GARDEN[2], 200, theme)
    for actual, donor, item in ((basil, thyme, GARDEN[0]), (thyme, basil, GARDEN[1])):
        for y in (92, 128):
            tips = {**actual["tip"], y: donor["tip"][y]}
            count.pixel("wrong garden tip", check_garden, dict(actual, tip=tips), item, 200, theme)
    count.pixel("wrong upper square", check_garden, dict(sage, crown=thyme["crown"]), GARDEN[2], 200, theme)
    count.pixel("wrong goal", check_garden, dict(trial, goal=basil["goal"]), GARDEN[0], 92, theme)


def replace_once(data, before, after):
    assert data.count(before) == 1, before
    return data.replace(before, after)


def stale_readings(run, count, data, keys, river, pick, driver, value, marker, trial, temporary):
    # A fixed label can be in the right place at first, then stay behind.
    name = "spanLabel" if river else "goalLabel"
    old = b"at marker.label" if river else b"at marker.caption"
    fixed = replace_once(data, old, b"at (152,310)" if river else b"at (324,206)")
    initial = run.inspect(fixed)
    count.reading("wrong anchor of " + name, fixed, initial, keys[0], river, value, marker)
    moved = run.inspect(fixed, "--sample", driver, str(trial))
    count.reading("wrong position of " + name, fixed, moved, keys[0], river, trial, temporary)

    # Keep the same numbers and addresses, but reverse the explanation.
    swapped = replace_once(data, b"the upper bound", b"the lower bound")
    other = run.inspect(swapped, "--pick", pick, keys[1][0])
    assert "the lower bound" in other["caption"] and other["classification"]["result"] == "some"
    count.reading("wrong ruler reading", swapped, other, keys[1], river, value, marker)


def change_one(run, data, pictures_out):
    edit = replace_once(data, b"  bank 38 45", b"  bank 38 46")
    assert len(edit) == len(data) and sum(x != y for x, y in zip(edit, data)) == 1
    altered = ("bank", *RIVER[1][1:])
    report = run.inspect(edit)
    key = check_picture(edit, report, altered, True, 42, 152)
    compare(run, edit, (), True, altered)
    svg, _, _ = pairs(run, edit, (), report, key, altered, 960, 1180, "light", 152)
    pictures_out["reach-after.svg"] = svg
    # Leave all other fields correct but freeze the upper marker in the old spot.
    stale = replace_once(edit, b"upper = squareEnd() at (upperX,200)", b"upper = squareEnd() at (242,200)")
    wrong = run.inspect(stale)
    assert wrong["classification"]["result"] == "some" and wrong["caption"] == report["caption"]
    pointer = next(x for x in wrong["frames"][0]["marks"] if x["path"] == "pointer")
    assert point(pointer, "b") == (242, 182) and point(pointer, "b") != key["pointer"][1][1]
    reject("wrong pointer endpoint", check_picture, stale, wrong, altered, True, 42, 152)
    bad_column = replace_once(data, b"high m)", b"high m?)")
    err = run.invoke(bad_column, run.cli, "inspect", run.path)
    assert err.returncode == 1 and not err.stdout
    problem = json.loads(err.stderr)
    assert problem["ok"] is False and problem["schema"] == "glide-trial/1"
    assert problem["diagnostics"][0]["code"] == "formula_field"
    assert set(problem) == {"schema", "ok", "diagnostics"}
    run.capture(bad_column, refused=1)


def hidden_record(client):
    # right stays unselected. For two input orders a failure there must
    # refuse the complete drawing before any frame or sample is returned.
    ok = measurement_source("high", "+45.000")
    ok = replace_once(ok, b"(view . high - tip + view.high) / 1 m", b"45 + sqrt((45 m - view.high) / 1 m)")
    assert client.invoke("inspect", source=ok)["pick"]["key"] == "left"
    bad = replace_once(ok, b"right +45.000", b"right 46")
    left, right = b"  left +45.000 45\r\n", b"  right 46 45\r\n"
    for data in (bad, replace_once(bad, left + right, right + left)):
        for command in ("check", "inspect", "render"):
            error = client.invoke(command, source=data, error="sqrt_domain")
            assert error["schema"] == "glide-trial/1" and set(error) == {"schema", "ok", "diagnostics"}
            first, second = error["diagnostics"]
            assert spelling(data, first["span"]) == "sqrt"
            assert second["code"] == "calculation_row"
            assert second["span"] == span(data, "right") and "right" in second["message"]


def measurement_source(right, high):
    rows = f"""glide trial 1
# Two observations of a fictional tide gauge · metres
rows heights(high m, near m) {{
  left +45.000 45
  right {high} 45
}}
pick view from heights at left
drive tip = 45 m in 44..46 m step 1 m
let atX = (view . high - tip + view.{right}) / 1 m
frame 100 80 fill paper {{
  seed = circle (atX,40) radius 5 fill ink
}}
say "Tip {{tip}}."
"""
    return b"\xef\xbb\xbf" + rows.replace("\n", "\r\n").encode()


def assert_uses(data, calc, report, right, high):
    # Same numbers, including a named input in the middle. Neither the number
    # nor its formatted spelling tells the caller which row to change.
    assert report["schema"] == "glide-trial/1" and report["bytes"] == len(data)
    assert report["pick"] == dict(name="view", key="right", initial="left")
    check_records(data, report, "heights", dict(high="m", near="m"),
                  dict(left=("+45.000", "45"), right=(high, "45")))
    assert read(report, calc["terms_from"]) == report["sample"]["terms"]
    tip, term = read(report, calc["terms_from"])
    assert check_drive(data, report, "tip", 45, "m") == tip
    # Two reads, the drive, a literal and three operators.
    assert report["sample"]["work"] == 7, "wrong expression cost"
    target = 45 if high == "+45.000" else (47 if right == "high" else 46)
    line = check_term(data, term, "atX", target)
    operands = read(term, calc["cells_from_term"])
    assert len(operands) == 2 and operands == term["cells"], "wrong measured use count"
    left = span(data, "view . high", term["span"]["end"])
    drive = reference(data, tip, left["end"])
    last = span(data, "view." + right, drive["span"]["end"])
    assert last["end"] <= line["end"]
    assert read(term, calc["uses_from_term"]) == term["uses"] == [drive], "wrong expression drive"

    start = span(data, "  right ")["end"]
    measured = span(data, high, start)
    side = span(data, "45", measured["end"])
    for op, column, site in zip(operands, ("high", right), (left, last)):
        address = dict(key="right", column=column, span=measured if column == "high" else side)
        assert read(op, calc["cell_from_operand"]) == address, "wrong measured cell"
        assert read(op, calc["use_from_operand"]) == site, "wrong measured use"
        value = "46" if column == "high" and high == "46" else "45"
        assert op == dict(kind="number", source="pick", unit="m", value=value,
                          span=site, cell=address), "wrong measured value"

    frame, = report["frames"]
    mark, = frame["marks"]
    assert frame["number"] == report["frame_count"] == frame["mark_count"] == 1
    assert (frame["width"], frame["height"]) == (100, 80) and frame["ground"]["name"] == "paper"
    assert mark["path"] == "seed" and mark["kind"] == "circle" and mark["ink"]["name"] == "ink"
    assert point(mark, "centre") == (target, 40) and mark["radius"] == 5
    check_links(data, mark, [term])
    trace(data, report)


def check_focus(data, report, focused):
    assert focused == {**report, **paint_fields(data, report, 1, "seed")}, "wrong focused seed"


def altered_uses(count, data, calc, report, focused, right, high):
    def changed():
        copy = deepcopy(report)
        return copy, read(copy, calc["terms_from"])[1]

    def refused(reason, copy):
        reject(reason, assert_uses, data, calc, copy, right, high)

    # A token from the other row can have the very same spelling.
    bad, term = changed()
    read(term["cells"][0], calc["cell_from_operand"])["span"] = span(data, "+45.000")
    count.address(data, calc, bad, right, high)
    bad, term = changed()
    term["cells"][1]["span"] = term["cells"][0]["span"]
    refused("wrong measured use", bad)
    number = int(report["sample"]["terms"][1]["cells"][1]["value"])
    for key, value in (("value", number), ("unit", "cm"), ("kind", "text"), ("source", "row")):
        bad, term = changed()
        term["cells"][1][key] = value
        refused("wrong measured value", bad)
    bad, _ = changed()
    bad["sample"]["work"] -= 1
    refused("wrong expression cost", bad)
    bad, term = changed()
    term["uses"][0]["span"] = span(data, "tip", data.index(b'say "'))
    refused("wrong expression drive", bad)
    bad, term = changed()
    bad["frames"][0]["marks"][0]["terms"][0]["span"] = term["span"]
    refused("wrong term uses on seed", bad)
    bad, term = changed()
    term["span"] = bad["frames"][0]["marks"][0]["terms"][0]["span"]
    refused("wrong term declaration", bad)
    wrong = deepcopy(focused)
    wrong.pop("paint_scope")
    reject("wrong focused seed", check_focus, data, report, wrong)


def frame_export(root, report, theme):
    assert (root.get("width"), root.get("height"), root.get("viewBox")) == ("400", "320", "0 0 400 320")
    title, desc, ground, group = root
    assert [node.tag for node in root] == [NS + tag for tag in ("title", "desc", "rect", "g")]
    sample = "Model · tip = 45 m · 2 of 3"
    assert title.text == f"heights · view = right · {sample} · Frame 1 · {theme.title()}"
    high = report["sample"]["terms"][1]["cells"][0]["value"]
    assert report["caption"] == "Tip 45 m."
    assert desc.text == f"Tip 45 m. Selected · right · high = {high} m  ·  near = 45 m {sample} Frame 1. ", "wrong seed reading"
    assert ground.attrib == dict(width="400", height="320", fill=PALETTE[theme]["paper"])
    assert group.attrib == dict(id="frame-1", transform="translate(0 0)"), "wrong seed placement"
    assert fitted(group, 400, 320, 4), "wrong seed fit"
    frame, = report["frames"]
    dot, = group[2][0]
    check_ink(group[2][0])
    assert coords(dot, "cx", "cy", "r") == [frame["marks"][0]["centre"]["x"], 40, 5], "wrong exported seed"
    frame_checks(group, frame, theme)


def check_export(svg, result, theme):
    root = static_svg(svg)
    frame_export(root, result, theme)
    wrong = deepcopy(root)
    wrong[1].text += "Selected · left "
    reject("wrong seed reading", frame_export, wrong, result, theme)
    wrong = deepcopy(root)
    dot = wrong[3][2][0][0]
    dot.set("cx", str(int(float(dot.get("cx"))) + 1))
    reject("wrong exported seed", frame_export, wrong, result, theme)
    wrong = deepcopy(root)
    wrong[3].set("transform", "translate(1 0)")
    reject("wrong seed placement", frame_export, wrong, result, theme)
    wrong = deepcopy(root)
    for box in (wrong[3][0][0][0], wrong[3][1]):
        box.set("width", "396")
    reject("wrong seed fit", frame_export, wrong, result, theme)


def catalog(cli, count):
    with TemporaryDirectory(prefix="measurement-stdin-") as dest:
        client = Client(cli, Path(dest))
        data = (EXAMPLES / "reach.glide").read_bytes()
        reader, _ = client.open(data)
        calc = reader["calculation_cells"]
        assert calc["example"] == spelling(data, statement(data, "let upperX"))
        assert reader["read_only"] and reader["schema"] == "glide-trial/1"
        flags = reader["commands"]["inspect"]["flags"]
        assert "--pick" in flags and "--at" in flags
        pictures = {}
        for high in ("+45.000", "46"):
            for right in ("high", "near"):
                data = measurement_source(right, high)
                args = ("--pick", "view", "right")
                result = client.invoke("inspect", *args, source=data)
                focused = client.invoke("inspect", *args, "--at", "1", "seed", source=data)
                assert_uses(data, calc, result, right, high)
                assert_uses(data, calc, focused, right, high)
                check_focus(data, result, focused)
                altered_uses(count, data, calc, result, focused, right, high)
                # Keep both renders of the same measurement in one explicit theme.
                theme = "light" if high == "+45.000" else "dark"
                svg = client.exchange("render", *args, "--theme", theme, "--frame", "1", "400", "320", source=data)
                assert svg.returncode == 0 and svg.stdout and not svg.stderr
                check_export(svg.stdout, result, theme)
                pictures[high, right] = svg.stdout
        assert pictures["+45.000", "high"] == pictures["+45.000", "near"]
        assert pictures["46", "high"] != pictures["46", "near"]
        hidden_record(client)
        assert not list(Path(dest).iterdir())
        return client.calls


def guide_pages(guide, saved, expected):
    names = ("reach-before.svg", "reach-after.svg", "sprout-before.svg")
    links = [f"](design/pictures/{name})" for name in names]
    assert all(guide.count(link) == 1 for link in links), "missing ruler"
    positions = [guide.index(link) for link in links]
    assert positions == sorted(positions), "ruler order"
    assert all(saved[name] == expected[name] for name in names), "stale ruler"

    # A fresh export can still have the other record's caption.
    assert "| Upper bound 45 m | Upper bound 46 m |" in guide, "ruler headings"
    records = (RIVER[0], RIVER[1], GARDEN[0])
    for link, record, fixed, unit in zip(links, records, (42, 42, 12), ("m", "m", "cm")):
        text = guide.split(link, 1)[0].rsplit("\n", 1)[-1]
        alt = re.search(r"!\[([^\[\]]+)$", text)
        assert alt, "missing ruler description"
        values = re.findall(r"\b[0-9]+ (?:cm|m)\b", alt.group(1))
        assert values == [f"{n} {unit}" for n in (record[2], record[1], fixed)], "wrong ruler description"


def compare_guide(captures):
    docs = Path(__file__).resolve().parents[1] / "docs"
    guide = (docs / "measured.md").read_text(encoding="utf-8")
    saved = {name: (docs / "design/pictures" / name).read_bytes()
             for name in captures if name.endswith(".svg")}
    assert len(saved) == len(set(saved.values())) == 3
    guide_pages(guide, saved, captures)
    old, new = "reach-before.svg", "reach-after.svg"
    reject("stale ruler", guide_pages, guide, {**saved, new: saved[old]}, captures)
    reversed_links = guide.replace(old, "exchange.svg").replace(new, old).replace("exchange.svg", new)
    reject("ruler order", guide_pages, reversed_links, saved, captures)
    reject("missing ruler", guide_pages, guide.replace("sprout-before.svg", new), saved, captures)
    wrong = guide.replace("Upper bound 45 m", "Upper bound 46 m")
    reject("ruler headings", guide_pages, wrong, saved, captures)
    for name, number in ((old, "45 m"), (new, "46 m"), ("sprout-before.svg", "12 cm")):
        link = f"](design/pictures/{name})"
        left, right = guide.split(link, 1)
        prefix, alt = left.rsplit("![", 1)
        wrong = prefix + "![" + alt.replace(number, "0 m") + link + right
        reject("wrong ruler description", guide_pages, wrong, saved, captures)
        reject("missing ruler description", guide_pages, prefix + alt + link + right, saved, captures)


def verify(run):
    captures = {}
    count = Refusals()
    stdin_calls = catalog(run.cli, count)
    focused_arrows = 0
    for river, keys, file in [(True, RIVER, "reach"), (False, GARDEN, "sprout")]:
        path = EXAMPLES / f"{file}.glide"
        data = path.read_bytes()
        pick, driver = ("view", "span") if river else ("plant", "target")
        samples = {}
        value, marker, trial, temporary = (42, 152, 46, 272) if river else (12, 200, 15, 92)
        rows = [line for line in data.splitlines() if line.split() and line.split()[0] in
                {k[0].encode() for k in keys}]
        assert len(rows) == 3
        # Only normalize the copy used to build a deliberate BOM/CRLF permutation.
        plain = data.removeprefix(b"\xef\xbb\xbf").replace(b"\r\n", b"\n")
        reorder = replace_once(plain, b"\n".join(rows), b"\n".join(reversed(rows)))
        reorder = b"\xef\xbb\xbf" + reorder.replace(b"\n", b"\r\n")
        for i, item in enumerate(keys):
            args = ("--pick", pick, item[0])
            r = run.inspect(data, *args)
            key = check_picture(data, r, item, river, value, marker)
            # Follow the guide from the complete inspection to the arrow.
            # Equal-looking rows must retain different operand addresses.
            frame, = r["frames"]
            pointer, = [m for m in frame["marks"] if m["path"] == "pointer"]
            shown = dict(frame, instances=[], anchors=[], marks=[pointer])
            focus = run.inspect(data, *args, "--at", "1", "pointer")
            assert focus == dict(r, frames=[shown], **paint_fields(data, r, 1, "pointer")), item[0]
            focused_arrows += 1
            if i == 0:
                altered_picture(data, r, item, river, value, marker)
            compare(run, data, args, river, item)
            check_picture(reorder, run.inspect(reorder, *args), item, river, value, marker)
            sampled = (*args, "--sample", driver, str(trial))
            moved = run.inspect(data, *sampled)
            moved_key = check_picture(data, moved, item, river, trial, temporary)
            assert moved["sample"]["temporary"] is True and moved_key == key
            if item[0] == "equal":  # Same geometry as bank, distinct source identity above.
                continue
            for width in (320, 960):
                height = 1540 if width == 320 else 1180
                for theme in ("light", "dark"):
                    svg, png, view = pairs(run, data, args, r, key, item, width, height, theme, marker)
                    if width == 960 and theme == "light" and not i:
                        captures[f"{file}-before.svg"] = svg
                    if width == 960 and theme == "dark" and i == 1:
                        captures[f"{file}-{item[0]}.png"] = png
                    pixels = samples.setdefault((width, theme), {})
                    pixels[item[0]] = view
                    if not i:
                        _, _, pixels["trial"] = pairs(run, data, sampled, moved, moved_key, item,
                                                      width, height, theme, temporary)
        stale_readings(run, count, data, keys, river, pick, driver, value, marker, trial, temporary)
        assert len(samples) == 4
        for (_, theme), pixels in samples.items():
            if river:
                river_swaps(count, **pixels)
            else:
                swaps(count, theme=theme, **pixels)
        if river:
            change_one(run, data, captures)
        assert data == path.read_bytes()
    assert len(captures) == 5
    compare_guide(captures)
    assert (stdin_calls, run.calls, focused_arrows) == (22, 106, 6), (stdin_calls, run.calls, focused_arrows)
    assert (count.readings, count.cells, count.pixels) == (6, 4, 80), vars(count)
    print(f"PASS  {stdin_calls + run.calls} calls, {focused_arrows} focused arrows, 29 SVG/PNG pairs, 14 comparisons, 6 refusals on a hidden "
          f"record, 4 frame exports, 3 guide figures, {count.readings} misleading readings, "
          f"{count.cells} false cell addresses and {count.pixels} pixel substitutions rejected.")
    return captures


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) not in (3, 4):
        raise SystemExit("Run python tools/check_measured.py VIEWER CLI [NEW_DIRECTORY] with assertions enabled.")
    with TemporaryDirectory(prefix="glide-measure-") as work:
        photos = verify(Run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(work)))
    if len(sys.argv) == 4:
        out = Path(sys.argv[3])
        out.mkdir()
        for filename, data in photos.items():
            with (out / filename).open("xb") as stream:
                stream.write(data)
