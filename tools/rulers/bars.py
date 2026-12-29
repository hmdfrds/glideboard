"""Measure the two journeys in SVG page units after each frame is placed."""

from check_rows import spelling, trace
from check_rows_svg import transform
from check_svg import NS, ROLES, page

from .cells import cell, reference


SLOTS = {320: (272, 272), 408: (360, 360), 787: (739, 739), 788: (358, 358), 789: (358, 359), 790: (359, 359)}
# The numbers beside the plot of the original pair take 89 of the 717 that two drawings share.
# A split pair has none, since one end of its plot lies outside of the frame.
NUMBERED = (314, 314)


def bar_marks(data, report, key, values, separate=False, unit="min"):
    trace(report, data)
    assert report["pick"] == dict(name="pair", initial="dusk", key=key)
    assert report["caption"].endswith(f". River {values[0]} min. Park {values[1]} {unit}.")
    result = []
    fields = (("river", values[0], "min", 0), ("park", values[1], unit, int(separate)))
    for column, value, expected_unit, index in fields:
        field = cell(report, key, column)
        assert (field["value"], field["unit"]) == (str(value), expected_unit)
        mark, = [m for m in report["frames"][index]["marks"] if m["name"] == column + "Bar"]
        assert mark["row"] == "" and mark["kind"] == "rect"
        assert mark["uses"] == [reference(report, key, column)]
        result.append((index, mark))
    return result


def measure(root, width, theme, marks, lengths, tall=False, widths=None):
    assert "transform" not in root.attrib
    frames = [g for g in root.findall(NS + "g") if g.find(NS + "defs") is not None]
    (x, y), (u, v) = [transform(frame, "translate", 2) for frame in frames]
    assert abs(x - 24) < 1e-8
    widths = widths or ((360, 216) if tall else SLOTS[width])
    heights = (180, 540) if tall else (widths[0] / 2, widths[1] / 2)
    bar_frames = {i for i, _ in marks}
    if 1 in bar_frames:
        if width in (408, 787):
            assert abs(u - x - (widths[0] - widths[1]) / 2) < 1e-8 and v > y + heights[0]
        else:
            assert abs(u - x - widths[0] - 24) < 1e-8 and v == y
    for index in bar_frames:
        frame = frames[index]
        assert set(frame.attrib) == {"transform"}
        clip = frame.find(f"{NS}defs/{NS}clipPath[@id='clip-{index}']/{NS}rect")
        assert set(clip.attrib) == {"width", "height"}
        assert abs(float(clip.get("width")) - widths[index]) < 1e-8
        assert abs(float(clip.get("height")) - heights[index]) < 1e-8

    assert {r.get("id") for r in root.iter(NS + "rect") if r.get("id")} == {
        f"mark-{index}-{mark['name']}" for index, mark in marks}, "bar identities"
    groups = {}
    for (index, mark), length in zip(marks, lengths):
        name = mark["name"]
        path = f"{NS}rect[@id='mark-{index}-{name}']"
        layer, = [g for g in frames[index].findall(NS + "g") if g.find(f"{NS}g/{path}") is not None]
        assert layer.attrib == {"clip-path": f"url(#clip-{index})"}
        drawing, = layer
        assert set(drawing.attrib) <= {"transform", "stroke-linecap"}
        groups[name] = drawing
        factor, = transform(drawing, "scale", 1)
        rect = drawing.find(path)
        assert set(rect.attrib) == {"id", "x", "y", "width", "height", "fill"}
        left, top, size, height = (float(rect.get(k)) for k in ("x", "y", "width", "height"))
        assert abs(size * factor - length) < 1e-8, name + " page length"
        assert abs(factor * (360, 240)[index] - widths[index]) < 1e-8
        if name == "riverBar":
            assert (left, top, height) == (30, 18, 18)
            assert mark["fill"] == "teal" and rect.get("fill") == ROLES[theme][2]
        else:
            assert (left, top, height) == ((20, 12, 12) if index else (30, 54, 18))
            assert mark["fill"] == "ink" and rect.get("fill") == ROLES[theme][1]
        assert mark["a"] == dict(x=left, y=top) and mark["b"]["y"] == top + height
        assert abs(mark["b"]["x"] - left - size) < 1e-8
        assert (left + size) * factor < widths[index]
    return groups


