"""Check startup questions, CLI evidence and native kite pictures.

Each capture starts a new process. Interactive cancellation, stale events,
focus and Return belong to cmd/view/question_tests.blood.
"""
import json
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
from check_print_view import EXAMPLES, Probe, Run, close, rgb
from check_questions import CLASSES, GRID, expected, scale_check
from check_rows_view import rgb_rows

LINEN, POPPY, INDIGO = rgb("FFF8E1"), rgb("B02F2E"), rgb("222B4C")
YARD = ["all"] + ["some"] * 8 + ["none"]
NOT_NEAREST = "choose a nearest setting"


def ribbon_x(value):
    return 25 + 30 * (int(value) - 38)


def marker(report, value, result):
    assert report["sample"]["input"] == value and report["classification"]["result"] == result
    frame, = report["frames"]
    dot, = (m for m in frame["marks"] if m["path"] == "marker.dot")
    assert dot["centre"] == {"x": ribbon_x(value), "y": 218}, dot
    scale_check(report, value, 218, "marker.dot")


def numbers(p):
    """Locate the printed ink under each tick independently of the CLI positions."""
    top, bottom = int(p.top + 232 * p.k), int(p.top + 251 * p.k)
    for tick in GRID:
        centre = p.left + ribbon_x(tick) * p.k
        xs = [x for x in range(round(centre - 14 * p.k), round(centre + 14 * p.k))
              if any(close(p.pixel(x, y), INDIGO, 64) for y in range(top, bottom))]
        assert xs, f"missing printed number {tick}"
        # Use the ink bounds to allow for the side bearings of the two digits.
        error = (xs[0] + xs[-1] + 1) / 2 - centre
        assert abs(error) <= max(2, 1.5 * p.k), f"displaced printed number {tick}"


def rail_dot(p, value):
    # Only the radius-two dot is poppy at eye height. Scan the whole rail
    # so a second dot between ticks also spoils the measured bounds.
    top, bottom = round(p.top + 214 * p.k), round(p.top + 222 * p.k)
    ink = [(x, y) for y in range(top, bottom)
           for x in range(round(p.left), round(p.left + p.width))
           if close(p.pixel(x, y), POPPY, 32)]
    assert ink, f"missing rail dot {value}"
    xs, ys = zip(*ink)
    for axis, pixels, centre in (("x", xs, p.left + ribbon_x(value) * p.k),
                                 ("y", ys, p.top + 218 * p.k)):
        lo, hi = min(pixels), max(pixels) + 1
        # Allow each antialiased edge a physical pixel of uncertainty.
        assert abs(hi - lo - 4 * p.k) <= 2, (value, axis, lo, hi, p.k)
        assert abs((lo + hi) / 2 - centre) <= 1, f"displaced rail dot {value} on {axis}"
    assert close(p.at(ribbon_x(value), 218), POPPY, 32), f"unfilled rail dot {value}"


def picture(run, data, args, width, theme, preview=None):
    value = args[args.index("--sample") + 2] if "--sample" in args else "42"
    if preview is not None:
        args += ("--try", preview)
        value = preview
    png = run.capture(data, *args, width=width, height=1600, theme=theme)
    k = min((width - 48) / 320, 540 / 264)
    # Follow the uninterrupted linen edge when the question or caption wraps.
    p = Probe(list(rgb_rows(png)), (width - 320 * k) / 2, k, 320, 264, LINEN)
    surround = rgb("091B23" if theme == "dark" else "E8EEE9")
    assert close(p.pixel(5, int(p.top + 20)), surround), (args, theme)
    assert close(p.at(91, 58), rgb("FDB035")), (args, "missing sun")
    # A preview must replace the starting pennant and its separate rail dot.
    for tick in GRID:
        x = ribbon_x(tick)
        actual = p.at(x, 192)
        assert close(actual, POPPY if tick == value else LINEN), (args, width, tick, actual)
    rail_dot(p, value)
    numbers(p)
    return p


