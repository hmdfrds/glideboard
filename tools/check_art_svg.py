"""Compare real, ordered SVG marks with the CLI trace and independent colour calculations."""

from copy import deepcopy
import json
from math import isclose
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

from static_svg import NS, NUMBER, static_svg

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples/composition"
PICTURES = ROOT / "docs/design/pictures"
PALETTE = {
    "light": dict(paper="#FAF9F4", ink="#152F38", teal="#006967", gold="#8C590A", moss="#436A33", coral="#A13F31"),
    "dark": dict(paper="#102630", ink="#F6F2E7", teal="#72DED3", gold="#EFC668", moss="#AFD777", coral="#FFAC91"),
}


def text_advance(c):
    """Hundredths of an em per character for the ASCII examples and middle dot."""
    if c in " ·.,ilrtf=":
        return {" ": 38, "·": 55, "=": 90}.get(c, 42 if c in ".,il" else 55)
    if not c.isascii():
        return 125
    if c.isdigit():
        return 68
    if c.isalpha() and c not in "mwMW":
        return 72 if c.islower() else 88
    return 115


def colour(data, theme):
    return data["hex"] if "hex" in data else PALETTE[theme][data["name"]]


def luminance(ink):
    def linear(n):
        x = n / 255
        return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
    assert re.fullmatch("#[0-9A-F]{6}", ink)
    r, g, b = map(linear, bytes.fromhex(ink[1:]))
    return .2126 * r + .7152 * g + .0722 * b


def near(actual, expected):
    assert len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert isclose(float(got), want, rel_tol=1e-12, abs_tol=1e-8), (got, want)


def coords(node, *keys):
    return [float(node.attrib[k]) for k in keys]


def frame_origin(group):
    match = re.fullmatch(rf"translate\(({NUMBER}) ({NUMBER})\)", group.get("transform", ""))
    assert match, "arrow placement"
    return tuple(map(float, match.groups()))


def arrow_strokes(node, mark, paper, ink, scale, backings):
    """Check the three open segments on each of the two opaque layers."""
    assert node.tag == NS + "g" and len(node) == 2
    assert set(node.attrib) == {"id", "data-path", "stroke-linecap"}, "arrow transform"
    assert node.get("stroke-linecap") == "round"
    width = mark["width"]
    for path, paint, weight in zip(node, (paper, ink), (3 * width, width)):
        assert path.tag == NS + "path" and len(path) == 0
        assert set(path.attrib) == {"d", "stroke", "stroke-width"}, "arrow opacity"
        assert path.get("stroke") == paint
        near(coords(path, "stroke-width"), [weight])
    d = node[1].get("d")
    assert d == node[0].get("d")
    segments = d.split(" M")
    assert len(segments) == 3, "missing arrow stroke"
    for start, segment in zip(("a", "left", "right"), segments):
        prefix = "M" if start == "a" else ""
        match = re.fullmatch(prefix + rf"({NUMBER}) ({NUMBER}) L({NUMBER}) ({NUMBER})", segment)
        assert match, segment
        expected = [mark[p][k] for p in (start, "b") for k in "xy"]
        assert all(isclose(float(got), want, rel_tol=1e-12, abs_tol=1e-8)
                   for got, want in zip(match.groups(), expected)), "arrow " + start
        # Separate the segment from each expanded label rectangle by x, y
        # or the segment normal. An overlapping bounding box alone is fine.
        x, y, u, v = (p * scale for p in expected)
        radius = width * scale / 2
        for rect in backings:
            left, top, w, h = coords(rect, "x", "y", "width", "height")
            xs = left - radius, left + w + radius
            ys = top - radius, top + h + radius
            if max(x, u) < xs[0] or min(x, u) > xs[1] or max(y, v) < ys[0] or min(y, v) > ys[1]:
                continue
            sides = [(a - x) * (v - y) - (b - y) * (u - x) for a in xs for b in ys]
            assert min(sides) > 0 or max(sides) < 0, "covered by label"


