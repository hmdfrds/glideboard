"""Follow the seam from its source cells to the marker and every proposed setting."""

from functools import partial
import json

from check_choices import check_table as check_records
from check_conditions import span
from check_question_view import refuse
from check_questions import check_table, expected, reject, reject_drift, scale_check
from check_sampling import trace
from .readings import CLASSES, EN, INKS, KEY, MS, edition, prepared, replace


def _bounds(report, data, key, low, high, spelling):
    assert report["pick"] == dict(name="reading", initial="loom", key=key)
    lines = data[data.index(b"rows wash("):].splitlines()[1:3]
    records = {name: (a, b) for name, a, b in (line.decode().split() for line in lines)}
    assert list(records) == ["loom", "faded"]
    assert records[key][0] == ("_" if low is None else str(low))
    assert records[key][1] == (str(high) if spelling is None else spelling), "wrong upper spelling"
    check_records(data, report, "wash", dict(low="cm?", high="cm?"), records)
    row, = (r for r in report["table"]["rows"] if r["key"] == key)
    q = report["classification"]
    for cell, number in zip(row["cells"], (low, high)):
        col = cell["column"]
        ref = dict(key=key, column=col, span=cell["span"])
        assert q[col]["cell"] == ref, "wrong bound source"
        site = span(data, "reading." + col, q["statement"]["start"])
        kind, value = ("missing", None) if number is None else ("number", str(number))
        assert q[col] == dict(source="pick", span=site, cell=ref, unit="cm", kind=kind, value=value)


def traced(report, data, caption, value, answer, key="loom", high=46, low=38, *,
           spelling=None, temporary=False):
    assert report["command"] == "inspect" and report["bytes"] == len(data)
    q = report["classification"]
    stmt = span(data, "classify reach = reading.low .. reading.high >= seam")
    assert q["name"] == "reach" and q["result"] == answer and q["inclusive"] is True
    assert q["statement"] == stmt and q["span"] == span(data, "reach", stmt["start"])
    assert q["operator"] == ">=" and q["operator_span"] == span(data, ">=", stmt["start"])
    _bounds(report, data, key, low, high, spelling)

    drive = span(data, "seam", data.index(b"drive "))
    use = span(data, "seam", stmt["start"])
    link = dict(name="seam", span=use, declaration=drive)
    assert q["input"] == dict(source="drive", span=use, drive=link, unit="cm", kind="number", value=str(value))
    sample = report["sample"]
    assert sample["span"] == drive and sample["input"] == str(value) and sample["temporary"] is temporary
    assert (sample["name"], sample["current"], sample["unit"]) == ("seam", value, "cm")
    assert (sample["initial"], sample["low"], sample["high"], sample["step"], sample["steps"]) == (42, 38, 47, 1, 10)
    assert type(sample["step"]) in (int, float) and type(sample["steps"]) is int

    terms = trace(data, report)
    assert list(terms) == ["seam", "seamX"] and terms["seam"]["value"] == value
    assert [u["name"] for u in terms["seamX"]["uses"]] == ["seam"]
    assert report["caption"] == prepared(caption, value, low, high)
    parts = [w for w in report["words"] if "cell" in w or "term" in w]
    assert [w["span"] for w in parts] == [span(data, s) for s in ("{reading.low}", "{reading.high}", "{seam}")]
    assert [w.get("cell") for w in parts] == [q["low"]["cell"], q["high"]["cell"], None]
    assert parts[-1]["term"]["declaration"] == drive
    assert [w["text"] for w in parts] == [
        "not recorded" if low is None else f"{low} cm", f"{high} cm", f"{value} cm"]

    scale_check(report, value, 202, "marker.point")
    frame, = report["frames"]
    marker, = (m for m in frame["instances"] if m["path"] == "marker")
    assert [u["name"] for u in marker["terms"]] == ["seamX"]
    x = 25 + 30 * (value - 38)
    assert terms["seamX"]["value"] == x and marker["origin"] == dict(x=x, y=0)
    marks = {m["path"]: m for m in frame["marks"]}
    assert marks["marker.head"]["centre"] == dict(x=x, y=18)
    assert marks["marker.e"]["a"] == dict(x=x, y=103)
    assert [m["text"] for m in frame["marks"] if m["kind"] == "text"] == [str(v) for v, _, _ in KEY] + ["cm"]


