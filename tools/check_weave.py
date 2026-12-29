"""Check actual composition traces and flat-ended SVG strokes against cut threads."""

import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

from static_svg import static_svg

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "composition" / "weave.glide"
KEYS = ("NW", "NE", "SW", "SE")
CENTRES = ((45, 45), (83, 45), (45, 83), (83, 83))
NS = "{http://www.w3.org/2000/svg}"
PAPER = {"light": "#FAF9F4", "dark": "#102630"}


def palette(mono=False, edited=False):
    if mono and edited:
        raise ValueError("The single-channel edit applies to the colour sample.")
    if mono:
        return dict(linen="#FFFFFF", straw="#AAAAAA", weft="#202020", warp="#202020")
    return dict(linen="#FFFCF3", straw="#D9C59C", weft="#1B5971" if edited else "#1A5971", warp="#E36C37")


def rgb(code):
    return "rgb(%d,%d,%d)" % tuple(bytes.fromhex(code[1:]))


def variant(mask=6, *, stripes=True, mono=False, edited=False):
    """Return source bytes for the CLI or native probes. A set bit puts weft on top."""
    if mask not in range(16):
        raise ValueError("Use a four-bit crossing pattern.")
    source = EXAMPLE.read_bytes()

    def replace(old, new):
        nonlocal source
        assert source.count(old.encode()) == 1, old
        source = source.replace(old.encode(), new.encode())

    for i, key in enumerate(KEYS):
        if (mask ^ 6) & (1 << i):
            horizontal = f"{key} = crossing(weft,warp) turn (0)"
            vertical = f"{key} = crossing(warp,weft) turn (90)"
            if mask & (1 << i):
                replace(vertical, horizontal)
                replace("warp at " + key, "weft at " + key)
            else:
                replace(horizontal, vertical)
                replace("weft at " + key, "warp at " + key)
    if not stripes:
        source = b"".join(line for line in source.splitlines(keepends=True) if b" = rules()" not in line)
    for name, code in palette(mono, edited).items():
        prefix = f"swatch {name} = "
        replace(prefix + rgb(palette()[name]), prefix + rgb(code))
    return source


def caption(mask):
    a, b, c, d = ["weft" if mask & bit else "warp" for bit in (1, 2, 4, 8)]
    return ("Weft runs across and warp runs down. The upper thread is "
            f"{a} at NW, {b} at NE, {c} at SW and {d} at SE.")


def point(p):
    return p["x"], p["y"]


def inspect_lines(report, source, inks, mask, stripes):
    assert report["schema"] == "glide-trial/1" and report["ok"] and report["command"] == "inspect"
    assert report["bytes"] == len(source) and report["caption"] == caption(mask)
    assert "".join(w["text"] for w in report["words"]) == caption(mask)
    assert [(s["name"], s["hex"]) for s in report["swatches"]] == list(inks.items())
    for swatch in report["swatches"]:
        s = swatch["value_span"]
        assert source[s["start"]:s["end"]] == rgb(swatch["hex"]).encode()
    frame, = report["frames"]
    assert (frame["number"], frame["width"], frame["height"]) == (1, 128, 148)
    assert frame["ground"]["name"] == "linen" and frame["ground"]["hex"] == inks["linen"]
    pairs = (["west", "east", "north", "south"] if stripes else []) + ["top", "bottom", "left", "right"]
    expected = [f"{key}.{part}" for key in pairs for part in ("first", "second")]
    expected += [f"{key}.{part}" for key in KEYS for part in ("before", "after", "through")]
    expected += ["across", "down", "key"]
    assert [m["path"] for m in frame["marks"]] == expected and frame["mark_count"] == len(expected)
    assert [i["path"] for i in frame["instances"]] == pairs + list(KEYS)
    for i, call in enumerate(frame["instances"][-4:]):
        assert call["part"] == "crossing" and point(call["origin"]) == CENTRES[i]
        assert call["turn"] == (0 if mask & (1 << i) else 90)
    *marks, label = frame["marks"]
    assert label["kind"] == "text" and label["text"] == "WEFT / WARP" and label["size"] == 8
    assert point(label["at"]) == (64, 134.5) and point(label["offset"]) == (0, 0)
    assert label["ink"]["hex"] == inks["weft"]
    lines = []
    for mark in marks:
        colour = mark["ink"]
        assert mark["kind"] == "line" and colour["hex"] == inks[colour["name"]]
        lines.append((mark["path"], point(mark["a"]), point(mark["b"]), mark["width"], colour["name"]))
    assert lines[-2:] == [("across", (13, 132), (64, 132), 14, "weft"),
                          ("down", (64, 132), (115, 132), 14, "warp")]
    return lines


# Partition at every intended edge, including the overlap of consecutive
# pieces. One interior sample covers a whole cell for opaque flat strokes.
EDGES = sorted({0, 13, 26, 102, 115, 128} |
               {c + sign * d for c in (45, 83) for sign in (-1, 1) for d in (6.5, 8, 10, 11.5, 20)})