def check(run, journey):
    def compare(data, lengths, key="dusk", values=(18, 12), *, separate=True, width=408, unit="min", tall=False,
                widths=None):
        pick = "--pick", "pair", key
        report = run.inspect(data, *pick)
        assert not report["notices"]
        marks = bar_marks(data, report, key, values, separate, unit)
        for theme in ("light", "dark"):
            root = page(run.render(data, width, theme, *pick), width, theme)
            assert root.findtext(NS + "title") == f"journeys · pair = {key}"
            lines = root.findall(f"{NS}text[@font-size='18']")
            assert "".join(t.text for t in lines) == report["caption"]
            groups = measure(root, width, theme, marks, lengths, tall, widths)
            if separate and width == 789:
                # Keep the correct raw rectangle but reuse the previous page's transform.
                groups["parkBar"].set("transform", f"scale({358 / 240})")
                run.broken(measure, "parkBar page length", root, width, theme, marks, lengths)

        return [(m["row"], m["centre"]) for m in report["frames"][1]["marks"] if m["row"]]

    points = compare(journey, (90, 60), separate=False)
    compare(journey, (85, 60), "noon", (17, 12), separate=False)
    # Both bars still gain five units per minute, but the first ten minutes disappear.
    cut = journey.replace(b"0..24 min to 30..150", b"10..24 min to 30..100")
    compare(cut, (40, 10), separate=False)

    old = b"  parkBar = rect (30,54) (length(pair.park),72) fill ink\n"
    frame = b"frame 240 120 {\n"
    assert journey.count(old) == journey.count(frame) == 1
    park = (b"  parkLength = scale 0..24 min to 20..100\n"
            b"  parkBar = rect (20,12) (parkLength(pair.park),24) fill ink\n")
    split = journey.replace(old, b"").replace(frame, frame + park)
    # Keep the plotted points in place. The horizontal range now extends
    # beyond the drawing, so only the written key can show both ends.
    split = split.replace(b"0..24 min to 20..220", b"0..30 min to 20..270")
    zoomed = compare(split, (90, 60))
    assert len(points) == 4 and zoomed == points
    # Stacking alone does not synchronize scales. The second panel hits
    # the 540-unit height limit and gets only 216 of the available 360.
    compare(split.replace(b"240 120", b"240 600"), (90, 36), tall=True)
    wide = split.replace(b"20..100", b"20..140")
    compare(wide, (90, 90))
    compare(wide, (85, 90), "noon", (17, 12))
    compare(wide, (60, 90), "dawn", (12, 12))
    compare(wide.replace(b"0..24 min to 20..140", b"0..36 min to 20..140"), (90, 60))

    # Both axes of the separate plot still include the new point at (50, 100).
    hundred = split.replace(b"dusk 18 12", b"dusk 50 100").replace(b"0..24 min", b"0..100 min")
    hundred = hundred.replace(b"0..30 min to 20..270", b"0..125 min to 20..270")
    double = hundred.replace(b"0..100 min to 20..100", b"0..200 min to 20..100")
    compare(double, (60, 60), values=(50, 100))
    compare(hundred, (60, 120), values=(50, 100))
    compare(double.replace(b"20..100", b"20..180"), (60, 120), values=(50, 100))

    # Equal numerical gains can encode incomparable quantities. A scale alone cannot retype a cell.
    wrong = split.replace(b"min to 20..100", b"cm to 20..100")
    error, = run.refuse(wrong, "unit_mismatch", "inspect")["diagnostics"]
    assert spelling(wrong, error["span"]) == "parkLength(pair.park)"
    mixed = wrong.replace(b"park min", b"park cm").replace(b"min to 110..48", b"cm to 110..48")
    compare(mixed, (90, 60), unit="cm")

    # One extra page unit goes to Park alone at 789. At 790 River catches up.
    close = "close", (18, 17.999)
    for width in (787, 788, 789, 790):
        left, right = SLOTS[width]
        compare(split, (left / 4, right * 17.999 / 72), *close, width=width)
    compare(journey, (314 / 4, 314 * 17.999 / 72), *close, separate=False, width=789, widths=NUMBERED)
