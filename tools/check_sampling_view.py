"""Compare native mechanism pixels with both CLI geometry and independent poses."""

import json
import math
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
from check_print_view import Run, close, rgb
from check_rows_view import rgb_rows

EXAMPLES = Path(__file__).resolve().parents[1] / "examples/composition"
SIZES = ((320, 1400), (960, 1050))
COLOURS = {
    "light": dict(paper="FAF9F4", ink="152F38", teal="006967", gold="8C590A", coral="A13F31"),
    "dark": dict(paper="102630", ink="F6F2E7", teal="72DED3", gold="EFC668", coral="FFAC91"),
}


class Surface:
    def __init__(self, png, width, theme, w, h):
        self.inks = {key: rgb(value) for key, value in COLOURS[theme].items()}
        self.k = min((width - 48) / w, 540 / h)
        self.left = (width - w * self.k) / 2
        # The six-unit inset is blank from top to bottom in both drawings.
        # Ignore shorter patches of paper in controls above the picture.
        column = round(self.left + 6 * self.k)
        self.rows = []
        start = 0
        for y, row in enumerate(rgb_rows(png)):
            self.rows.append(row)
            if not close(self.pixel(column, y), self.inks["paper"], 4):
                if abs(y - start - h * self.k) <= 3:
                    self.top = (start + y - h * self.k) / 2
                    break
                start = y + 1
        else:
            raise AssertionError(("missing complete paper edge", width, theme, w, h))

    def pixel(self, x, y):
        assert 0 <= y < len(self.rows) and 0 <= x < len(self.rows[y]) // 3
        return tuple(self.rows[y][3*x:3*x+3])

    def at(self, point, role):
        x, y = point
        actual = self.pixel(int(self.left + x*self.k), int(self.top + y*self.k))
        assert close(actual, self.inks[role], 20), (point, role, actual, self.inks[role])

    def bearing(self, point, role, offset=0):
        """Locate a four-unit paper bolt or highlight within its coloured rim."""
        x, y = point
        cx = self.left + (x + offset) * self.k
        cy = self.top + (y + offset) * self.k
        r = 5.5 * self.k
        dots = [(i + .5, j + .5)
                for j in range(round(cy-r), round(cy+r))
                for i in range(round(cx-r), round(cx+r))
                if close(self.pixel(i, j), self.inks["paper"], 20)]
        area = math.pi * (4 * self.k)**2
        assert .35 * area < len(dots) < 1.4 * area, (role, point, len(dots), area)
        centre = tuple(sum(axis) / len(dots) for axis in zip(*dots))
        assert math.dist(centre, (cx, cy)) < 1.6, (role, point, centre, cx, cy)
        self.at((x + 6.5, y), role)
        self.at((x, y + 6.5), role)


def position(p):
    return p["x"], p["y"]