CELLS = [((a + b) / 2, b - a) for a, b in zip(EDGES, EDGES[1:])]


def expected_ink(x, y, mask, stripes):
    """Start with four unbroken bands and subtract each underpass independently."""
    if not (13 <= x < 115 and 13 <= y < 115):
        return "linen"
    across = min(abs(y - 45), abs(y - 83)) < 6.5
    down = min(abs(x - 45), abs(x - 83)) < 6.5
    for i, (cx, cy) in enumerate(CENTRES):
        if abs(x - cx) < 11.5 and abs(y - cy) < 11.5:
            if mask & (1 << i):
                down = False
            else:
                across = False
    assert not (across and down)
    if across or down:
        return "weft" if across else "warp"
    if stripes and any(abs(z - centre) < 1 for z in (x, y) for centre in (36, 54, 74, 92)):
        return "straw"
    return "linen"


def sample(lines, inks, mask, stripes):
    boxes = []
    for path, (x, y), (u, v), width, name in lines[:-2]:
        assert (x == u) != (y == v) and width == (2 if name == "straw" else 13), path
        dx, dy = (width / 2, 0) if x == u else (0, width / 2)
        bounds = min(x, u) - dx, min(y, v) - dy, max(x, u) + dx, max(y, v) + dy
        assert all(edge in EDGES for edge in bounds), (path, bounds)
        assert name != "linen", path
        boxes.append((*bounds, name))

    def at(x, y):
        return next((ink for l, t, r, b, ink in reversed(boxes) if l <= x < r and t <= y < b), "linen")

    cells = {}
    for x, dx in CELLS:
        for y, dy in CELLS:
            ink = at(x, y)
            assert ink == expected_ink(x, y, mask, stripes), (mask, x, y, ink)
            threads = {n for l, t, r, b, n in boxes if n != "straw" and l < x < r and t < y < b}
            assert len(threads) <= 1, (mask, x, y, "uncut underpass")
            cells[x, y] = (inks[ink], dx * dy)
    assert all(at(x, y) == "weft" for x in (105, 106, 107) for y in (44, 45, 46))
    for i, (x, y) in enumerate(CENTRES):
        top = "weft" if mask & (1 << i) else "warp"
        assert at(x, y) == top
        for step in (-9, 9):
            along, down = inks[at(x + step, y)], inks[at(x, y + step)]
            gap = inks["straw" if stripes else "linen"]
            assert (along, down) == ((inks[top], gap) if top == "weft" else (gap, inks[top]))
    return cells