def check_digits(run, data, change, original):
    # Same words in the reading and the same centred ink bounds can hide a
    # swapped number. Compare with a direct, unlinked 46 in the same position.
    def pixels(p):
        x0 = round(p.left + 251 * p.k) * 3
        x1 = round(p.left + 279 * p.k) * 3
        rows = p.rows[round(p.top + 231 * p.k):round(p.top + 252 * p.k)]
        return b"".join(row[x0:x1] for row in rows)

    label = b'label46 = text "46" at tick46.centre offset (0,30)'
    assert data.count(label) == 1
    plain = data.replace(label, b'reference = text "46" at (265,248)')
    wrong = data.replace(label, label.replace(b'"46"', b'"38"'))
    reference = picture(run, plain, change, 960, "light", "46")
    other = picture(run, wrong, change, 960, "light", "46")
    assert reference.top == original.top == other.top
    assert pixels(original) == pixels(reference), "wrong digits under the 46 tick"
    assert pixels(other) != pixels(reference), "a centred 38 replaced 46 without changing its ink"


def recorded_pair(run, data, fog):
    # The original picture is identical for park and fog at 42 m. In a copy,
    # put a bow in clear sky only when the low endpoint is recorded as 38 m.
    marked = data.replace(b"swatch linen", b"test recorded = view.low == 38 m\nswatch linen")
    marked = marked.replace(b"  marker =", b"  extra = if recorded then bow(poppy) at (160,116) else omit\n  marker =")
    for args, drawn, ink in (((), True, INDIGO), (fog, False, LINEN)):
        report = run.inspect(marked, *args)
        branch, = report["frames"][0]["branches"]
        assert branch["path"] == "extra" and branch["drawn"] is drawn
        p = picture(run, marked, args, 320, "light")
        assert close(p.at(160, 116), ink), (args, "wrong bow for selected record")


def reject_shift(run, data, change):
    # At 960 px this moves only the printed 46 by eight pixels. The backing
    # still clears its neighbour. The CLI checks a smaller shift in source units.
    old = b"tick46.centre offset (0,30)"
    assert data.count(old) == 1
    moved = data.replace(old, b"tick46.centre offset (4,30)")
    try:
        picture(run, moved, change, 960, "light", "46")
    except AssertionError as error:
        assert str(error) == "displaced printed number 46", error
    else:
        raise AssertionError("accepted a displaced 46 below an unchanged marker")


def reject_dot_shift(run, data, change):
    # A shift of one radius still leaves red inside the original dot's box.
    old = b"dot = circle (0,0) radius 2 fill poppy"
    assert data.count(old) == 1
    moved = data.replace(old, b"dot = circle (2,0) radius 2 fill poppy")
    try:
        picture(run, moved, change, 960, "light", "46")
    except AssertionError as error:
        assert error.args == ("displaced rail dot 46 on x",), error
    else:
        raise AssertionError("accepted a displaced dot below an unchanged pennant")


def question(run, data, goal, nearest, *, start="42", classes=CLASSES, pick=()):
    args = pick if start == "42" else (*pick, "--sample", "ribbon", start)
    report = run.inspect(data, *args, "--compare", "coverage", goal)
    answer = expected(start, goal, nearest, classes)
    assert report["comparison"] == answer, report["comparison"]
    assert report["pick"]["key"] == (pick[-1] if pick else "park")
    assert report["sample"]["temporary"] is (start != "42")
    marker(report, start, answer["result"])
    return (*args, "--question", "coverage", goal)


def refuse(run, data, *args, reason=NOT_NEAREST):
    # A failed print or window creation also exits 1. Require the question's
    # diagnostic and an empty output directory apart from the unchanged input.
    assert not run.output.exists()
    proc = run.invoke(data, run.viewer, run.path, *args, "--width", "320", "--height", "1600",
                      "--theme", "dark", "--headless-render", run.output, "--frames", "2")
    assert proc.returncode == 1 and not proc.stdout, (args, proc.returncode, proc.stderr)
    assert reason in proc.stderr.decode(), (args, proc.stderr)
    assert set(run.folder.iterdir()) == {run.path}


def incomplete(run, data, error, reason, pick=(), attempt=()):
    proc = run.invoke(data, run.cli, "inspect", run.path, *pick, "--compare", "coverage", "change")
    assert proc.returncode == 1 and not proc.stdout and set(run.folder.iterdir()) == {run.path}
    failure = json.loads(proc.stderr)
    assert failure["schema"] == "glide-trial/1" and failure["ok"] is False
    assert failure["diagnostics"][0]["code"] == error, failure
    assert not {"comparison", "nearest", "rows", "frames", "sample"}.intersection(failure)
    if error == "invalid_pose":
        assert "Failed at 47 m. Checked 9 settings." in failure["diagnostics"][0]["message"]
        assert failure["diagnostics"][1]["code"] == "sqrt_domain"
    refuse(run, data, *pick, "--question", "coverage", "change", *attempt, reason=reason)


