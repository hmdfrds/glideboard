"""Compare real, ordered SVG marks with the CLI trace and independent colour calculations."""

import json
from math import isclose
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples/composition"
PICTURES = ROOT / "docs/design/pictures"
PALETTE = {
    "light": dict(paper="#FAF9F4", ink="#152F38", teal="#006967", gold="#8C590A", moss="#436A33", coral="#A13F31"),
    "dark": dict(paper="#102630", ink="#F6F2E7", teal="#72DED3", gold="#EFC668", moss="#AFD777", coral="#FFAC91"),
}
NS = "{http://www.w3.org/2000/svg}"
ELEMENTS = {"svg", "title", "desc", "rect", "text", "g", "defs", "clipPath", "path", "circle"}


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


def frame_checks(group, f, theme):
    """The clip applies before the scale. Labels sit outside the scale and inside the clip."""
    n = f["number"]
    assert group.get("id") == f"frame-{n}"
    definitions, ground, clip = group
    assert definitions[0].get("id") == f"clip-{n}" and clip.get("clip-path") == f"url(#clip-{n})"
    w, h = coords(ground, "width", "height")
    near(coords(definitions[0][0], "width", "height"), [w, h])
    scale = float(re.fullmatch(r"scale\(([^)]+)\)", clip[0].get("transform"))[1])
    near([w, h], [f["width"] * scale, f["height"] * scale])
    paper = colour(f["ground"], theme)
    assert ground.get("fill") == paper
    assert clip[0].get("fill") == "none" and clip[0].get("stroke-linecap") == "butt"
    shapes = list(clip[0])
    labels = list(clip)[1:]
    assert len(labels) % 2 == 0
    printed = shapes + labels[1::2]
    assert [m.get("data-path") for m in printed] == [m["path"] for m in f["marks"]]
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
        else:
            assert node.tag == NS + "path" and node.get("stroke") == ink
            near(coords(node, "stroke-width"), [mark["width"]])
            keys = ["a", "control", "b"] if kind == "quad" else ["a", "b"]
            d = node.attrib["d"]
            assert d.startswith("M") and (" Q" if kind == "quad" else " L") in d
            near(d[1:].replace("Q", "").replace("L", "").split(), [mark[p][k] for p in keys for k in "xy"])
    return ET.tostring(group)


def page(svg, report, width, theme):
    root = ET.fromstring(svg)
    assert root.tag == NS + "svg" and len(svg) <= 4 * 1024 * 1024
    assert int(root.get("width")) == width and 0 < int(root.get("height")) <= 16384
    assert root.get("role") == "img" and root.get("aria-describedby") == "desc"
    assert root[2].get("fill") == PALETTE[theme]["paper"]
    description = root[1].text
    assert report["caption"] in description
    ids = set()
    for item in root.iter():
        assert item.tag in {NS + name for name in ELEMENTS}
        assert all(not k.startswith("on") and not k.endswith("href") for k in item.attrib)
        if item.get("id"):
            assert item.attrib["id"] not in ids
            ids.add(item.attrib["id"])
    for swatch in report["swatches"]:
        assert swatch["name"] in description and swatch["hex"] in description
    groups = root.findall(NS + "g")
    assert len(groups) == report["frame_count"]
    if len(groups) == 3:
        origins = [tuple(map(float, e.get("transform")[10:-1].split())) for e in groups]
        xy = [coords(g[1], "width", "height") for g in groups]
        dim = 1 if width == 320 else 0
        for i in [1, 2]:
            assert origins[i][dim] >= origins[i-1][dim] + xy[i-1][dim] + 15.99
        assert all(0 <= x and x + w <= width + 1e-6 for (x, _), (w, _) in zip(origins, xy))
    return [frame_checks(group, frame, theme) for group, frame in zip(groups, report["frames"])]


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