def frame_checks(group, f, theme):
    """The clip applies before the scale. Labels sit outside the scale and inside the clip."""
    n = f["number"]
    assert group.get("id") == f"frame-{n}"
    assert len(group) == 3
    definitions, ground, clip = group
    assert definitions[0].get("id") == f"clip-{n}" and clip.get("clip-path") == f"url(#clip-{n})"
    if any(m["kind"] == "arrow" for m in f["marks"]):
        assert group.tag == NS + "g" and set(group.attrib) == {"id", "transform"}
        frame_origin(group)
        assert definitions.tag == NS + "defs" and not definitions.attrib
        assert len(definitions) == len(definitions[0]) == 1 and set(definitions[0].attrib) == {"id"}
        assert definitions[0].tag == NS + "clipPath" and definitions[0][0].tag == NS + "rect"
        assert ground.tag == NS + "rect" and set(ground.attrib) == {"width", "height", "fill"}
        assert definitions[0][0].attrib == {k: ground.get(k) for k in ("width", "height")}, "arrow clip"
        assert clip.tag == NS + "g" and set(clip.attrib) == {"clip-path"}
        assert clip[0].tag == NS + "g" and set(clip[0].attrib) == {"transform", "fill", "stroke-linecap"}
        for box in list(clip)[1::2]:
            assert set(box.attrib) == {"x", "y", "width", "height", "fill"}
    w, h = coords(ground, "width", "height")
    near(coords(definitions[0][0], "width", "height"), [w, h])
    transform = re.fullmatch(rf"scale\(({NUMBER})\)", clip[0].get("transform", ""))
    assert transform
    scale = float(transform[1])
    near([w, h], [f["width"] * scale, f["height"] * scale])
    paper = colour(f["ground"], theme)
    assert ground.get("fill") == paper
    assert clip[0].get("fill") == "none" and clip[0].get("stroke-linecap") == "butt"
    shapes = list(clip[0])
    labels = list(clip)[1:]
    assert len(labels) % 2 == 0
    printed = shapes + labels[1::2]
    assert [m.get("data-path") for m in printed] == [m["path"] for m in f["marks"]], "mark order"
    for i, (mark, node) in enumerate(zip(f["marks"], printed)):
        assert node.get("id") == f"mark-{n}-{i}"
        ink = colour(mark["ink"], theme)
        kind = mark["kind"]
        if kind == "text":
            base = labels[2 * (i - len(shapes))]
            assert base.tag == NS + "rect" and base.get("fill") == paper
            assert node.tag == NS + "text" and node.text == mark["text"] and node.get("fill") == ink
            assert node.get("text-anchor") == "middle"
            x, y, size = coords(node, "x", "y", "font-size")
            near([x, y], [scale * (mark["at"][k] + mark["offset"][k]) for k in "xy"])
            near([size], [scale * mark["size"]])
            assert 11 <= size <= 128
            left, top, bw, bh = coords(base, "x", "y", "width", "height")
            assert 0 <= left < x < left + bw <= w and 0 <= top < y < top + bh <= h
            # Cover the first line's ascent through its descenders.
            assert y - top >= size * 1.1 and top + bh - y >= size * .30
            if mark["path"] in ("edition", "event", "studio", "title") and f["width"] == 354:
                # Opaque text panels must leave both vertical rules unbroken.
                assert (19 + .7) * scale + 1 <= left
                assert left + bw <= (335 - .7) * scale - 1
            a, b = sorted(map(luminance, (paper, ink)))
            assert (b + .05) / (a + .05) >= 4.5
        elif kind == "circle":
            assert node.tag == NS + "circle" and node.get("fill") == ink
            near(coords(node, "cx", "cy", "r"), [mark["centre"]["x"], mark["centre"]["y"], mark["radius"]])
        elif kind == "arrow":
            arrow_strokes(node, mark, paper, ink, scale, labels[::2])
        else:
            assert node.tag == NS + "path" and node.get("stroke") == ink
            near(coords(node, "stroke-width"), [mark["width"]])
            keys = ["a", "control", "b"] if kind == "quad" else ["a", "b"]
            d = node.attrib["d"]
            assert d.startswith("M") and (" Q" if kind == "quad" else " L") in d
            near(d[1:].replace("Q", "").replace("L", "").split(), [mark[p][k] for p in keys for k in "xy"])
    return ET.tostring(group)


