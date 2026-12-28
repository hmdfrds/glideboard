"""Keep the exact selected reading when the complete page needs more space."""

from copy import deepcopy
from math import isclose

from check_rows import trace
from check_rows_svg import check_readings, check_samples, check_selection, transform
from check_svg import NS, page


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


def reading(run, data, key, minutes, omitted=False):
    flags = "--pick", "pair", key
    report = run.inspect(data, *flags)
    trace(report, data)
    assert report["pick"] == {"name": "pair", "initial": "dusk", "key": key}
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
        _, frame = root.findall(NS + "g")
        check_samples(frame, plot, 1, items, theme)
        check_selection(frame, plot, 1, None if omitted else key, items, theme)
        if omitted:
            assert "mark-1-visit-dusk" not in items and message in description
            assert message in "".join(t.text for t in labels if t.get("font-size") == "16")
        else:
            # The plot is 240 units wide, placed in a 272-unit column. Check
            # against the authored scales independently of the inspected dot.
            centre = ((20 + 200 * minutes / 24) * 272 / 240, 79 * 272 / 240)
            ring = items[f"selected-1-{key}"]
            check_ring(ring, centre)
            if key == "noon":
                wrong = deepcopy(ring)
                wrong.set("transform", f"translate({170 * 272 / 240} {centre[1]})")
                run.broken(check_ring, "ring centre", wrong, centre)

        full = int(root.get("height"))
        short = compact(root, key, caption)
        assert short <= 320 < full
        assert presentation(full, full, short, notices) == "page"
        assert presentation(full - 1, full, short, notices) != "page"
        assert presentation(short, full, short, notices) == ("inspect --text" if omitted else "summary")
        assert presentation(short - 1, full, short, notices) == "inspect --text"
        if key == "noon":
            wrong = deepcopy(root)
            for line in wrong.findall(f"{NS}text[@font-size='18']"):
                wrong.remove(line)
            run.broken(compact, "visible caption", wrong, key, caption)
        screens.append((raw, short, full))
    assert screens[0][1:] == screens[1][1:]
    return plot, screens


def check(run, journey):
    dusk = reading(run, journey, "dusk", 18)
    noon = reading(run, journey, "noon", 17)
    assert noon[0] == dusk[0]  # All plotted positions and axes stay fixed.
    for verb in ("inspect", "render"):
        run.refuse(journey, "unknown_row", verb, "--pick", "pair", "Market")
    assert reading(run, journey, "dusk", 18) == dusk

    # Extend only the illustrative bar scale. At 25 the bar and exact
    # reading remain available, while the plot still stops at 24.
    high = journey.replace(b"0..24 min to 30..150", b"0..30 min to 30..150")
    for value in (24, 25):
        data = high.replace(b"dusk 18 ", f"dusk {value} ".encode())
        reading(run, data, "dusk", value, omitted=value == 25)
    _, short, full = dusk[1][0]
    print(f"Market at 320 wide: full page {full}, proposed summary {short}.")
