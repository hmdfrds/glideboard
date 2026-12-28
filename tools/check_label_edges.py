"""Check both compiled printers against exact decimal sizes. Use --before only with the original pair."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
from check_art_svg import NS, PALETTE, near, page
from check_print_view import Probe, Run, rgb
from check_rows_view import png_size, rgb_rows

# Page width, frame width and height, baseline, letter and adjacent source sizes.
CASES = (
    (488, "448", 100, 50, "H", ("11.199", "11.2", "11.201")),
    (448, "448", 240, 176, "H", ("143.359", "143.36", "143.361")),
    (432, "42.9", 50, 25, "I", ("14.299", "14.3", "14.301")),
    (320, "380", 1026, 513, "H", ("20.899", "20.9", "20.901")),
)
HEIGHT = 980


def glyph(dots, letter, px):
    """Require vertical ink and distinguish two H stems plus a crossbar from one I."""
    assert dots, "blank print"
    xs, ys = zip(*dots)
    left, right, top, bottom = min(xs), max(xs), min(ys), max(ys)
    w, h = right - left + 1, bottom - top + 1
    assert .45 * px <= h <= px + 2
    # Sparse pixels cannot establish a stem. I only has one narrow stroke.
    assert len(set(ys)) >= .90 * h
    if letter == "I":
        assert .035 * px <= w <= .22 * px and len(dots) >= .035 * px * h
    else:
        assert .38 * px <= w <= .90 * px and len(dots) >= .06 * px * px
        spans = [set() for _ in range(h)]
        for x, y in dots:
            spans[y - top].add(x - left)
        gap, bar = [], []
        for i, row in enumerate(spans):
            if row and min(row) < .3 * w and max(row) >= .7 * w:
                if len(row) >= .75 * w:
                    bar.append(i)
                if w // 2 not in row:
                    gap.append(i)
        assert any(.25 * h <= i <= .75 * h for i in bar), "missing crossbar"
        assert any(i < .35 * h for i in gap) and any(i > .65 * h for i in gap), "missing stems"
    return (left + right + 1) / 2, bottom + 1


def placement(root, width, scale, frame_width, height, baseline, px):
    group, = root.findall(NS + "g")
    # These single-letter pages have no swatch key or other painting after the frame.
    assert root[-1] is group and len(group) == 3, "later paint could cover the letter"
    label, = group.findall(f".//{NS}text[@data-path='letter']")
    assert root.get("viewBox") == f"0 0 {width} {root.attrib['height']}"
    defs, clip = group[0], group[2]
    path, = defs
    rect, = path
    assert defs.tag == NS + "defs" and path.tag == NS + "clipPath" and rect.tag == NS + "rect"
    assert set(path.attrib) == {"id"} and clip.get("clip-path") == f"url(#{path.attrib['id']})"
    assert set(rect.attrib) == {"width", "height"}
    near([rect.get("width"), rect.get("height")], [float(frame_width * scale), float(height * scale)])
    backing = clip[1]
    assert clip.tag == NS + "g" and set(clip.attrib) == {"clip-path"}
    assert len(clip) == 3 and clip[2] is label
    # A relative displacement can move the visible letter while x and y still match.
    assert set(label.attrib) == {"id", "data-path", "x", "y", "font-size", "text-anchor", "fill",
                                 "{http://www.w3.org/XML/1998/namespace}space"}
    for item in [root, group, defs, path, rect, clip, backing, label]:
        assert not set(item.attrib) & {"opacity", "fill-opacity", "display", "visibility", "style", "mask", "filter"}
        if item is not group:
            assert "transform" not in item.attrib
    shift = group.attrib["transform"]
    assert shift.startswith("translate(") and shift.endswith(")")
    dx, dy = map(float, shift[10:-1].split())
    near([label.get("x"), label.get("y")], [float(frame_width * scale / 2), float(baseline * scale)])
    near([dx + float(label.attrib["x"]), dy], [width / 2, 78])
    assert dy + height * scale <= int(root.attrib["height"])
    actual = float(label.attrib["font-size"])
    if px in (11, 128):
        assert actual == px
    else:
        assert 11 < actual < 128 and abs(actual - float(px)) < 1e-10
    # Independent advance and descent from the only glyph on this page.
    half = px * Fraction(46 if label.text == "I" else 88, 200) + 2
    near([backing.get(k) for k in ("x", "y", "width", "height")],
         [float(frame_width * scale / 2 - half), float(baseline * scale - px * Fraction(112, 100) - 1),
          float(2 * half), float(px * Fraction(143, 100) + 2)])


def must_fail(check, *args):
    try:
        check(*args)
    except AssertionError:
        return
    raise AssertionError("an altered control escaped detection")


def native_label(raw, width, frame, k, baseline, px, theme, letter):
    assert png_size(raw) == (width, HEIGHT)
    paper = rgb(PALETTE[theme]["paper"])
    left = (width - frame["width"] * k) / 2
    tile = Probe(list(rgb_rows(raw)), left, k, frame["width"], frame["height"], paper, inset=10)
    # One capital is the only mark. Include partial coverage at the smallest font size.
    dots = [(x, y) for y in range(round(tile.top) + 3, round(tile.top + tile.height) - 3)
            for x in range(round(left) + 3, round(left + tile.width) - 3)
            if abs(tile.pixel(x, y)[0] - paper[0]) > 65]
    centre, bottom = glyph(dots, letter, px)
    assert abs(centre - width / 2) <= 2 + .04 * px
    assert abs(bottom - (tile.top + baseline * k)) <= 2 + .04 * px


def check(run, before):
    must_fail(glyph, [(0, 0), (5, 0), (0, 7), (5, 7)], "H", 11)
    must_fail(glyph, [(2, y) for y in range(8)], "H", 11)
    must_fail(glyph, [(x, y) for x in [0, 5] for y in range(8)], "H", 11)
    must_fail(glyph, [(x, y) for x in range(6) for y in range(8)], "H", 11)
    must_fail(glyph, [(x, y) for x in range(70) for y in range(90)], "I", 128)
    failed = []
    for width, units, height, baseline, letter, sizes in CASES:
        frame_width = Fraction(units)
        centre = float(frame_width / 2)
        scale = min((width - 48) / frame_width, Fraction(540, height))
        for size in sizes:
            data = (f'glide trial 1\nframe {units} {height} fill paper {{\n'
                    f' letter = text "{letter}" at ({centre},{baseline}) size {size} fill ink\n'
                    f'}}\nsay "Letter {letter}."\n').encode()
            trace = run.inspect(data)
            frame, = trace["frames"]
            mark, = frame["marks"]
            assert (frame["width"], frame["height"]) == (float(frame_width), height)
            assert mark["text"] == letter and mark["path"] == "letter"
            assert mark["at"] == {"x": centre, "y": baseline} and mark["size"] == float(size)
            px = Fraction(size) * scale
            # All four exact endpoints go out of bounds in the original implementation.
            edge = px in (11, 128)
            expected = 0 if 11 < px < 128 or (edge and not before) else 1
            for theme in ("light", "dark"):
                flags = ("--width", str(width), "--theme", theme)
                svg = run.invoke(data, run.cli, "render", run.path, *flags)
                assert set(run.folder.iterdir()) == {run.path}
                view = run.invoke(data, run.viewer, run.path, *flags, "--height", str(HEIGHT),
                                  "--headless-render", run.output, "--frames", "2")
                status = svg.returncode, view.returncode
                print(f"{width} {theme} {size}  expected {expected}  SVG {status[0]}  native {status[1]}")
                if status != (expected, expected):
                    failed.append((width, theme, size, expected, status))
                if svg.returncode:
                    error = json.loads(svg.stderr)
                    assert not svg.stdout and error["schema"] == "glide-trial/1" and error["ok"] is False
                    assert error["diagnostics"][0]["code"] == "render_limit"
                else:
                    assert not svg.stderr
                    page(svg.stdout, trace, width, theme)
                    root = ET.fromstring(svg.stdout)
                    metrics = (width, scale, frame_width, height, baseline, px)
                    placement(root, *metrics)
                    group, = root.findall(NS + "g")
                    cover = ET.SubElement(root, NS + "rect", width="100%", height="100%", fill=root[2].attrib["fill"])
                    must_fail(placement, root, *metrics)
                    root.remove(cover)
                    root.insert(3, cover)  # Behind the caption and the frame.
                    placement(root, *metrics)
                    root.remove(cover)
                    rect = group[0][0][0]
                    rect.set("x", str(width))
                    must_fail(placement, root, *metrics)
                    del rect.attrib["x"]
                    clip = group[2]
                    clip.tag = NS + "defs"
                    must_fail(placement, root, *metrics)
                    clip.tag = NS + "g"
                    placement(root, *metrics)
                    label = clip[2]
                    for key, value in [("opacity", "0"), ("transform", "translate(0 24)"),
                                       ("dx", "24"), ("dy", "24")]:
                        label.set(key, value)
                        must_fail(placement, root, *metrics)
                        del label.attrib[key]
                    group.set("transform", "translate(99 78)")
                    must_fail(placement, root, *metrics)
                if view.returncode:
                    assert not view.stdout and b"Prints unavailable" in view.stderr and not run.output.exists()
                    if before and edge and svg.returncode:
                        print("  Original refusal confirmed: render_limit and Prints unavailable")
                else:
                    assert not view.stderr
                    native_label(run.output.read_bytes(), width, frame, float(scale), baseline, float(px), theme, letter)
                    run.output.unlink()
                assert set(run.folder.iterdir()) == {run.path}
    assert not failed, failed
    result = "BEFORE  Reproduced the four endpoint refusals" if before else "PASS  Accepted the four endpoints"
    print(f"{result} in both themes and both printers, including adjacent controls. {run.calls} calls.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable Python assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("viewer", type=Path)
    parser.add_argument("glide", type=Path)
    parser.add_argument("--before", action="store_true", help="require the original failure on each exact endpoint")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="glide-labels-") as folder:
        check(Run(args.viewer.resolve(), args.glide.resolve(), Path(folder)), args.before)
