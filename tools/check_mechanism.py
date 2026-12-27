"""Check sampled mechanisms against independent geometry, using only CLI inspection."""

import json
import math
from pathlib import Path
import subprocess
import sys

EXAMPLES = Path(__file__).resolve().parents[1] / "examples/composition"
TOL = 0.001  # Model units


def inspect(cli, source, name, degrees, steps, *, default=False, error=None):
    args = [cli, "inspect", "-"]
    if not default:
        args.extend(["--sample", name, str(degrees)])
    p = subprocess.run(args, input=source, capture_output=True, timeout=10)
    assert p.returncode == int(error is not None), (args, p.returncode, p.stderr[:300])
    assert not (p.stdout if error else p.stderr), args
    doc = json.loads(p.stderr if error else p.stdout)
    assert doc["schema"] == "glide-trial/1" and doc["ok"] is (error is None)
    if error:
        failure = doc["diagnostics"][0]
        assert failure["code"] == error and not {"sample", "frames", "words"}.intersection(doc)
        span = failure["span"]
        assert source[span["start"]:span["end"]] == b"sqrt"
        return
    assert doc["command"] == "inspect" and doc["bytes"] == len(source)
    sample = doc["sample"]
    assert type(sample["current"]) in (int, float)
    assert (sample["name"], sample["current"], sample["unit"]) == (name, degrees, "deg")
    assert sample["initial"] == 90 and sample["steps"] == steps and sample["temporary"] is (not default)
    assert sample["terms"][0]["name"] == name
    terms = {t["name"]: t for t in sample["terms"]}
    assert terms[name]["value"] == degrees and terms[name]["unit"] == "deg"
    assert len(terms) == len(sample["terms"])
    assert all(type(t["value"]) in (int, float) and math.isfinite(t["value"]) for t in terms.values())
    frame, = doc["frames"]
    marks = {m["path"]: m for m in frame["marks"]}
    assert len(marks) == frame["mark_count"] == len(frame["marks"])
    return marks, terms


def slider_on_rail(pin, rod):
    """On the right of the pin, distance to the rail point increases with x."""
    low, high = pin[0], pin[0] + rod
    assert math.dist(pin, (low, 0)) <= rod <= math.dist(pin, (high, 0))
    for _ in range(45):
        mid = (low + high) / 2
        if math.dist(pin, (mid, 0)) < rod:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def fits(pin, slider, rod):
    return slider >= pin[0] and abs(math.dist(pin, (slider, 0)) - rod) <= TOL


def crank_pose(cli, source, degrees, rod=5):
    marks, terms = inspect(cli, source, "angle", degrees, 361)
    driver, arm = marks["driver"], marks["arm"]
    assert driver["a"] == marks["hub.bolt"]["centre"] == {"x": 100, "y": 110}
    assert driver["b"] == arm["a"] == marks["pin.bolt"]["centre"]
    assert arm["b"] == marks["guide.bolt"]["centre"] and arm["b"]["y"] == 110
    shoe = marks["block.outer"]
    assert shoe["a"]["x"] == shoe["b"]["x"] == arm["b"]["x"]
    assert (shoe["a"]["y"] + shoe["b"]["y"]) / 2 == 110
    pin = ((arm["a"]["x"] - 100) / 25, (110 - arm["a"]["y"]) / 25)
    slider = (arm["b"]["x"] - 100) / 25
    theta = math.radians(degrees)
    expected = (3 * math.cos(theta), 3 * math.sin(theta))
    assert math.dist(pin, expected) <= TOL and abs(math.hypot(*pin) - 3) <= TOL, degrees
    assert fits(pin, slider, rod) and abs(slider - slider_on_rail(expected, rod)) <= TOL, degrees
    values = {"radius": 3, "rod": rod, "horizontal": pin[0], "height": pin[1],
              "reach": slider - pin[0], "slider": slider, "pinX": arm["a"]["x"],
              "pinY": arm["a"]["y"], "shoeX": arm["b"]["x"]}
    for name, value in values.items():
        assert terms[name]["unit"] == "" and abs(terms[name]["value"] - value) < 1e-8, (degrees, name)
    return pin, slider


def crank(cli):
    source = (EXAMPLES / "crank.glide").read_bytes()
    poses = [crank_pose(cli, source, degree) for degree in range(361)]
    travel = [slider for _, slider in poses]
    assert travel[::90] == [8, 4, 2, 4, 8]
    assert all(travel[i] > travel[i + 1] for i in range(180))
    assert all(travel[i] < travel[i + 1] for i in range(180, 360))
    pin, slider = poses[90]
    blended = (travel[0] + travel[180]) / 2
    assert blended == 5 and not fits(pin, blended, 5)
    assert not fits(pin, 2 * pin[0] - slider, 5)  # Same length on the wrong branch.
    short = source.replace(b"let rod = 5", b"let rod = 2")
    inspect(cli, short, "angle", 90, 361, error="sqrt_domain")
    assert crank_pose(cli, short, 0, rod=2)[1] == 5
    print("PASS  361 crank poses, both lengths, positive branch, extrema and impossible rod")


def turntable(cli):
    source = (EXAMPLES / "turntable.glide").read_bytes()
    answers = []
    for cue in range(0, 181, 30):
        marks, terms = inspect(cli, source, "cue", cue, 7, default=cue == 90)
        rod = marks["rod"]
        assert rod["a"] == marks["pivot"]["centre"] == {"x": 80, "y": 115}
        assert rod["b"] == marks["source.bulb"]["centre"]
        for axis in ("x", "y"):
            assert terms[axis]["unit"] == "" and terms[axis]["value"] == rod["b"][axis]
        reach, rise = (rod["b"]["x"] - 80) / 17, (115 - rod["b"]["y"]) / 17
        theta = math.radians(cue)
        assert math.dist((reach, rise), (5 * math.sin(theta), 5 * math.cos(theta))) <= TOL, cue
        for name, value in (("arm", 5), ("reach", reach), ("rise", rise)):
            assert terms[name]["unit"] == "m" and abs(terms[name]["value"] - value) < 1e-8
        low, high = marks["low"]["a"]["x"], marks["high"]["a"]["x"]
        assert (low, high) == (131, 156.5)
        assert (marks["low"]["b"]["x"], marks["high"]["b"]["x"]) == (low, high)
        answers.append("all" if rod["b"]["x"] >= high else "some" if rod["b"]["x"] >= low else "none")
    assert answers == ["none", "none", "some", "all", "some", "none", "none"]
    print("PASS  Seven lantern cues, guide comparison from the inspected positions")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_mechanism.py PATH_TO_GLIDE with assertions enabled.")
    program = Path(sys.argv[1]).resolve()
    crank(program)
    turntable(program)