def luminance(code):
    def linear(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (linear(c / 255) for c in bytes.fromhex(code[1:]))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def check_label(back, label, inks, factor):
    assert back.tag == NS + "rect" and back.get("fill") == inks["linen"]
    assert label.tag == NS + "text" and label.get("data-path") == "key" and label.text == "WEFT / WARP"
    assert label.get("fill") == inks["weft"] and label.get("text-anchor") == "middle"
    assert (luminance(inks["linen"]) + 0.05) / (luminance(inks["weft"]) + 0.05) >= 4.5
    x, y, size = (float(label.get(k)) for k in ("x", "y", "font-size"))
    assert math.isclose(x, 64 * factor) and math.isclose(y, 134.5 * factor)
    assert 11 <= size <= 128 and math.isclose(size, 8 * factor)
    left, top, w, h = (float(back.get(k)) for k in ("x", "y", "width", "height"))
    assert math.isclose(left + w / 2, x) and 13 * factor < left < x - 3 * size
    assert 115 * factor < top < y - size and y + 0.3 * size < top + h < 148 * factor
    assert top < 132 * factor < top + h


def check_svg(data, width, theme, inks, mask, lines):
    root = static_svg(data)
    assert root.tag == NS + "svg" and int(root.get("width")) == width
    height = int(root.get("height"))
    assert root.get("viewBox") == f"0 0 {width} {height}"
    assert [r.get("fill") for r in root.findall(NS + "rect")] == [PAPER[theme], *inks.values()]
    desc = root.findtext(NS + "desc")
    text = [e.text for e in root.findall(NS + "text")]
    assert text[0] == f"Illustration · {theme.title()}"
    index = text.index("Fixed inks")
    assert "".join(text[1:index]) == caption(mask) and caption(mask) in desc
    legend = [word for pair in inks.items() for word in pair]
    assert text[index + 1:] == legend and "Fixed inks " + " ".join(legend) in desc

    frame, = root.findall(NS + "g")
    assert frame.get("id") == "frame-1"
    factor = min((width - 48) / 128, 540 / 148)
    left, top = map(float, re.fullmatch(r"translate\((\S+) (\S+)\)", frame.get("transform")).groups())
    assert math.isclose(left + 64 * factor, width / 2) and 0 < top < height - 148 * factor
    definitions, ground, clip = frame
    assert definitions[0].get("id") == "clip-1" and clip.get("clip-path") == "url(#clip-1)"
    assert ground.tag == NS + "rect" and ground.get("fill") == inks["linen"]
    for rect in (definitions[0][0], ground):
        assert math.isclose(float(rect.get("width")), 128 * factor)
        assert math.isclose(float(rect.get("height")), 148 * factor)
    strokes, back, label = clip
    assert all(not {"opacity", "stroke-opacity", "fill-opacity", "style", "mask"} & e.attrib.keys()
               for e in frame.iter())
    assert strokes.get("stroke-linecap") == "butt" and strokes.get("fill") == "none"
    scale = re.fullmatch(r"scale\((\S+)\)", strokes.get("transform"))
    assert math.isclose(float(scale[1]), factor) and len(strokes) == len(lines)
    for i, (element, (path, a, b, thickness, ink)) in enumerate(zip(strokes, lines)):
        assert element.tag == NS + "path" and element.get("id") == f"mark-1-{i}"
        assert element.get("data-path") == path and element.get("stroke") == inks[ink]
        assert float(element.get("stroke-width")) == thickness
        assert "transform" not in element.attrib and element.get("stroke-linecap", "butt") == "butt"
        d = re.fullmatch(r"M(\S+) (\S+) L(\S+) (\S+)", element.get("d"))
        assert d and tuple(map(float, d.groups())) == (*a, *b), path
    check_label(back, label, inks, factor)
    return ET.tostring(frame)


def check_flips(patterns):
    for mask, cells in enumerate(patterns):
        for i, (cx, cy) in enumerate(CENTRES):
            other = patterns[mask ^ (1 << i)]
            changed = 0
            for (x, y), (colour, area) in cells.items():
                if colour != other[x, y][0]:
                    assert abs(x - cx) < 11.5 and abs(y - cy) < 11.5
                    changed += area
            # One 13-by-13 centre and four 5-by-13 arms.
            assert changed == 429, (mask, KEYS[i], changed)


def rgb565(colour):
    """Simulate a 16-bit display with five red, six green and five blue bits."""
    red, green, blue = bytes.fromhex(colour[1:])
    return (red >> 3, green >> 2, blue >> 3)


def verify(program, folder):
    def run(source, *args):
        p = subprocess.run([program, args[0], "-", *args[1:]], cwd=folder, input=source,
                           capture_output=True, timeout=20)
        assert p.returncode == 0 and not p.stderr, (args, p.returncode, p.stderr[:300])
        return p.stdout

    def check(mask, *, stripes=True, mono=False, edited=False):
        source = variant(mask, stripes=stripes, mono=mono, edited=edited)
        inks = palette(mono, edited)
        report = run(source, "inspect")
        lines = inspect_lines(json.loads(report), source, inks, mask, stripes)
        cells = sample(lines, inks, mask, stripes)
        reading = run(source, "inspect", "--text")
        assert caption(mask).encode() in reading
        for name, code in inks.items():
            assert f"  {name}  {code}".encode() in reading
        outputs = [report, reading]
        for width in (320, 960):
            frames = []
            for theme in ("light", "dark"):
                svg = run(source, "render", "--width", str(width), "--theme", theme)
                frames.append(check_svg(svg, width, theme, inks, mask, lines))
                outputs.append(svg)
            assert frames[0] == frames[1], (mask, width)
            if mask == 6 and stripes and not mono:
                again = run(source, "render", "--width", str(width), "--theme", "light")
                assert again == outputs[-2], (width, "Light after Dark")
        return cells, lines, outputs

    original = EXAMPLE.read_bytes()
    assert original == variant()
    patterns = []
    for mask in range(16):
        cells, lines, outputs = check(mask)
        patterns.append(cells)
        if mask == 6:
            base_lines, base_outputs = lines, outputs
    check_flips(patterns)
    for stripes, mono in ((False, False), (True, True), (False, True)):
        _, lines, _ = check(6, stripes=stripes, mono=mono)
        assert lines == (base_lines if stripes else base_lines[8:])
    _, lines, changed = check(6, edited=True)
    assert lines == base_lines and [v.replace(b"#1A5971", b"#1B5971") for v in base_outputs] == changed
    # The source, text and exported colour differ even for a display
    # that cannot distinguish the two inks. Check the actual trace.
    a, b = (next(v for v in json.loads(packet[0])["swatches"] if v["name"] == "weft")
            for packet in (base_outputs, changed))
    assert a["value_span"] == b["value_span"] and a["hex"] != b["hex"]
    assert rgb565(a["hex"]) == rgb565(b["hex"]) == (3, 22, 14)
    assert EXAMPLE.read_bytes() == original and not list(folder.iterdir())
    print("PASS  16 weaves, 64 directed flips, striped and plain grounds, monochrome and one-channel edits.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_weave.py PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-weave-") as tmp:
        verify(Path(sys.argv[1]).resolve(), Path(tmp))
