"""Check headless observation selections against the compiled CLI on temporary copies."""

import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib

sys.dont_write_bytecode = True
from check_rows_svg import end_numbers, number_bands
from check_view import png_size

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "observations"


def rgb_rows(raw):
    """Reverse the five PNG filters on the viewer's 8-bit, noninterlaced RGB output."""
    width, height, *encoding = struct.unpack_from(">2I5B", raw, 16)
    assert encoding == [8, 2, 0, 0, 0], encoding
    offset, packed = 8, bytearray()
    while offset < len(raw):
        size, kind = struct.unpack_from(">I4s", raw, offset)
        if kind == b"IDAT":
            packed.extend(raw[offset + 8:offset + 8 + size])
        offset += size + 12
    data = zlib.decompress(packed)
    stride = width * 3
    assert len(data) == height * (stride + 1)
    yield from unfilter(data, stride, 3)


def unfilter(data, stride, pixel_bytes):
    """Restore RGB or RGBA rows after the caller verifies the native PNG envelope."""
    above = bytearray(stride)
    for start in range(0, len(data), stride + 1):
        mode = data[start]
        assert mode <= 4
        row = bytearray(data[start + 1:start + stride + 1])
        if mode == 2:
            row = bytearray((a + b) & 255 for a, b in zip(above, row)) if any(row) else above
        elif mode:
            for i, value in enumerate(row):
                left = row[i - pixel_bytes] if i >= pixel_bytes else 0
                up = above[i]
                if mode == 1:
                    predictor = left
                elif mode == 3:
                    predictor = (left + up) // 2
                else:  # Paeth, with ties resolved left, up, diagonal.
                    corner = above[i - pixel_bytes] if i >= pixel_bytes else 0
                    dl, du, dc = abs(up - corner), abs(left - corner), abs(left + up - 2 * corner)
                    predictor = left if dl <= du and dl <= dc else up if du <= dc else corner
                row[i] = (value + predictor) & 255
        above = row
        yield row


def paper_bands(pixel, x, y, radius, paper, ink):
    """Mean paper coverage on either side of the ink edge, in page pixels."""
    delta = [p - i for p, i in zip(paper, ink)]
    norm = sum(d * d for d in delta)
    values = [[], [], []]
    for py in range(int(y - radius - 2), int(y + radius + 3)):
        for px in range(int(x - radius - 2), int(x + radius + 3)):
            distance = math.hypot(px + .5 - x, py + .5 - y) - radius
            for band, offset in zip(values, (-1.125, 0, 1.125)):
                if abs(distance - offset) < .375:
                    band.append(sum((c - i) * d for c, i, d in zip(pixel(px, py), ink, delta)) / norm)
    assert all(len(band) >= 12 for band in values)
    return tuple(sum(band) / len(band) for band in values)


def visible_rim(bands):
    inside, seam, outside = bands
    return min(inside, outside) > .25 and min(inside, outside) > seam + .15


def small_bands(pixel, x, y, radius, paper, ink):
    """Return mean paper colour at the ink edge and just outside it."""
    # The smallest outline has only a handful of pixel centres. Average
    # their antialiasing weights before testing the ink, not a vote per pixel.
    edge = max(1.25, radius)
    delta = [p - i for p, i in zip(paper, ink)]
    norm = sum(d * d for d in delta)
    seam, outside = [], []
    for py in range(int(y) - 5, int(y) + 6):
        for px in range(int(x) - 5, int(x) + 6):
            distance = math.hypot(px + .5 - x, py + .5 - y) - edge
            if abs(distance) <= .5 or .75 <= distance <= 1.5:
                band = seam if abs(distance) <= .5 else outside
                band.append(sum((c - i) * d for c, i, d in zip(pixel(px, py), ink, delta)) / norm)
    assert len(seam) >= 6 and len(outside) >= 6
    return sum(seam) / len(seam), sum(outside) / len(outside)


def small_rim(seam, outside):
    return 1 - seam > .65 and outside > seam + .15