def page(svg, report, width, theme):
    root = static_svg(svg)
    assert len(svg) <= 4 * 1024 * 1024 and root.find(".//" + NS + "line") is None
    return checked_page(root, report, width, theme)


def checked_page(root, report, width, theme):
    assert int(root.get("width")) == width and 0 < int(root.get("height")) <= 16384
    height = int(root.get("height"))
    near(root.attrib["viewBox"].split(), [0, 0, width, height])
    assert root[2].get("fill") == PALETTE[theme]["paper"]
    description = root[1].text
    assert report["caption"] in description
    for swatch in report["swatches"]:
        assert swatch["name"] in description and swatch["hex"] in description
    groups = root.findall(NS + "g")
    assert len(groups) == report["frame_count"] == len(report["frames"])
    if any(m["kind"] == "arrow" for f in report["frames"] for m in f["marks"]):
        # Full pages end with the frames, then optional Fixed inks. The
        # single-frame client supplies its own box and calls frame_checks.
        first = list(root).index(groups[0])
        assert list(root)[first:first + len(groups)] == groups
        top = float(root[first - 1].get("y")) + 22  # 8 after the last line, 14 before the frames
        origins = [frame_origin(g) for g in groups]
        columns = len(groups) if origins[-1][1] == origins[0][1] else 1
        room = (width - 48 - 16 * (columns - 1)) / columns
        bottom = top
        for i, ((x, y), group, frame) in enumerate(zip(origins, groups, report["frames"])):
            k = min(room / frame["width"], 540 / frame["height"])
            w, h = coords(group[1], "width", "height")
            near([w, h], [k * frame["width"], k * frame["height"]])
            left = 24 + i % columns * (room + 16) + (room - w) / 2
            assert isclose(x, left, abs_tol=1e-8) and isclose(y, top, abs_tol=1e-8), "arrow placement"
            bottom = max(bottom, y + h)
            if columns == 1:
                top = bottom + 16
        assert bottom <= height - 24 + 1e-8
        after = list(root)[first + len(groups):]
        assert sum(item.tag == NS + "rect" for item in after) == len(report["swatches"]), "overprint"
        for item in after:
            assert item.tag in (NS + "text", NS + "rect") and float(item.get("y", 0)) >= bottom, "overprint"
    elif len(groups) == 3:
        origins = [tuple(map(float, e.get("transform")[10:-1].split())) for e in groups]
        xy = [coords(g[1], "width", "height") for g in groups]
        dim = 1 if width == 320 else 0
        for i in [1, 2]:
            assert origins[i][dim] >= origins[i-1][dim] + xy[i-1][dim] + 15.99
        assert all(0 <= x and x + w <= width + 1e-6 for (x, _), (w, _) in zip(origins, xy))
    return [frame_checks(group, frame, theme) for group, frame in zip(groups, report["frames"])]


def check_arrow_mutations(svg, report, width, theme):
    """Change one thing at a time on a real labelled print, keeping the trace."""
    root = static_svg(svg)
    checked_page(root, report, width, theme)
    faults = ("ink opacity", "paper opacity", "arrow transform", "arrow placement", "arrow clip",
              "overprint", "mark order", "missing arrow stroke", "arrow a", "arrow left",
              "arrow right", "covered by label")
    for fault in faults:
        changed = deepcopy(root)
        frame = changed.find(NS + "g")
        layer = frame[2][0]
        arrow = layer.find(NS + "g")
        reason = fault
        if fault.endswith("opacity"):
            arrow[0 if fault == "paper opacity" else 1].set("stroke-opacity", "0")
            reason = "arrow opacity"
        elif fault == "arrow transform":
            arrow.set("transform", "translate(0 10)")
        elif fault == "arrow placement":
            frame.set("transform", "translate(24 0)")
        elif fault == "arrow clip":
            frame[0][0][0].set("x", "1600")
        elif fault in ("overprint", "mark order"):
            parent = changed if fault == "overprint" else layer
            ET.SubElement(parent, NS + "rect", width="1600", height="1600", fill=arrow[0].get("stroke"))
        elif fault == "covered by label":
            frame[2][1].attrib.update(frame[1].attrib, x="0", y="0")
        else:
            # Keep the tip intact and the two layers identical.
            segments = arrow[1].get("d")[1:].split(" M")
            if fault == "missing arrow stroke":
                del segments[0]
            else:
                i = ("arrow a", "arrow left", "arrow right").index(fault)
                x, rest = segments[i].split(" ", 1)
                segments[i] = f"{float(x) + 4} {rest}"
            for path in arrow:
                path.set("d", "M" + " M".join(segments))
        try:
            checked_page(changed, report, width, theme)
        except AssertionError as error:
            assert str(error) == reason, (fault, error)
        else:
            raise AssertionError(("accepted altered arrow", fault))
    return len(faults)


