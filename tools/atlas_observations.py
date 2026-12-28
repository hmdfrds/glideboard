"""Trace the seed counts to their cells and check the scale of the copied bars."""

from math import isclose

from check_art_svg import NS, coords
from check_choices import check_table
from check_conditions import span, use


COLUMNS = dict(roof="number", garden="number", pond="number", well="number?")
CURRENT = "Bars compare Roof and Garden."
STALE = "Stale copy. Counts changed, so no bars are shown."


def reading(data, report, garden, well, copied):
    check_table(data, report, "seeds", COLUMNS, {"today": ("999", str(garden), "0", well)})
    assert report["pick"] == dict(name="day", key="today", initial="today")
    row, = report["table"]["rows"]
    refs = {c["column"]: dict(column=c["column"], key="today", span=c["span"]) for c in row["cells"]}
    well_text = "not recorded" if well == "_" else well
    counts = f"Seed counts. Roof 999, Garden {garden}, Pond 0, Well {well_text}."
    fresh = garden == copied
    answer = CURRENT if fresh else STALE
    assert report["caption"] == counts + " " + answer == "".join(w["text"] for w in report["words"])
    assert [w for w in report["words"] if "cell" in w] == [
        dict(text=text, span=span(data, "{day." + name + "}"), cell=refs[name])
        for name, text in zip(COLUMNS, ("999", str(garden), "0", well_text))]

    result = "yes" if fresh else "no"
    decision, = report["decisions"]
    assert (decision["name"], decision["result"]) == ("fresh", result)
    assert [(c["left"]["cell"], c["operator"], c["right"]["value"], c["result"])
            for c in decision["comparisons"]] == [
        (refs["roof"], "==", "999", "yes"), (refs["garden"], "==", str(copied), result)]
    definition = span(data, "fresh")
    assert decision["span"] == definition
    speech = use(data, definition, "fresh", result, "say", f'"{CURRENT}"', f'"{STALE}"')
    assert [w for w in report["words"] if "decision" in w] == [
        dict(text=" ", span=speech["span"], decision=speech),
        dict(text=answer, span=span(data, answer), decision=speech)]
    frame, = report["frames"]
    branch, = frame["branches"]
    assert branch["path"] == "bars" and branch["drawn"] is fresh
    assert branch["decision"] == use(data, definition, "fresh", result, "bars =", "counts() at (0,0)", "omit")
    return refs


def chart(frame, garden, fresh):
    assert (frame["width"], frame["height"], frame["ground"]["name"]) == (272, 128, "paper")
    assert all(m["ink"]["name"] == "ink" for m in frame["marks"])
    axis, *marks = frame["marks"]
    assert (axis["path"], axis["kind"], axis["width"]) == ("axis", "line", 2)
    assert axis["a"] == dict(x=36, y=118) and axis["b"] == dict(x=236, y=118)
    if not fresh:
        assert not marks and not frame["instances"]
        return
    assert [(m["path"], m["text"]) for m in marks[-2:]] == [
        ("bars.roofLabel", "Roof 999"), ("bars.gardenLabel", f"Garden {garden}")]
    bars = [("bars.roof", 999, 48)]
    if garden:
        bars.append(("bars.garden", garden, 98))
    assert len(marks) == len(bars) + 2
    for mark, (path, count, y) in zip(marks, bars):
        assert (mark["path"], mark["kind"], mark["width"]) == (path, "line", 12)
        assert mark["a"] == dict(x=36, y=y) and mark["b"]["y"] == y
        assert isclose(mark["b"]["x"] - 36, count / 5, rel_tol=0, abs_tol=1e-9), path + " length"


def check_observations(run):
    def verify(data, garden, well="_", copied=None):
        report = run.inspect(data)
        if copied is None:
            copied = garden
        refs = reading(data, report, garden, well, copied)
        frame, = report["frames"]
        fresh = garden == copied
        chart(frame, garden, fresh)
        for width, theme, root in run.pages(data, report):
            if fresh:
                # Opaque label backings must leave both strokes clear.
                _, ground, clip = root.find(NS + "g")
                scale = float(ground.get("width")) / frame["width"]
                for panel, low, high in ((clip[1], 0, 42), (clip[3], 54, 92)):
                    top, height = coords(panel, "y", "height")
                    assert low * scale <= top < top + height <= high * scale, (width, theme)
        return refs, frame

    data = run.document("observations")
    refs, original = verify(data, 1)
    cell = refs["garden"]["span"]
    verify(data[:cell["start"]] + b"14" + data[cell["end"]:], 14, copied=1)
    for count in (14, 0, 999):
        verify(run.document("observations", "--garden", str(count)), count)

    cell = refs["well"]["span"]
    _, recorded = verify(data[:cell["start"]] + b"0" + data[cell["end"]:], 1, well="0")
    assert recorded == original

    # Both the label and the freshness test still say one. The line depicts fourteen.
    wrong = data.replace(b"(36.2,98)", b"(38.8,98)")
    assert wrong != data
    run.broken(verify, "bars.garden length", wrong, 1)
    run.bad("observations", "range", "--garden", "1000")
    run.bad("observations", "usage", "--garden")