def number_patch(pixel, x, y, width, paper, ink):
    """Ink coverage in the 16 pixel line of one centred number."""
    delta = [i - p for p, i in zip(paper, ink)]
    norm = sum(d * d for d in delta)
    left, top = round(x - width / 2), round(y - 8)
    return [[sum((c - p) * d for c, p, d in zip(pixel(px, py), paper, delta)) / norm
             for px in range(left, left + width)] for py in range(top, top + 16)]


def ink_span(patch):
    """First and last inked column, then first and last inked line. None for an empty place."""
    columns = [i for i in range(len(patch[0])) if max(row[i] for row in patch) > .4]
    lines = [i for i, row in enumerate(patch) if max(row) > .4]
    return (columns[0], columns[-1], lines[0], lines[-1]) if columns else None


def readable_number(patch):
    """The glyphs fill half of the estimated text or more and stand in the middle of its place."""
    span = ink_span(patch)
    if not span:
        return False
    left, right, top, bottom = span
    width = len(patch[0])
    # The place has one pixel of padding on each side of the estimate.
    return (right - left + 1 >= (width - 2) / 2 and abs(left + right + 1 - width) <= 4
            and 6 <= bottom - top <= 9 and abs(top + bottom + 1 - 16) <= 3)


def check_pixels(raw, report, dark=False, vacant=None, on_ink=None, patches=None):
    """Project the CLI marks independently onto the viewer's split or stacked canvases."""
    art, plot = report["frames"]
    marks = {m["name"]: m for m in art["marks"]}
    key = report["pick"]["key"]
    width, height = png_size(raw)
    context = (key, width, dark)
    paper, ink, gold, teal, moss = (
        [(16, 38, 48), (246, 242, 231), (239, 198, 104), (114, 222, 211), (175, 215, 119)]
        if dark else
        [(250, 249, 244), (21, 47, 56), (140, 89, 10), (0, 105, 103), (67, 106, 51)]
    )
    left = (24 if width == 960 else 12) + 16 + 14  # outer, figure, frame insets
    room = width - 2 * left
    west, east = number_bands(plot)
    if width == 960:
        room -= 40  # two frame insets and a 12 px gap
        a, b = art["width"] / art["height"], plot["width"] / plot["height"]
        split = int((room - west - east) * a / (a + b))
        right = left + split + 40 + west
        u, v = split / art["width"], (room - split - west - east) / plot["width"]
        offset = 0
    else:
        right = left + west
        u, v = room / art["width"], (room - west - east) / plot["width"]
        offset = u * art["height"] + 36

    rows = []

    def pixel(x, y):
        index = int(x) * 3
        return rows[int(y)][index:index + 3]

    def matches(x, y, color):
        return max(abs(a - b) for a, b in zip(pixel(x, y), color)) <= 8

    # A fixed circle in each example locates both frames even when notices move them.
    sun = marks["sun"]
    column = left + u * sun["centre"]["x"]
    stripe = []
    stream = rgb_rows(raw)
    for y, line in enumerate(stream):
        rows.append(line)
        if matches(column, y, gold):
            stripe.append(y)
        elif stripe:
            break
    assert abs(len(stripe) - 2 * u * sun["radius"]) < 2.5, (context, "sun", stripe)
    top = (stripe[0] + stripe[-1] + 1) / 2 - u * sun["centre"]["y"]
    plot_top = top + offset
    # The numbers under the plot end 28 below it.
    plot_end = plot_top + v * plot["height"] + 28
    assert 0 <= plot_top < plot_end <= height, (context, "clipped plot")
    for line in stream:
        rows.append(line)
        if len(rows) > plot_end + 3:
            break

    spans = []
    for i, (text, wide, at) in enumerate(end_numbers(plot)):
        place = (right + v * at, plot_end - 8) if i < 2 else (right - 12 - wide / 2, plot_top + v * at)
        patch = number_patch(pixel, *place, wide, paper, ink)
        assert readable_number(patch), (context, text, wide, ink_span(patch), "number at its end")
        # Neither an empty line nor half of a number may pass.
        assert not readable_number([[0] * wide for _ in patch])
        assert not readable_number([[0] * (wide // 2) + row[wide // 2:] for row in patch])
        spans.append((text, wide, *ink_span(patch)))
        if patches is not None:
            patches.append(patch)
    print("Number ink", context, spans)

    def centre(mark):
        point = mark["centre"]
        return right + v * point["x"], plot_top + v * point["y"]

    def ink_fraction(x, y, radius):
        # Sample a one-pixel annulus on pixel centres, tolerating edge antialiasing.
        hits = samples = 0
        for py in range(int(y - radius - 1), int(y + radius + 2)):
            for px in range(int(x - radius - 1), int(x + radius + 2)):
                if abs(math.hypot(px + .5 - x, py + .5 - y) - radius) <= .5:
                    rgb = pixel(px, py)
                    samples += 1
                    hits += sum((c - a) / (b - a) for c, a, b in zip(rgb, paper, ink)) > 3 * .65
        return hits / samples

    dots = {m["row"]: m for m in plot["marks"] if m["row"]}
    expected = {row["key"] for row in report["table"]["rows"]}
    for notice in report["notices"]:
        if notice["code"] in {"outside_domain", "outside_frame"}:
            expected.difference_update(notice["keys"])
    assert dots.keys() == expected, (context, "dots", dots.keys(), expected)
    assert on_ink is None or on_ink in dots
    selected = centre(dots[key]) if key in dots else None
    for name, mark in dots.items():
        x, y = centre(mark)
        radius = v * mark["radius"]
        if radius >= 3:
            fill = {"ink": ink, "moss": moss}[mark["fill"]]
            assert matches(x, y, fill), (context, name, "fill", pixel(x, y))
        else:
            seam, outside = small_bands(pixel, x, y, radius, paper, ink)
            assert 1 - seam > .65, (context, name, "tiny outline", seam)
        if name == on_ink:
            assert name != key and matches(x + radius + 3, y, ink)
            if radius < 4:
                # Too few pixels lie inside of such a small edge for the larger measure.
                seam, outside = small_bands(pixel, x, y, radius, paper, ink)
                assert small_rim(seam, outside), (context, name, "small point lost on ink", seam, outside)
                for flat in (paper, ink):
                    assert not small_rim(*small_bands(lambda px, py: flat, x, y, radius, paper, ink))
                print("Small point over ink", context, round(seam, 3), round(outside, 3))
                continue
            bands = paper_bands(pixel, x, y, radius, paper, ink)
            assert visible_rim(bands), (context, name, "lost edge", bands)
            print("Native paper coverage", context, [round(value, 3) for value in bands])
            continue  # The artwork is already ink at the selection radius.
        ring = ink_fraction(x, y, radius + 5)
        # Coincident keys share a ring. An omitted key has no ring anywhere.
        if (x, y) == selected:
            assert ring > .70, (context, name, "missing ring", ring)
            assert ink_fraction(x, y, radius + 2.5) < .25, (context, name, "no ring gap")
        else:
            assert ring < .35, (context, name, "unexpected ring", ring)
    if vacant:
        x, y = centre(vacant)
        # The horizontal rule survives at y, so sample both sides of it.
        assert matches(x, y - 2.5, paper) and matches(x, y + 2.5, paper), (context, "stale dot")
        assert ink_fraction(x, y, v * vacant["radius"] + 5) < .20, (context, "stale ring")

    if "water" in marks:
        # Between datum and hull, then through the hull clear of its cabin.
        water, boat = marks["water"], marks["boat"]
        wx, bx = left + 240 * u, left + 290 * u
        wy, by = top + water["a"]["y"] * u, top + boat["a"]["y"] * u
        wet = [y for y in range(int(wy) - 4, int(wy) + 6) if matches(wx, y, teal)]
        assert wet and abs(wet[0] - wy) < 1.8 and matches(wx, wy - 3, paper), (context, wy, wet)
        hull = [y for y in range(int(by) - 5, int(by) + 6) if matches(bx, y, ink)]
        assert hull and abs(len(hull) - u * boat["width"]) < 1.8, (context, by, hull)
        mid = (hull[0] + hull[-1] + 1) / 2
        assert abs(mid - by) < 1.3, (context, by, mid)
        return wet[0] - top, mid - top, u


def check(viewer, cli, folder):
    lock = (EXAMPLES / "lock.glide").read_bytes()
    basil = (EXAMPLES / "basil.glide").read_bytes()
    path = folder / "Read only.glide"
    dst = folder / "New frame.png"
    calls = 0

    def invoke(data, *args):
        nonlocal calls
        calls += 1
        path.write_bytes(data)
        p = subprocess.run(args, cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, timeout=40)
        assert path.read_bytes() == data, (calls, "source changed")
        return p

    def inspect(data, *args):
        p = invoke(data, cli, "inspect", path, *args)
        assert p.returncode == 0 and not p.stderr, (calls, p.returncode, p.stderr[:300])
        assert set(folder.iterdir()) == {path}
        report = json.loads(p.stdout)
        assert report["schema"] == "glide-rows/1" and report["ok"] is True
        return report

    def capture(data, *args, width=960, theme="light", refused=()):
        height = 1600 if width == 320 else 720
        assert not dst.exists()
        p = invoke(data, viewer, path, *args, "--width", str(width), "--height", str(height),
                   "--theme", theme, "--headless-render", dst)
        if refused:
            assert p.returncode in refused and p.stderr, (calls, args, p.returncode, p.stderr[:300])
            assert set(folder.iterdir()) == {path}
            return
        assert p.returncode == 0, (calls, args, p.returncode, p.stderr[:300])
        assert set(folder.iterdir()) == {path, dst}
        raw = dst.read_bytes()
        dst.unlink()
        assert png_size(raw) == (width, height)
        return raw

    wait = ("--pick", "now", "wait")
    enter = ("--pick", "now", "enter")
    go = ("--pick", "now", "go")
    initial = inspect(lock)
    assert initial["pick"] == {"name": "now", "initial": "wait", "key": "wait"}
    assert initial["caption"] == "At 4 min the chamber reads 4 m. Gates — Both shut."
    low = inspect(lock, *enter)
    assert low["caption"] == "At 0 min the chamber reads 1 m. Gates — Lower open."
    for report, level in ((initial, 180), (low, 282)):
        marks = {m["name"]: m for m in report["frames"][0]["marks"]}
        assert marks["boat"]["a"]["y"] == marks["water"]["a"]["y"] == level
    reset = {}
    for width in (960, 320):
        reset[width] = capture(lock, width=width)
        assert reset[width] == capture(lock, *wait, width=width)
        water, boat, scale = check_pixels(reset[width], initial)
        water_low, boat_low, _ = check_pixels(capture(lock, *enter, width=width), low)
        for measured in (water_low - water, boat_low - boat):
            assert abs(measured - (282 - 180) * scale) < 2, (width, measured)
        check_pixels(capture(lock, width=width, theme="dark"), initial, dark=True)

    # A wider range changes its own number and no other.
    for width in (960, 320):
        views = []
        for data in (lock, lock.replace(b"0..5 min", b"0..6 min")):
            views.append([])
            check_pixels(capture(data, width=width), inspect(data), patches=views[-1])
        assert [a == b for a, b in zip(*views)] == [True, False, True, True], width

    each = b"  each row in lock {"
    bed = lock.replace(each, b"  bed = rect (260,20) (305,75) fill ink\n" + each)
    on_ink = inspect(bed, *wait)
    for theme in ("light", "dark"):
        check_pixels(capture(bed, *wait, theme=theme), on_ink, dark=theme == "dark", on_ink="go")
    # The plot is 173 wide here. Only a radius of 8 leaves enough pixels inside the edge to measure both sides.
    for radius in (1, 6, 8):
        variant = bed.replace(b"radius 6 fill ink select", f"radius {radius} fill moss select".encode())
        assert variant != bed
        report = inspect(variant, *wait)
        for theme in ("light", "dark"):
            check_pixels(capture(variant, *wait, width=320, theme=theme), report, dark=theme == "dark", on_ink="go")

    # Mutate just one typed cell by its original byte range, even on CRLF.
    row = next(r for r in initial["table"]["rows"] if r["key"] == "wait")

    def substitute(column, value):
        span = next(c["span"] for c in row["cells"] if c["column"] == column)
        return lock[:span["start"]] + value + lock[span["end"]:]

    old = next(m for m in initial["frames"][1]["marks"] if m["row"] == "wait")
    tie = substitute("time", b"5")
    tied = inspect(tie, *go)
    notice, = tied["notices"]
    assert notice["code"] == "coincident" and notice["keys"] == ["wait", "go"]
    tied_wait, tied_go = capture(tie, *wait), capture(tie, *go)
    assert tied_wait != tied_go
    check_pixels(tied_wait, inspect(tie), vacant=old)
    check_pixels(tied_go, tied, vacant=old)
    beyond = substitute("time", b"6")
    hidden = inspect(beyond)
    assert hidden["notices"][0]["code"] == "outside_domain" and hidden["pick"]["key"] == "wait"
    assert all(m["row"] != "wait" for m in hidden["frames"][1]["marks"])
    check_pixels(capture(beyond, *wait, width=320), hidden, vacant=old)
    # A valid measurement near the edge can have a radius that will not fit.
    edge = lock.replace(b"min to 20..290", b"min to 20..309")
    clipped = inspect(edge, *go)
    notice, = clipped["notices"]
    assert notice["code"] == "outside_frame" and notice["keys"] == ["go"]
    assert clipped["pick"]["key"] == "go" and clipped["caption"].endswith("Upper open.")
    check_pixels(capture(edge, *go, theme="dark"), clipped, dark=True,
                 vacant={"centre": {"x": 309, "y": 46}, "radius": 6})
    near = substitute("time", b"4.875")
    assert near.count(b"radius 6 fill ink select") == 1
    near = near.replace(b"radius 6 fill ink select", b"radius 1 fill ink select")
    check_pixels(capture(near, theme="dark"), inspect(near), dark=True, vacant=old)

    literal = "{now.time} · time = 99 # --scene base"
    quoted = substitute("gates", json.dumps(literal, ensure_ascii=False).encode())
    assert inspect(quoted)["caption"].endswith(f"Gates — {literal}.")
    assert capture(quoted, width=320) != reset[320]
    last = ("--pick", "visit", "last")
    plant = inspect(basil, *last)
    assert plant["caption"] == "Basil · day 14. Height 16 cm. Ready for a larger pot."
    check_pixels(capture(basil, theme="dark"), inspect(basil), dark=True)
    check_pixels(capture(basil, *last, theme="dark"), plant, dark=True)

    # A deliberately tiny scale range loses one coordinate distinction.
    # Two measurements agree exactly. A third has its own numeric reading.
    levels = b"""glide rows 1
rows levels(depth m) {
  exact -1000000
  close -999999.999
  same -1000000.000
}
pick here from levels at close
frame 1000000 1000000 {
  u = scale -1000000..1000000 m to 900000..900000.001
  each r in levels {
    dot = circle (u(r.depth),u(r.depth)) radius 20000 fill ink select here
  }
}
say "{here.depth}"
"""
    shots = []
    for key in ("exact", "close", "same"):
        args = ("--pick", "here", key)
        result = inspect(levels, *args)
        equal, rounded = result["notices"]
        assert equal["code"] == "coincident" and equal["keys"] == ["exact", "same"]
        assert rounded["code"] == "rounded_overlap" and rounded["keys"] == ["exact", "close", "same"]
        assert result["pick"]["key"] == key
        assert result["caption"] == ("-999999.999 m" if key == "close" else "-1000000 m")
        shots.append(capture(levels, *args, theme="dark"))
    assert len(set(shots)) == 3

    rows = lock.splitlines(keepends=True)
    gone, = [line for line in rows if line.lstrip().startswith(b"go ")]
    rows.remove(gone)
    capture(b"".join(rows), *go, refused=(1,))
    capture(lock, "--pick", "now", "missing", refused=(1,))
    capture(lock, "--pick", "wrong", "go", refused=(1,))
    for conflict in (("--scene", "base"), ("--compare",), ("--preview", "level", "3.5")):
        capture(lock, *conflict, refused=(1, 2))
    print(f"PASS  {calls} observation viewer and CLI invocations, source bytes preserved.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3 or not all(Path(a).is_absolute() for a in sys.argv[1:]):
        raise SystemExit("Run python tools/check_rows_view.py ABSOLUTE_GLIDEVIEW ABSOLUTE_GLIDE with assertions.")
    with tempfile.TemporaryDirectory(prefix="glide-view-rows-") as directory:
        check(Path(sys.argv[1]), Path(sys.argv[2]), Path(directory))