def check(run):
    fixture = EXAMPLES / "kite.glide"
    data = fixture.read_bytes()
    base = run.inspect(data)
    marker(base, "42", "some")
    for value, result in (("38", "all"), ("39", "some"), ("46", "none")):
        marker(run.inspect(data, "--sample", "ribbon", value), value, result)

    refuse(run, data, "--question", "typo", "change", reason="Unknown classification. Use --question coverage")
    earlier = question(run, data, "change", ["38"], start="41")
    refuse(run, data, *earlier, "--try", "46", reason="choose a nearest setting.")
    change = question(run, data, "change", ["38", "46"])
    picture(run, data, change, 320, "light")
    picture(run, data, change, 320, "dark", "38")
    picture(run, data, change, 320, "light", "46")
    original = picture(run, data, change, 960, "light", "46")
    check_digits(run, data, change, original)
    reject_shift(run, data, change)
    reject_dot_shift(run, data, change)
    guarantee = question(run, data, "all", ["38"])
    picture(run, data, guarantee, 960, "dark", "38")
    refuse(run, data, *guarantee, "--try", "46")
    none = question(run, data, "none", ["46"])
    picture(run, data, none, 320, "light", "46")
    refuse(run, data, *none, "--try", "47")  # Matches, but farther away.

    # The two targets from 45 also happen to be correct from 42. Check the
    # starting picture for each goal before testing its requested preview.
    for goal, target, other, theme in (("all", "38", "46", "light"), ("none", "46", "38", "dark")):
        held = question(run, data, goal, [target], start="45")
        picture(run, data, held, 320, theme)
        picture(run, data, held, 320, theme, target)
        refuse(run, data, *held, "--try", other)
    satisfied = question(run, data, "all", ["38"], start="38")
    picture(run, data, satisfied, 320, "light", "38")
    held = question(run, data, "change", ["39"], start="38")
    picture(run, data, held, 320, "light", "39")
    refuse(run, data, *held, "--try", "46")

    yard = ("--pick", "view", "yard")
    higher = question(run, data, "none", ["47"], classes=YARD, pick=yard)
    marker(run.inspect(data, *yard, "--sample", "ribbon", "47"), "47", "none")
    picture(run, data, higher, 960, "dark", "47")
    refuse(run, data, *higher, "--try", "46")

    # Reopen the same path with the same starting class and a different high
    # endpoint. The old right-hand tie is now one step short of changing class.
    moved = data.replace(b"park 38 45", b"park 38 46")
    single = question(run, moved, "change", ["38"], classes=YARD)
    picture(run, moved, single, 320, "dark", "38")
    refuse(run, moved, *single, "--try", "46")
    empty = data.replace(b"park 38 45", b"park 37 47")
    absent = question(run, empty, "change", [], classes=["some"] * 10)
    picture(run, empty, absent, 320, "dark")
    refuse(run, empty, *absent, "--try", "38", reason="No setting matches this goal.")

    fog = ("--pick", "view", "fog")
    missing = run.inspect(data, *fog)
    marker(missing, "42", "missing")
    assert missing["pick"]["key"] == "fog" and "comparison" not in missing
    low, high = (missing["classification"][key] for key in ("low", "high"))
    assert low["kind"] == "missing" and low["value"] is None and high["value"] == "45"
    picture(run, data, fog, 960, "light")
    recorded_pair(run, data, fog)
    incomplete(run, data, "missing_evidence", "endpoint is missing", fog)
    refuse(run, data, *fog, *change, "--try", "38", reason="endpoint is missing")
    # Even the first match must be withheld when the final pose fails.
    late = data.replace(b"classify coverage", b"let reach = sqrt(46 - ribbon/1 m)\nclassify coverage")
    incomplete(run, late, "invalid_pose", "failed at 47 m", attempt=("--try", "38"))
    incomplete(run, data.replace(b"38..47", b"0..64"), "comparison_limit", "exceeds the grid")
    assert run.inspect(data) == base and fixture.read_bytes() == data
    assert run.calls == 59, run.calls
    print(f"PASS  {run.calls} commands, startup previews, printed scale, missing and incomplete questions.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Run python tools/check_question_view.py PATH_TO_VIEWER PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-question-view-") as folder:
        check(Run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(folder)))