def pose(run, data, name, degrees, *extra):
    args = ("--sample", name, f"{degrees}.000", *extra)
    doc = run.inspect(data, *args)
    sample = doc["sample"]
    assert doc["bytes"] == len(data) and sample["temporary"] is True
    assert (sample["name"], sample["current"], sample["unit"]) == (name, degrees, "deg")
    frame, = doc["frames"]
    marks = {m["path"]: m for m in frame["marks"]}
    theta = math.radians(degrees)
    if name == "angle":
        size = (350, 220)
        old_rim = (106.5, 35)  # Pin at the authored 90 degrees.
        hub = (100, 110)
        pin = (100 + 75 * math.cos(theta), 110 - 75 * math.sin(theta))
        shoe = (pin[0] + math.sqrt(125**2 - (110 - pin[1])**2), 110)
        bearings = [(hub, "gold", 0), (pin, "teal", 0), (shoe, "coral", 0)]
        links = [("driver", hub, pin, "gold"), ("arm", pin, shoe, "teal")]
        assert abs(marks["block.inner"]["a"]["x"] - shoe[0]) < .025
    else:
        size = (300, 230)
        old_rim = (171.5, 115)  # Bulb at the authored 90 degrees.
        pivot = (80, 115)
        lamp = (80 + 85 * math.sin(theta), 115 - 85 * math.cos(theta))
        bearings = [(pivot, "coral", 0), (lamp, "gold", -2)]
        links = [("rod", pivot, lamp, "ink")]
        assert math.dist(position(marks["source.bulb"]["centre"]), lamp) < .017
    assert (frame["width"], frame["height"]) == size
    for path, a, b, _ in links:
        assert math.dist(position(marks[path]["a"]), a) < .025, (args, path)
        assert math.dist(position(marks[path]["b"]), b) < .025, (args, path)
    if extra:
        assert doc["pick"]["key"] == "pair"
        assert math.dist(position(marks["signals.lens[1].dot"]["centre"]), (242, 133)) < .001
    for width, height in (SIZES[:1] if extra else SIZES):
        for theme in (("dark",) if extra else ("light", "dark")):
            raw = run.capture(data, *args, width=width, height=height, theme=theme)
            picture = Surface(raw, width, theme, *size)
            picture.at(old_rim, "paper")
            for centre, role, offset in bearings:
                picture.bearing(centre, role, offset)
            for _, a, b, role in links:
                picture.at(((a[0]+b[0])/2, (a[1]+b[1])/2), role)
            if extra:
                picture.at((242, 133), "coral")  # The default row has only the upper light.


def refused(run, data, name, value, code):
    args = ("--sample", name, value)
    p = run.invoke(data, run.cli, "inspect", run.path, *args)
    assert p.returncode == 1 and not p.stdout, (args, p.stderr[:250])
    report = json.loads(p.stderr)
    assert report["ok"] is False and report["diagnostics"][0]["code"] == code
    assert not {"frames", "words", "sample"}.intersection(report)
    assert set(run.folder.iterdir()) == {run.path}
    p = run.invoke(data, run.viewer, run.path, *args, "--headless-render", run.output)
    assert p.returncode == 1 and not p.stdout and f"[{code}]".encode() in p.stderr, (args, p.stderr[:250])
    assert set(run.folder.iterdir()) == {run.path}, (args, "unexpected output")


def check(run):
    crank_path, stage_path = (EXAMPLES / f"{key}.glide" for key in ("crank", "turntable"))
    crank, stage = crank_path.read_bytes(), stage_path.read_bytes()
    for angle in (0, 37):
        pose(run, crank, "angle", angle)
    for cue in (30, 180):
        pose(run, stage, "cue", cue)

    # The row controls the second light independently of the stage angle.
    table = b"rows cues(lamps number) {\n  single 1\n  pair 2\n}\npick seen from cues at single\n"
    parts = (b"part light() {\n  dot = circle (0,-18) radius 5 fill coral\n}\n"
             b"part lights(n count) {\n  repeat step in n {\n    lens = light() turn (360*step/n)\n  }\n}\n")
    joined = stage.replace(b"drive cue", table + b"drive cue").replace(b"part lamp()", parts + b"part lamp()")
    joined = joined.replace(b"  tag =", b"  signals = lights(seen.lamps) at (242,115)\n  tag =")
    pose(run, joined, "cue", 60, "--pick", "seen", "pair")
    refused(run, stage, "cue", "15", "off_grid")
    refused(run, crank, "missing", "0", "unknown_drive")
    refused(run, crank.replace(b"let rod = 5", b"let rod = 2"), "angle", "90", "sqrt_domain")
    assert crank_path.read_bytes() == crank and stage_path.read_bytes() == stage
    print(f"PASS  {run.calls} native and CLI calls, 17 sampled PNGs, independent geometry and safe refusals")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Run python tools/check_sampling_view.py PATH_TO_VIEWER PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-poses-") as folder:
        check(Run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(folder)))