def check(program, folder):
    count = 0

    def call(verb, data, *args, error=None, hint=""):
        nonlocal count
        count += 1
        p = subprocess.run([program, verb, "-", *args], cwd=folder, input=data, capture_output=True,
                           env=dict(os.environ, GLIDE_THEME=hint), timeout=15)
        assert not list(folder.iterdir()), args
        assert p.returncode == int(bool(error)), (args, p.stderr[:320], error)
        if error:
            report = json.loads(p.stderr)
            assert not p.stdout and not report["ok"] and report["schema"] == "glide-trial/1"
            assert report["diagnostics"][0]["code"] == error
            return
        assert not p.stderr
        return p.stdout if verb == "render" else json.loads(p.stdout)

    garden = (EXAMPLES / "garden.glide").read_bytes()
    wheels = (EXAMPLES / "wheels.glide").read_bytes()
    for name, source, pick in [("garden", garden, ()), ("wheels", wheels, ("--pick", "exhibit", "dune"))]:
        report = call("inspect", source, *pick)
        for width in [320, 960]:
            frames = {}
            for theme in ["light", "dark"]:
                opposite = "light" if theme == "dark" else "dark"
                svg = call("render", source, "--theme", theme, "--width", str(width), *pick, hint=opposite)
                assert call("render", source, "--theme", "auto", "--width", str(width), *pick, hint=theme) == svg
                frames[theme] = page(svg, report, width, theme)
                if name == "garden" or (theme == "dark" and width == 960):
                    fixture = PICTURES / f"{name}-{theme}-{width}.svg"
                    assert fixture.read_bytes() == svg, fixture
                if theme == "light":
                    assert call("render", source, "--width", str(width), *pick) == svg
            assert (frames["light"] == frames["dark"]) is (name == "garden")

    changed = garden.replace(b"bloom(10,rose", b"bloom(10,plum")
    original = page(call("render", garden, "--width", "960"), call("inspect", garden), 960, "light")
    edited = page(call("render", changed, "--width", "960"), call("inspect", changed), 960, "light")
    assert [i + 1 for i, pair in enumerate(zip(original, edited)) if pair[0] != pair[1]] == [2]
    text = b"<g> & '"
    quoted = wheels.replace(b'"Hub"', b'"' + text + b'"').replace(b"Old kiln", b"<script> & water")
    svg = call("render", quoted, "--width", "960")
    page(svg, call("inspect", quoted), 960, "light")
    assert b"<script>" not in svg and b"&lt;script&gt;" in svg
    assert any(e.text == text.decode() for e in ET.fromstring(svg).iter(NS + "text"))
    for draft in [wheels.replace(b"size 26 fill ink", b"size 1 fill ink"),
                  wheels.replace(b"size 26 fill ink", b"size 26 fill paper"),
                  wheels.replace(b"(466,294)", b"(466,249)"),
                  wheels.replace(b"(466,294)", b"(0,294)")]:
        assert draft != wheels and call("check", draft)["ok"]
        call("render", draft, "--width", "320", error="render_limit")
    call("render", garden, "--pick", "exhibit", "dune", error="unknown_pick")
    call("render", garden.replace(b"bloom(16,", b"bloom(65,"), error="count_range")
    print(f"PASS  {count} composition checks and exports, geometry, label backing, colours and gallery bytes.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_art_svg.py PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-print-") as folder:
        check(Path(sys.argv[1]).resolve(), Path(folder))
