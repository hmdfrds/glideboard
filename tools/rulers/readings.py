"""Keep the exact selected reading when the complete page needs more space."""

from copy import deepcopy
from math import isclose

from check_rows_svg import check_ends, check_readings, check_samples, check_selection, transform
from check_svg import NS, ROLES, page

from .bars import bar_marks, measure
from .cells import reference


# "24 min" is 51 wide. With the gap of 12 it takes 63 on the left, and half of it 26 on the right.
PLOT_LEFT = 24 + 63
PLOT_FACTOR = (272 - 63 - 26) / 240


def visible_text(root, theme):
    # Page text has no inline styles or nested transforms. In particular a
    # missing line cannot be replaced by an invisible copy of its words.
    space = "{http://www.w3.org/XML/1998/namespace}space"
    allowed = {"x", "y", "font-size", "font-weight", "fill", space}
    assert set(root.attrib) == {"width", "height", "viewBox", "role", "aria-labelledby",
                                "aria-describedby", "font-family"}
    previous = 0
    for line in root.findall(NS + "text"):
        assert set(line.attrib) == allowed and len(line) == 0, "page text attributes"
        assert line.get(space) == "preserve" and line.get("x") == "24"
        y = int(line.get("y"))
        assert previous + int(line.get("font-size")) <= y < int(root.get("height"))
        previous = y
        accent = line.text.startswith(("Observations · ", "Readings · "))
        assert line.get("fill") == ROLES[theme][2 if accent else 1], "page text paint"


def compact(root, key, caption):
    """Check visible lines in the heading and caption, apart from the table and description."""
    labels = root.findall(NS + "text")
    heading = [t for t in labels if t.get("font-size") in ("20", "25")]
    binding = f"pair = {key}"
    assert [t.text for t in heading] in ([f"journeys · {binding}"], ["journeys", binding]), "selected key"
    words = [t for t in labels if t.get("font-size") == "18"]
    assert "".join(t.text for t in words) == caption, "visible caption"
    block = [labels[0], *heading, *words]
    assert block == labels[:len(block)]
    y = 16
    for line in block:
        y += int(line.get("font-size"))
        assert int(line.get("y")) == y
        y += 8
    # The proposed summary keeps the same baselines and adds a 16-unit bottom margin.
    return y + 16


def presentation(space, full, short, notices):
    """A host choice in this study. A summary cannot drop an omission notice."""
    if space >= full:
        return "page"
    if not notices and space >= short:
        return "summary"
    return "inspect --text"


def check_ring(ring, expected):
    actual = transform(ring, "translate", 2)
    assert all(isclose(a, b, abs_tol=1e-6) for a, b in zip(actual, expected)), "ring centre"


def plot_sources(report, omitted):
    marks = report["frames"][1]["marks"]
    expected = ["dusk", "noon", "dawn", "close"]
    if omitted:
        expected.remove("dusk")
        notice, = report["notices"]
        assert notice["uses"] == [reference(report, "dusk", "river")], "omitted source"
    assert [m["row"] for m in marks] == expected
    for mark in marks:
        refs = [reference(report, mark["row"], col) for col in ("river", "park")]
        assert mark["name"] == "visit" and mark["uses"] == refs, "point sources"


def axis_text(root, plot):
    extents = ("river  0 to 24 min", "park  0 to 24 min")
    directions = ("left to right", "bottom to top")
    labels = [f"{a}  ·  {b}" for a, b in zip(extents, directions)]
    assert [plot["axes"][k]["label"] for k in ("x", "y")] == labels
    assert " ".join(labels) in root.findtext(NS + "desc")
    wrapped = root.findall(f"{NS}text[@font-size='14'][@font-weight='400']")
    assert [t.text for t in wrapped] == [extents[0], directions[0], extents[1], directions[1]], "axis lines"


def placement(frame, start):
    # The stacked 320-wide view has 136 units for the first drawing and
    # 13 + 12 between the two drawings.
    assert transform(frame, "translate", 2) == (PLOT_LEFT, start + 136 + 13 + 12), "plot placement"
    factor, = transform(frame.find(f"{NS}g/{NS}g"), "scale", 1)
    assert isclose(factor, PLOT_FACTOR)


def source_controls(run, report, omitted):
    plot_sources(report, omitted)
    if omitted:
        wrong = deepcopy(report)
        wrong["notices"][0]["uses"] = [reference(report, "dusk", "park")]
        run.broken(plot_sources, "omitted source", wrong, omitted)
    if report["pick"]["key"] == "noon":
        wrong = deepcopy(report)
        # Both dawn cells contain 12. Pointing to River twice still gives the same dot.
        dawn, = [m for m in wrong["frames"][1]["marks"] if m["row"] == "dawn"]
        dawn["uses"][1] = dawn["uses"][0]
        run.broken(plot_sources, "point sources", wrong, omitted)


