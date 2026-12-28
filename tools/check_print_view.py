"""Check the actual native print surfaces with only standard-library PNG tools."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from check_rows_view import png_size, rgb_rows

EXAMPLES = Path(__file__).resolve().parents[1] / "examples/composition"


def rgb(value):
    return tuple(bytes.fromhex(value.removeprefix("#")))


def close(actual, expected, tolerance=6):
    return len(actual) == len(expected) and max(abs(a - b) for a, b in zip(actual, expected)) <= tolerance


class Probe:
    """Find a paper edge independently of system font metrics, then sample in authored units."""

    def __init__(self, rows, left, zoom, width, height, paper, inset=6, second=None):
        self.rows, self.left, self.k = rows, left, zoom
        offsets = (inset,) if second is None else (inset, second)
        columns = [round(left + offset * zoom) for offset in offsets]
        scan = [any(close(self.pixel(x, y), paper, 3) for x in columns) for y in range(len(rows))]
        # A white print and the Light toolbar can share an exact colour.
        # Find the complete uninterrupted paper edge, ignoring short runs.
        start = 0
        runs = []
        for y, match in enumerate([*scan, False]):
            if match:
                continue
            if y > start:
                runs.append((start, y))
            start = y + 1
        pages = [(a, b) for a, b in runs if abs(b - a - height * zoom) <= 3]
        assert len(pages) == 1, (left, zoom, height * zoom, columns, paper, runs[:10])
        start, end = pages[0]
        self.top = (start + end - height * zoom) / 2
        self.width, self.height = width * zoom, height * zoom

    def pixel(self, x, y):
        assert 0 <= y < len(self.rows) and 0 <= x < len(self.rows[y]) // 3
        return tuple(self.rows[y][x * 3:x * 3 + 3])

    def at(self, x, y):
        return self.pixel(int(self.left + self.k * x), int(self.top + self.k * y))

    def inside(self):
        # Leave two screen pixels at each edge for antialiasing over the host.
        l, r = round(self.left) + 2, round(self.left + self.width) - 2
        t, b = round(self.top) + 2, round(self.top + self.height) - 2
        return b"".join(row[l*3:r*3] for row in self.rows[t:b])

    def ink_count(self, a, b, ink):
        return sum(close(self.pixel(x, y), ink, 32)
                   for y in range(int(self.top + self.k*a[1]), int(self.top + self.k*b[1]))
                   for x in range(int(self.left + self.k*a[0]), int(self.left + self.k*b[0])))


class Run:
    def __init__(self, viewer, cli, folder):
        self.viewer, self.cli, self.folder = viewer, cli, folder
        self.path, self.output = folder / "The print.glide", folder / "Still.png"
        self.calls = 0

    def invoke(self, data, *args):
        self.calls += 1
        self.path.write_bytes(data)
        process = subprocess.run(args, cwd=self.folder, capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
        assert self.path.read_bytes() == data, "viewer or CLI changed source"
        return process

    def inspect(self, data, *args):
        p = self.invoke(data, self.cli, "inspect", self.path, *args)
        assert not p.stderr and p.returncode == 0, (args, p.stderr[:200])
        assert set(self.folder.iterdir()) == {self.path}
        report = json.loads(p.stdout)
        assert report["ok"] is True and report["schema"] == "glide-trial/1"
        return report

    def capture(self, data, *args, width=960, height=980, theme="light", refused=None):
        assert not self.output.exists()
        p = self.invoke(data, self.viewer, self.path, *args, "--width", str(width), "--height", str(height),
                        "--theme", theme, "--headless-render", self.output, "--frames", "2")
        if refused is not None:
            assert p.returncode == refused and p.stderr and set(self.folder.iterdir()) == {self.path}, (args, p.stderr)
            return
        assert p.returncode == 0 and not p.stderr, (args, width, theme, p.returncode, p.stderr[:250])
        assert set(self.folder.iterdir()) == {self.path, self.output}
        raw = self.output.read_bytes()
        self.output.unlink()
        assert png_size(raw) == (width, height)
        return raw


def gardens(rows, report, width):
    probes = []
    x = 24.0
    cell = (width - 48) if width == 320 else (width - 48 - 32) / 3
    for frame in report["frames"]:
        paper = rgb(frame["ground"]["hex"])
        k = cell / frame["width"]
        tile = Probe(rows, x, k, frame["width"], frame["height"], paper)
        by_path = {m["path"]: m for m in frame["marks"]}
        # Centre, eye and well are concentric. Drawing the centre first or
        # batching by colour gives different pixels in this interval.
        for name, offset in [("pupil", 0), ("eye", 8), ("well", 13.5), ("halo", 21)]:
            m = by_path["flower." + name]
            expected = rgb(m["ink"]["hex"])
            actual = tile.at(m["centre"]["x"] + offset, m["centre"]["y"])
            assert close(actual, expected), (width, frame["number"], name, actual, expected)
        # Check the rendered curves, not just an identical border.
        colour = rgb(by_path["flower.leaf[0].outerLeft"]["ink"]["hex"])
        assert tile.ink_count((54, 78), (300, 328), colour) > 500
        # Text is a native layer above the backing. A blank canvas cannot pass.
        for key in ("title", "studio", "edition", "event"):
            m = by_path[key]
            x0, y0 = m["at"]["x"], m["at"]["y"]
            delta = min(90, x0 - 24, frame["width"] - x0 - 24)
            count = tile.ink_count((x0 - delta, y0 - m["size"] * .8), (x0 + delta, y0 + 1), rgb(m["ink"]["hex"]))
            assert count > 4, (width, frame["number"], key, count)
        probes.append(tile)
        if width != 320:
            x += cell + 16
    starts = [p.top for p in probes]
    if width == 320:
        assert all(13 <= b.top - (a.top + a.height) <= 19 for a, b in zip(probes, probes[1:])), starts
    else:
        assert max(starts) - min(starts) <= 1, starts
    return [(round(p.left + p.width) - round(p.left) - 4, p.inside()) for p in probes]


def differences(before, after):
    """Report the pixel count, crop bounds and largest channel change in each altered print."""
    assert len(before) == len(after) == 3
    result = {}
    for i, ((width, a), (other, b)) in enumerate(zip(before, after), 1):
        assert width == other and len(a) == len(b), (i, width, other, len(a), len(b))
        if a == b:
            continue
        pixels = [j for j in range(0, len(a), 3) if a[j:j+3] != b[j:j+3]]
        ys, xs = zip(*(divmod(j // 3, width) for j in pixels))
        peak = max(abs(x - y) for x, y in zip(a, b))
        result[i] = (len(pixels), (min(xs), min(ys), max(xs), max(ys)), peak)
    return result


def check(run):
    garden = (EXAMPLES / "garden.glide").read_bytes()
    wheel = (EXAMPLES / "wheels.glide").read_bytes()
    g = run.inspect(garden)
    originals = {}
    for width in (320, 960):
        for theme in ("light", "dark"):
            raw = run.capture(garden, width=width, height=1600 if width == 320 else 920, theme=theme)
            pages = gardens(list(rgb_rows(raw)), g, width)
            if theme == "dark":
                assert raw != originals[width][0]
                if pages != originals[width][1]:
                    light = originals[width][1]
                    repeat = run.capture(garden, width=width, height=1600 if width == 320 else 920)
                    again = gardens(list(rgb_rows(repeat)), g, width)
                    raise AssertionError((width, "theme", differences(light, pages), "light repeat", differences(light, again)))
            else:
                originals[width] = (raw, pages)
    assert garden.count(b"bloom(10,rose") == 1
    changed = garden.replace(b"bloom(10,rose", b"bloom(10,plum")
    edited = gardens(list(rgb_rows(run.capture(changed, height=920))), run.inspect(changed), 960)
    original = originals[960][1]
    delta = differences(original, edited)
    if list(delta) != [2]:
        repeat = gardens(list(rgb_rows(run.capture(garden, height=920))), g, 960)
        raise AssertionError(("expected only print II to change", delta, "unchanged repeat", differences(original, repeat)))

    kiln = run.capture(wheel)
    assert kiln == run.capture(wheel, "--pick", "exhibit", "kiln")
    for width in (320, 960):
        for theme in ("light", "dark"):
            pick = ("--pick", "exhibit", "dune")
            trace = run.inspect(wheel, *pick)
            w = run.capture(wheel, *pick, theme=theme, width=width)
            assert w != kiln and trace["pick"]["key"] == "dune"
            frame, = trace["frames"]
            points = {a["path"]: a["position"] for a in frame["anchors"]}
            assert points["tower.hub"] == points["wheel.centre"] == {"x": 202, "y": 188}
            paper, ink, gold = (("#FAF9F4", "#152F38", "#8C590A") if theme == "light"
                                else ("#102630", "#F6F2E7", "#EFC668"))
            k = min((width - 48) / frame["width"], 540 / frame["height"])
            # A hill crosses the left paper edge. Read two columns where
            # it has different heights, then require the hill independently.
            p = Probe(list(rgb_rows(w)), (width - frame["width"]*k)/2, k, 620, 424, rgb(paper),
                      inset=10, second=315)
            moss = "#436A33" if theme == "light" else "#AFD777"
            assert p.ink_count((5, 351), (18, 371), rgb(moss)) > 1
            assert close(p.at(202, 188), rgb(ink), 42) and close(p.at(492, 108), rgb(gold))
            assert p.ink_count((370, 224), (563, 252), rgb(ink)) > 6

    # Overlap two different kinds of mark. This catches a renderer that
    # emits all lines and then all discs regardless of lexical order.
    disc = b" disc = circle (90,50) radius 28 fill coral\n"
    line = b" band = line (20,50) (160,50) stroke teal width 16\n"
    prefix = b"glide trial 1\nframe 180 100 fill paper {\n"
    for parts, top in ((disc + line, "#006967"), (line + disc, "#A13F31")):
        data = prefix + parts + b'}\nsay "Order."\n'
        native = run.capture(data, width=320, height=600)
        test = Probe(list(rgb_rows(native)), 24, 272/180, 180, 100, rgb("#FAF9F4"))
        assert close(test.at(90, 50), rgb(top))
    run.capture(garden, "--pick", "exhibit", "kiln", refused=1)
    run.capture(wheel, "--pick", "exhibit", "deleted", refused=1)
    run.capture(wheel, "--pick", "exhibit", "pier", "--compare", refused=2)
    run.capture(wheel, "--scene", "base", refused=1)
    run.capture(wheel, "--preview", "n", "6", refused=1)
    run.capture(wheel.replace(b"size 26 fill ink", b"size 26 fill paper"), refused=1)
    many = b"".join(f" d{i} = circle (90,50) radius 10 fill teal\n".encode() for i in range(256))
    run.capture(prefix + many + b'}\nsay "Over budget."\n', refused=1)
    print(f"PASS  {run.calls} print and inspection calls, labelled pixels, paint order, themes and refusals.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Run python tools/check_print_view.py PATH_TO_VIEWER PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-series-") as temp:
        check(Run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(temp)))
