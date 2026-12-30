"""Check real SVG bytes, structure, semantics, ink and geometry. Standard library only."""

import json
import math
import os
from pathlib import Path
import subprocess
import sys

from graph_lists import graph_lists
from static_svg import NS, check_mutations, static_svg

ROLES = {
    "light": ("#FAF9F4", "#152F38", "#006967", "#436A33", "#8C590A", "#A13F31"),
    "dark": ("#102630", "#F6F2E7", "#72DED3", "#AFD777", "#EFC668", "#FFAC91"),
}


def luminance(rgb):
    channels = [int(rgb[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return sum(v * w for v, w in zip(linear, (0.2126, 0.7152, 0.0722)))


def contrast(a, b):
    low, high = sorted([luminance(a), luminance(b)])
    return (high + 0.05) / (low + 0.05)


def page(data, width, theme):
    assert data.startswith(b"<svg ") and len(data) <= 4 * 1024 * 1024
    svg = static_svg(data)
    assert int(svg.get("width")) == width and 0 < int(svg.get("height")) <= 16384
    assert svg.get("viewBox") == f"0 0 {width} {svg.get('height')}"
    assert svg.find(NS + "rect").get("fill") == ROLES[theme][0]
    for item in svg.iter():
        for name, value in item.attrib.items():
            if name in ("stroke", "fill"):
                assert value == "none" or value in ROLES[theme]
            if name in ("x", "y", "width", "height", "cx", "cy", "r", "x1", "x2", "y1", "y2"):
                assert math.isfinite(float(value))
    return svg


def centred(svg, width, source):
    """A drawing stands in the middle of its page, whatever its proportions."""
    frames = [g for g in svg.findall(NS + "g") if len(g) and g[0].tag == NS + "defs"]
    assert len(frames) == sum(line.startswith(b"frame ") for line in source.splitlines())
    for group in frames:
        left = float(group.get("transform").removeprefix("translate(").split()[0])
        assert math.isclose(left + float(group[1].get("width")) / 2, width / 2, rel_tol=1e-12)


def verify(program, examples):
    calls = 0

    def invoke(source, *args, hint="light", status=0):
        nonlocal calls
        calls += 1
        stdin = source if isinstance(source, bytes) else b""
        name = "-" if isinstance(source, bytes) else source
        result = subprocess.run(
            [program, "render", name, *args],
            env=dict(os.environ, GLIDE_THEME=hint),
            capture_output=True,
            input=stdin,
            timeout=20,
        )
        assert result.returncode == status, (name, args, result.returncode, result.stderr[:300])
        if status:
            assert not result.stdout
            if "--text" in args:
                assert b"[usage]" in result.stderr
                return None
            problem = json.loads(result.stderr)
            assert not problem["ok"] and problem["schema"] == "glide/1"
            return problem["diagnostics"][0]
        assert not result.stderr, result.stderr[:300]
        return result.stdout

    originals = {p: p.read_bytes() for p in examples.glob("*.glide")}
    assert {"gauges", "shoot", "loom", "harbour", "twin-gauges"} <= {p.stem for p in originals}
    for theme, colours in ROLES.items():
        ratios = [contrast(colours[0], ink) for ink in colours[1:]]
        assert min(ratios) >= 4.5, (theme, ratios)
        print(f"{theme} on paper  " + "  ".join(f"{x:.2f}" for x in ratios))
        for width in (320, 960):
            for path, source in originals.items():
                flags = ["--width", str(width), "--theme", theme]
                raw = invoke(path, *flags)
                svg = page(raw, width, theme)
                centred(svg, width, source)
                assert raw == invoke(source, "--width", str(width), "--theme", "auto", hint=theme)
                desc = svg.findtext(NS + "desc")
                if path.stem == "loom":
                    assert "Graph · panel 1" in desc and "weft to loom." in desc
                    assert sum(e.text == "loom" for e in svg.iter(NS + "text")) == 1
                if path.stem == "harbour":
                    assert svg.find(".//*[@id='mark-0-sea']").get("y") == "108"
                    assert "The tide at Gull Point is 2 m." in desc
                if path.stem == "twin-gauges":
                    for mark in ("leftGrip", "rightGrip"):
                        assert svg.find(f".//*[@id='mark-0-{mark}']") is not None
                if path.stem == "shoot":
                    assert svg.find(".//*[@id='mark-0-stem']").get("y2") == "70"
                    assert svg.find(".//*[@id='mark-0-bud']").get("cy") == "70"

            trial = invoke(examples / "gauges.glide", *flags, "--scene", "later", "--preview", "east", "4")
            drawing = page(trial, width, theme)
            desc = drawing.findtext(NS + "desc")
            assert "East 4 m. West 1 m." in desc and "Trial · later.east = 4 m" in desc
            assert drawing.find(".//*[@id='mark-0-left']").get("y") == "32"
            assert drawing.find(".//*[@id='mark-0-right']").get("y") == "92"
            grip = drawing.find(".//*[@id='mark-0-pull']")
            assert grip.findtext(NS + "title") == "east · 4 m"
            assert "Trial" in drawing.findtext(NS + "title")
            assert b'<text ' in trial

    empty = invoke(
        examples / "twin-gauges.glide", "--width", "320", "--scene", "later", "--preview", "east", "0"
    )
    assert any("Trial · later.east = 0 m" in (row.text or "") for row in page(empty, 320, "light").iter(NS + "text"))
    unusual = 'glide 1\nsay "<script>& 水</script>"'.encode()
    escaped = invoke(unusual, "--width", "320", hint="invalid")
    assert "<script>& 水</script>" in page(escaped, 320, "light").findtext(NS + "desc")
    assert b"<script>" not in escaped
    invalid = invoke('glide 1\nsay "A\ufffe"'.encode(), status=1)
    assert invalid["code"] == "noncharacter" and invalid["span"]["column"] == 7
    for arg in (["--width", "319"], ["--width", "1601"], ["--theme", "blue"]):
        assert invoke(unusual, *arg, status=2)["code"] == "usage"
    invoke(unusual, "--text", status=2)
    joined = b"glide 1\na -> b\nb -> c"
    graph = invoke(joined)
    assert page(graph, 960, "light").findtext(NS + "desc").count("Graph · panel ") == 1
    assert invoke(joined.replace(b"\nb", b"\n\nb")) == graph, "a blank line changed the picture"
    # Groups, words and names of links are drawn as two lists (#182).
    long = b"Temperature sensor of the second cooling loop " * 6
    port = (
        b'glide 1\nrate = 2\ndock = "Dock" {\n a = "Red boat"\n b = "' + long + b'"\n one = a -> park.a "{rate} an hour"\n b -> a "' + long
        + b'"\n}\npark = "Park" {\n a = "Blue boat"\n}\nempty = "Shed" {\n}\npark.a -> park.a'
    )
    deep = b"glide 1\n" + b'g = "Group" {\n' * 12 + b'a = "A"\n' + b"}\n" * 12
    nest = [("g" + ".g" * 11 + ".a", "A", [])]
    for count in range(12, 0, -1):
        nest = [("g" + ".g" * (count - 1), "Group", nest)]
    red, sensor, blue = ("Red boat", "dock.a"), (long.decode(), "dock.b"), ("Blue boat", "park.a")
    things = [
        ("dock", "Dock", [("dock.a", "Red boat", []), ("dock.b", long.decode(), [])]),
        ("park", "Park", [("park.a", "Blue boat", [])]),
        ("empty", "Shed", []),
    ]
    links = [(red, ("2 an hour", "dock.one"), blue), (sensor, (long.decode(), "in dock"), red), (blue, ("", ""), blue)]
    for width in (320, 719, 720, 1600):
        for theme in ("light", "dark"):
            size = ("--width", str(width), "--theme", theme)
            graph_lists(page(invoke(port, *size), width, theme), things, links)
            graph_lists(page(invoke(deep, *size), width, theme), nest, [])
    check_mutations(invoke(port))
    # The guide shows its own example.
    docs = examples.parent / "docs"
    shown = (docs / "graph-groups.md").read_text("utf-8").split("```text\n")[1].split("```")[0].encode()
    assert invoke(shown, "--width", "720") == (docs / "design/pictures/graph-lists.svg").read_bytes(), "the picture of the guide"
    many = b'glide 1\na = "A"\n' + b"a -> a\n" * 600
    assert invoke(many, status=1)["code"] == "render_limit"
    # One drawing by its number leaves out captions and graphs, whatever they say.
    drawing = b"glide 1\nframe 100 100 {\na = circle (50,50) radius 20 fill coral\n}\n"
    alone = invoke(drawing, "--frame", "1", "100", "100")
    assert invoke(drawing + b"b = \"B\"\n", "--frame", "1", "100", "100") == alone
    tall = b"glide 1\n" + 31 * b"frame 100 100 {\na = circle (5,5) radius 2 fill coral\n}\n"
    assert invoke(tall, status=1)["code"] == "render_limit"
    for path, original in originals.items():
        assert path.read_bytes() == original
    print(f"PASS  {calls} SVG invocations, {len(originals)} examples, source bytes unchanged")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run these checks without -O.")
    verify(Path(sys.argv[1]).resolve(), Path(__file__).resolve().parents[1] / "examples")
