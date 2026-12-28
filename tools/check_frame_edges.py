"""Compare the one-point print limit with exact fractions on both axes and across a strip."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
from check_art_svg import NS, frame_checks, near, page
from check_label_edges import must_fail
from check_print_view import Run
from check_rows_view import png_size, rgb_rows

WIDTH, HEIGHT = 320, 980
THEMES = ("light", "dark")
ORIGINAL = b"""glide trial 1
frame 13328 49 fill paper {
  band = line (0,24) (13328,24) stroke ink width 16
}
say "One narrow strip."
"""


def rule(short, vertical):
    frame = f"{short} 26460" if vertical else f"13328 {short}"
    ends = "(24.5,6615) (24.5,19845)" if vertical else "(3332,24.5) (9996,24.5)"
    # Three points of ink must be clipped to the short side.
    return (f"frame {frame} fill paper {{\n"
            f" band = line {ends} stroke teal width 147\n}}\n").encode()


def band(original, alternate, vertical, hairline=False):
    """Locate changed ink independently of the toolbar, theme and system font."""
    changed = []
    for y, (a, b) in enumerate(zip(rgb_rows(original), rgb_rows(alternate))):
        if a == b:
            continue
        for x in range(WIDTH):
            offset = 3 * x
            red = b[offset] - a[offset]
            green = b[offset + 1] - a[offset + 1]
            # Ink to paper changes both channels together. Teal to coral reverses green.
            if hairline:
                hit = abs(red) > 8 and abs(green) > 8 and red * green > 0
            else:
                hit = red > 8 and green < -8
            if hit:
                changed.append((x, y))
    assert changed, "identical or missing line"
    xs, ys = map(set, zip(*changed))
    if vertical:
        assert xs <= {159, 160} and 268 <= len(ys) <= 272 and max(ys) - min(ys) <= 271
    else:
        left, right = (24, 296) if hairline else (92, 228)
        assert set(range(left + 1, right - 1)) <= xs <= set(range(left - 1, right + 1))
        assert max(ys) - min(ys) <= 1


def origin(group):
    move = group.attrib["transform"]
    assert move.startswith("translate(") and move.endswith(")")
    return tuple(map(float, move[10:-1].split()))


def local_rects(group):
    rects = group[0][0][0], group[1]
    for rect in rects:
        assert rect.tag == NS + "rect"
        assert float(rect.get("x", 0)) == 0 and float(rect.get("y", 0)) == 0
    return rects


def placement(root, projected, vertical):
    group, = root.findall(NS + "g")
    assert root[-1] is group and root.get("viewBox") == f"0 0 {WIDTH} {root.attrib['height']}"
    scaled = group[2][0]
    mark, = scaled
    assert mark.tag == NS + "path" and mark.get("data-path") == "band"
    for node in root.iter():
        assert not set(node.attrib) & {"opacity", "stroke-opacity", "display", "visibility", "style", "mask", "filter"}
        if node is not group and node is not scaled:
            assert "transform" not in node.attrib
    assert float(scaled.attrib["transform"][6:-1]) == 1 / 49
    clip, ground = local_rects(group)
    for rect in (clip, ground):
        extent = float(rect.attrib["width" if vertical else "height"])
        if projected == 1:
            assert extent == 1
        else:
            assert extent > 1 and abs(extent - float(projected)) < 1e-12
        assert float(rect.attrib["height" if vertical else "width"]) == (540 if vertical else 272)
    dx, dy = origin(group)
    near([dx + float(ground.attrib["width"]) / 2, dy], [WIDTH / 2, 78])
    assert dy + float(ground.attrib["height"]) <= int(root.attrib["height"])


def draw(run, data, prior, vertical, short):
    trace = run.inspect(data)
    frame, = trace["frames"]
    expected = (float(short), 26460) if vertical else (13328, float(short))
    assert (frame["width"], frame["height"]) == expected
    projected = Fraction(short) / 49
    refuse = projected < 1 or prior and projected == 1
    for theme in THEMES:
        flags = ("--width", str(WIDTH), "--theme", theme)
        svg = run.invoke(data, run.cli, "render", run.path, *flags)
        native = run.invoke(data, run.viewer, run.path, *flags, "--height", str(HEIGHT),
                            "--headless-render", run.output, "--frames", "2")
        status = (svg.returncode, native.returncode)
        assert status == (int(refuse),) * 2, (short, vertical, theme, status, svg.stderr[:200], native.stderr[:200])
        if refuse:
            assert not svg.stdout and not native.stdout and not run.output.exists()
            error = json.loads(svg.stderr)
            assert error["schema"] == "glide-trial/1" and error["ok"] is False
            assert error["diagnostics"][0]["code"] == "render_limit" and b"Prints unavailable" in native.stderr
        else:
            assert not svg.stderr and not native.stderr
            page(svg.stdout, trace, WIDTH, theme)
            root = ET.fromstring(svg.stdout)
            placement(root, projected, vertical)
            raw = run.output.read_bytes()
            run.output.unlink()
            assert png_size(raw) == (WIDTH, HEIGHT)
            if projected == 1:
                hairline = data == ORIGINAL
                other = data.replace(b"stroke ink", b"stroke paper") if hairline else data.replace(b"teal", b"coral")
                alternate = run.capture(other, width=WIDTH, height=HEIGHT, theme=theme)
                band(raw, alternate, vertical, hairline)
                must_fail(band, raw, raw, vertical, hairline)
                clip = root.find(NS + "g")[0][0][0]
                axis = "x" if vertical else "y"
                clip.set(axis, "1")
                must_fail(placement, root, projected, vertical)
                del clip.attrib[axis]
                clip.set("width" if vertical else "height", "0.9999999999999999")
                must_fail(placement, root, projected, vertical)
        assert set(run.folder.iterdir()) == {run.path}
    axis = "width" if vertical else "height"
    print(f"  {axis} {short} in Light and Dark · " + ("render_limit, Prints unavailable" if refuse else "both accepted"))


def strip(run, frames, width, across):
    data = b"glide trial 1\n" + frames + b'say "A series."\n'
    trace = run.inspect(data)
    count = 5 if width == 1472 else 3
    assert trace["frame_count"] == count
    room = Fraction(width - 48 - 16 * (count - 1), count) if across else width - 48
    for theme in THEMES:
        result = run.invoke(data, run.cli, "render", run.path, "--width", str(width), "--theme", theme)
        assert result.returncode == 0 and not result.stderr
        groups = ET.fromstring(result.stdout).findall(NS + "g")
        assert len(groups) == count
        x, y = 24, 78
        for group, frame in zip(groups, trace["frames"]):
            frame_checks(group, frame, theme)
            near(origin(group), [float(x), float(y)])
            height = room * Fraction(str(frame["height"])) / Fraction(str(frame["width"]))
            for rect in local_rects(group):
                near([rect.get("width"), rect.get("height")], [float(room), float(height)])
                if height == 1:
                    assert float(rect.attrib["height"]) == 1
            if across:
                x += room + 16
            else:
                y += height + 16
    print(f"  {count} frames at width {width} · " + ("one row" if across else "one column"))


def check(run, prior):
    draw(run, ORIGINAL, prior, False, "49")
    others = b"".join(f"frame 272 100 fill paper {{\n b{i} = circle (50,50) radius 25 fill ink\n}}\n".encode()
                      for i in range(4))
    for short in ("48.999", "49", "49.001"):
        for vertical in (False, True):
            data = b"glide trial 1\n" + rule(short, vertical) + b'say "One rule."\n'
            draw(run, data, prior, vertical, short)
        strip(run, rule(short, False) + others, 1472, Fraction(short) > 49 or short == "49" and not prior)
    for w, h in (("881", 3), ("29366.666", 100), ("29366.667", 100)):
        frames = b"".join(f"frame {w} {h} fill paper {{\n edge{i} = line (1,1) (880,1) stroke ink width 1\n}}\n".encode()
                          for i in range(3))
        strip(run, frames, 961, Fraction(881 * h, 3) >= Fraction(w))
    verdict = "BEFORE  Reproduced both one-point refusals" if prior else "PASS  Printed both one-point frames"
    print(f"{verdict}, adjacent controls and strip placement. {run.calls} calls.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable Python assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("viewer", type=Path)
    parser.add_argument("glide", type=Path)
    parser.add_argument("--before", action="store_true", help="require the earlier refusals and extra rows")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="glide-short-side-") as folder:
        check(Run(args.viewer.resolve(), args.glide.resolve(), Path(folder)), args.before)