def comparison(report, value, goal, nearest, classes=CLASSES):
    assert type(value) is int and goal in ("change", "all", "none")
    assert type(nearest) is list and all(type(n) is int for n in nearest)
    answer = expected(str(value), goal, [str(n) for n in nearest], classes)
    answer.update(name="reach", drive="seam", unit="cm")
    temporary = report["sample"]["temporary"]
    assert type(temporary) is bool
    check_table(report, answer, temporary)


def _missing(run, data, caption):
    pick = ("--pick", "reading", "faded")
    for value, _, _ in KEY:
        r = run.inspect(data, *pick, "--sample", "seam", str(value))
        traced(r, data, caption, value, "missing", "faded", low=None, temporary=True)
        assert "comparison" not in r
    for verb in ("inspect", "render"):
        p = run.invoke(data, run.cli, verb, run.path, *pick, "--compare", "reach", "change")
        assert p.returncode == 1 and not p.stdout and set(run.folder.iterdir()) == {run.path}
        error = json.loads(p.stderr)
        assert error["schema"] == "glide-trial/1" and error["ok"] is False
        assert error["diagnostics"][0]["code"] == "missing_evidence"
        assert not {"frames", "sample", "comparison", "nearest", "rows"}.intersection(error)
    refuse(run, data, *pick, "--question", "reach", "all", "--try", "38", reason="endpoint is missing")


def check_inputs(run, data):
    reject_drift(data, run.inspect, 202, "marker.point")
    assert [v for v, _, _ in KEY] == list(range(38, 48))
    for value, result, best in KEY:
        for goal, target in (("change", best), ("all", 38), ("none", 47)):
            r = run.inspect(data, "--sample", "seam", str(value), "--compare", "reach", goal)
            traced(r, data, EN, value, result, temporary=True)
            comparison(r, value, goal, [target])

    # Both records end in 46. Borrow just the other record's byte range.
    original = run.inspect(data)
    traced(original, data, EN, 42, "some")
    decimal = partial(traced, spelling="46.000")
    reject("wrong upper spelling", decimal, original, data, EN, 42, "some")
    original["classification"]["high"]["cell"]["span"] = span(data, "46", data.index(b"  faded "))
    reject("wrong bound source", traced, original, data, EN, 42, "some")
    same = replace(data, b"loom 38 46", b"loom 38 46.000")
    r = run.inspect(same, "--compare", "reach", "change")
    decimal(r, same, EN, 42, "some")
    comparison(r, 42, "change", [38])

    # With a high of 45, changes from 42 tie and 46 already meets the goal of none.
    less = replace(data, b"loom 38 46", b"loom 38 45")
    pair = replace(data, b"faded _ 46", b"faded 38 45")
    shorter = ["all"] + ["some"] * 7 + ["none", "none"]
    for source, key, high, states, changes in (
        (less, "loom", 45, shorter, [38, 46]),
        (pair, "loom", 46, CLASSES, [38]),
        (pair, "faded", 45, shorter, [38, 46]),
    ):
        for value, goal, nearest in ((42, "change", changes), (46, "none", [high + 1])):
            r = run.inspect(source, "--pick", "reading", key, "--sample", "seam", str(value),
                            "--compare", "reach", goal)
            traced(r, source, EN, value, states[value - 38], key, high, temporary=True)
            comparison(r, value, goal, nearest, states)

    # Both 46 and 47 exclude the whole interval. Only 47 costs zero steps.
    for goal, target in (("change", 45), ("none", 47)):
        r = run.inspect(less, "--sample", "seam", "47", "--compare", "reach", goal)
        traced(r, less, EN, 47, "none", high=45, temporary=True)
        comparison(r, 47, goal, [target], shorter)

    wide = replace(data, b"loom 38 46", b"loom 37 47")
    for goal in ("change", "all", "none"):
        r = run.inspect(wide, "--compare", "reach", goal)
        traced(r, wide, EN, 42, "some", high=47, low=37)
        comparison(r, 42, goal, [], ["some"] * 10)
    _missing(run, data, EN)
    _missing(run, edition(data, MS, INKS), MS)