def noon_controls(run, root, theme, report, marks, placed):
    wrong = deepcopy(root)
    hidden = wrong.find(f"{NS}text[@font-size='18']")
    hidden.set("display", "none")
    run.broken(visible_text, "page text attributes", wrong, theme)
    del hidden.attrib["display"]
    hidden.set("fill", ROLES[theme][0])
    run.broken(visible_text, "page text paint", wrong, theme)
    for line in wrong.findall(f"{NS}text[@font-size='18']"):
        wrong.remove(line)
    run.broken(compact, "visible caption", wrong, "noon", report["caption"])
    wrong = deepcopy(root)
    wrong.find(f".//{NS}rect[@id='mark-0-riverBar']").set("width", "90")
    run.broken(measure, "riverBar page length", wrong, 320, theme, marks, placed)
    wrong = deepcopy(root)
    _, x, _, y = wrong.findall(f"{NS}text[@font-size='14'][@font-weight='400']")
    x.text, y.text = y.text, x.text
    run.broken(axis_text, "axis lines", wrong, report["frames"][1])
    first, frame = root.findall(NS + "g")
    start = transform(first, "translate", 2)[1]
    shifted = deepcopy(frame)
    x, y = transform(frame, "translate", 2)
    shifted.set("transform", f"translate({x + 1} {y})")
    run.broken(placement, "plot placement", shifted, start)


def reading(run, data, key, minutes, lengths, omitted=False):
    flags = "--pick", "pair", key
    report = run.inspect(data, *flags)
    marks = bar_marks(data, report, key, (minutes, 12))
    placed = [length * 272 / 360 for length in lengths]
    caption = f"Market. River {minutes} min. Park 12 min."
    assert report["caption"] == caption
    lines = run.inspect(data, *flags, "--text")
    assert lines[1:3] == [f"Pick  pair = {key}  •  initial dusk", caption]
    assert [s for s in lines if s.startswith("* ")] == [
        f'* {key}  river = {minutes} min  ·  park = 12 min  ·  note = "Market"']
    notices = report["notices"]
    if omitted:
        notice, = notices
        message = "dusk · 25 min · beyond the 0–24 min plot"
        assert notice["keys"] == [key] and notice["code"] == "outside_domain"
        assert notice["message"] == message and lines[-1] == f"[outside_domain] {message}"
    else:
        assert not notices

    source_controls(run, report, omitted)

    plot = report["frames"][1]
    screens = []
    for theme in ("light", "dark"):
        raw = run.render(data, 320, theme, *flags)
        root = page(raw, 320, theme)
        assert root.findtext(NS + "title") == f"journeys · pair = {key}"
        labels = root.findall(NS + "text")
        table = check_readings(labels, report["table"]["rows"], key, 320)
        description = root.findtext(NS + "desc")
        assert description.endswith(table) and caption in description
        items = {e.get("id"): e for e in root.iter() if e.get("id")}
        visible_text(root, theme)
        axis_text(root, plot)
        measure(root, 320, theme, marks, placed)
        first, frame = root.findall(NS + "g")
        start = transform(first, "translate", 2)[1]
        placement(frame, start)
        check_ends(frame, plot, 24, 272)
        check_samples(frame, plot, 1, items, theme)
        check_selection(frame, plot, 1, None if omitted else key, items, theme)
        if omitted:
            wrong = deepcopy(root)
            drawing = wrong.find(f"{NS}g/{NS}g/{NS}g")
            drawing.remove(drawing.find(f"{NS}rect[@id='mark-0-riverBar']"))
            run.broken(measure, "bar identities", wrong, 320, theme, marks, placed)
            assert "mark-1-visit-dusk" not in items and message in description
            assert message in "".join(t.text for t in labels if t.get("font-size") == "16")
        else:
            # The plot is 240 units wide and the numbers leave 183 to it. Check
            # against the authored scales independently of the inspected dot.
            centre = ((20 + 200 * minutes / 24) * PLOT_FACTOR, 79 * PLOT_FACTOR)
            ring = items[f"selected-1-{key}"]
            check_ring(ring, centre)
            if key == "noon":
                wrong = deepcopy(ring)
                wrong.set("transform", f"translate({170 * PLOT_FACTOR} {centre[1]})")
                run.broken(check_ring, "ring centre", wrong, centre)

        full = int(root.get("height"))
        short = compact(root, key, caption)
        assert start == short - 16 + 12
        assert short <= 320 < full
        assert presentation(full, full, short, notices) == "page"
        fallback = "inspect --text" if omitted else "summary"
        assert presentation(full - 1, full, short, notices) == fallback
        assert presentation(short, full, short, notices) == fallback
        assert presentation(short - 1, full, short, notices) == "inspect --text"
        if key == "noon":
            noon_controls(run, root, theme, report, marks, placed)
        screens.append((raw, short, full))
    assert screens[0][1:] == screens[1][1:]
    return plot, screens


def check(run, journey):
    dusk = reading(run, journey, "dusk", 18, (90, 60))
    noon = reading(run, journey, "noon", 17, (85, 60))
    assert noon[0] == dusk[0]  # All plotted positions and axes stay fixed.
    for verb in ("inspect", "render"):
        run.refuse(journey, "unknown_row", verb, "--pick", "pair", "Market")
    restored = reading(run, journey, "dusk", 18, (90, 60))
    assert restored == dusk

    # Extend only the illustrative bar scale. At 25 the bar and exact
    # reading remain available, while the plot still stops at 24.
    high = journey.replace(b"0..24 min to 30..150", b"0..30 min to 30..150")
    for value in (24, 25):
        data = high.replace(b"dusk 18 ", f"dusk {value} ".encode())
        reading(run, data, "dusk", value, (value * 4, 48), omitted=value == 25)
    _, short, full = dusk[1][0]
    assert (short, full) == (162, 1011)
    print(f"Market at 320 wide: full page {full}, proposed summary {short}.")
