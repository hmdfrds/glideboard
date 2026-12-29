"""Compare Night Garden's paint readers and complete SVG pages, in memory."""

from copy import deepcopy
from xml.etree import ElementTree as ET

from check_art_svg import NS, PALETTE, page
from check_conditions import span
from check_questions import reject

LEFT_STROKE = b"(-46,-39) (0,-116) stroke "


def _replace(data, old, new):
    assert data.count(old) == 1
    return data.replace(old, new)


def _themes(sheets):
    assert set(sheets) == {"light", "dark"}, "missing theme"
    assert sheets["light"] != sheets["dark"], "duplicate print"


def _prints(run, data):
    reader, report = run.open(data)
    sheets = {}
    for theme in ("light", "dark"):
        svg = run.render(data, theme)
        page(svg, report, 960, theme)
        sheets[theme] = svg
    _themes(sheets)
    return reader, report, sheets


def paints(report):
    return [((f["number"], m["path"]), m["ink"]["name"], m["ink"].get("hex"))
            for f in report["frames"] for m in f["marks"]]


def _same(expected, actual):
    assert ET.tostring(expected) == ET.tostring(actual), "unexpected SVG change"


def _delta(before, after, paths, name):
    """Change just the expected stroke attributes in an independent copy of each original."""
    _, original, sheets = before
    _, edited, exports = after
    old, new = paints(original), paints(edited)
    assert [k for k, _, _ in old] == [k for k, _, _ in new]
    fixed = "#F3B850" if name == "amber" else None
    assert [b for a, b in zip(old, new) if a != b] == [(key, name, fixed) for key in paths]
    targets = set(paths)
    for theme, svg in sheets.items():
        expected = ET.fromstring(svg)
        colour = fixed or PALETTE[theme][name]
        seen = []
        for i, group in enumerate(expected.findall(NS + "g"), 1):
            for node in group.iter(NS + "path"):
                key = i, node.get("data-path")
                if key in targets:
                    assert node.get("stroke") != colour and node.get("stroke-opacity", "1") == "1"
                    node.set("stroke", colour)
                    seen.append(key)
        assert seen == paths
        actual = ET.fromstring(exports[theme])
        _same(expected, actual)
        # Preserve all names, colours, widths and coordinates. Hide one changed stroke.
        hidden = deepcopy(actual)
        frame, path = paths[0]
        group = hidden.find(f"{NS}g[@id='frame-{frame}']")
        stroke, = [n for n in group.iter(NS + "path") if n.get("data-path") == path]
        stroke.set("stroke-opacity", "0")
        reject("unexpected SVG change", _same, expected, hidden)


def _sites(focused, path, token, origin, outlines, strokes):
    scope = focused["paint_scope"]
    assert (scope["frame"], scope["path"]) == (2, path)
    frame, = focused["frames"]
    mark, = frame["marks"]
    ink = mark["ink"]
    assert (frame["number"], mark["path"], ink["name"], ink["hex"]) == (2, path, "rose", "#B62D41")
    direct = token == origin
    sites = scope["sites"]
    assert len(sites) == (1 if direct else 2)
    assert ink["span"] == sites[0]["span"] == token
    assert ink["origin"] == sites[-1]["span"] == origin, "wrong rose origin"
    expected = [(["token", "origin"], "rose", outlines)] if direct else [
        (["token"], "tint", outlines), (["origin"], "rose", strokes)]
    for site, (roles, spelling, paths) in zip(sites, expected):
        assert (site["roles"], site["spelling"]) == (roles, spelling)
        assert [(r["frame"], r["path"]) for r in site["readers"]] == paths


def _rose(run, data, left, strokes, direct):
    before = _prints(run, data)
    reader, report, _ = before
    argument = span(data, "rose", data.index(b"bloom(10,"))
    literal = span(data, "rose", data.index(b"outerLeft =")) if direct else None
    right = [(f, p.removesuffix("Left") + "Right") for f, p in left]
    left_path = "flower.leaf[1].outerLeft"
    left_mark = run.focus(data, reader, report, 2, left_path)
    left_token = literal or span(data, "tint", data.index(b"outerLeft ="))
    _sites(left_mark, left_path, left_token, literal or argument, left, strokes)
    path = "flower.leaf[1].outerRight"
    focused = run.focus(data, reader, report, 2, path)
    token = span(data, "tint", data.index(b"outerRight ="))
    _sites(focused, path, token, argument, right, strokes)
    if direct:
        # Lend the direct left mark the right mark's identical rose argument.
        wrong_left = deepcopy(left_mark)
        wrong_left["frames"][0]["marks"][0]["ink"]["origin"] = argument
        reject("wrong rose origin", _sites, wrong_left, left_path, literal, literal, left, strokes)

    # The right edge always reads argument II. Forge both references together
    # using a different occurrence of the same four bytes.
    wrong = deepcopy(focused)
    other = literal or span(data, "rose", data.index(b"bloom(6,"))
    assert other != argument
    wrong["frames"][0]["marks"][0]["ink"]["origin"] = other
    wrong["paint_scope"]["sites"][-1]["span"] = other
    reject("wrong rose origin", _sites, wrong, path, token, argument, right, strokes)
    site = focused["paint_scope"]["sites"][-1]["span"]
    changed = data[:site["start"]] + b"amber" + data[site["end"]:]
    after = _prints(run, changed)
    _delta(before, after, strokes, "amber")
    return before[2], changed, after


def prints(run, source, written, supplied, left, strokes):
    """Test the two moss substitutions and the equal-looking rose editions."""
    assert len(left) == 32 and len(strokes) == 60
    assert written == _replace(source, LEFT_STROKE + b"tint", LEFT_STROKE + b"moss")
    assert supplied == _replace(source, b"bloom(10,rose,", b"bloom(10,moss,")
    original = _prints(run, source)
    light = original[2]["light"]
    reject("missing theme", _themes, {"light": light})
    reject("duplicate print", _themes, {"light": light, "dark": light})
    _delta(original, _prints(run, written), left, "moss")
    _delta(original, _prints(run, supplied), strokes, "moss")

    shared = _replace(source, b"bloom(6,ember,", b"bloom(6,rose,")
    shared = _replace(shared, b"bloom(16,fern,", b"bloom(16,rose,")
    local = _replace(shared, LEFT_STROKE + b"tint", LEFT_STROKE + b"rose")
    fewer = [p for p in strokes if p not in left]
    assert len(fewer) == 50
    # Remove the equal local override before changing its supplier. Also
    # try the reverse order below, with the longer word already in place.
    forwarded = _replace(local, LEFT_STROKE + b"rose", LEFT_STROKE + b"tint")
    assert forwarded == shared
    first, changed, after = _rose(run, forwarded, left, strokes, False)
    second, altered, _ = _rose(run, local, left, fewer, True)
    assert first == second
    restored = _replace(altered, LEFT_STROKE + b"rose", LEFT_STROKE + b"tint")
    assert restored == changed and _prints(run, restored)[1:] == after[1:]
