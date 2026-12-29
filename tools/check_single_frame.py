"""Check direct frame placement and reading. Supply --before for a clean page comparison."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from xml.etree import ElementTree as ET

from static_svg import NS, check_mutations, static_svg


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
LESSON = ROOT / "tools/lesson_trace/stall.glide"
THEMES = {"light": "#FAF9F4", "dark": "#102630"}


def example(name):
    return (EXAMPLES / (name + ".glide")).read_bytes()


class Cli:
    def __init__(self, path, folder):
        self.path, self.folder, self.calls = path.resolve(strict=True), folder, 0

    def call(self, data, *args, verb="render", error=None):
        command = [self.path, verb] if data is None else [self.path, verb, "-", *args]
        p = subprocess.run(command, cwd=self.folder, input=data or b"", capture_output=True,
                           env=dict(os.environ, GLIDE_THEME="light"), timeout=20)
        self.calls += 1
        assert not any(self.folder.iterdir()), "unexpected output file"
        if error:
            assert not p.stdout and p.returncode == (2 if error == "usage" else 1), (args, p.stderr[:400])
            result = json.loads(p.stderr)
            schema = "glide/1"
            header = data.removeprefix(b"\xef\xbb\xbf")
            if error != "usage" and header.startswith(b"glide trial 1"):
                schema = "glide-trial/1"
            if error != "usage" and header.startswith(b"glide rows 1"):
                schema = "glide-rows/1"
            assert not result["ok"] and result["schema"] == schema
            problem, = result["diagnostics"]
            assert problem["code"] == error, problem
            return problem
        assert p.returncode == 0 and not p.stderr, (args, p.stderr[:400])
        if verb != "render":
            report = json.loads(p.stdout)
            assert report["ok"] is True
            return report
        static_svg(p.stdout)
        return p.stdout

    def drawing(self, data, number, theme, *flags, width=400, height=236, scale=(), numbers=()):
        svg = self.call(data, *flags, "--theme", theme, "--frame", str(number), str(width), str(height))
        root = ET.fromstring(svg)
        assert (root.get("width"), root.get("height")) == (str(width), str(height))
        assert root.get("viewBox") == f"0 0 {width} {height}"
        title, desc, ground, group, *legend = root
        assert (title.tag, desc.tag, ground.tag, group.tag) == tuple(NS + t for t in ("title", "desc", "rect", "g"))
        assert f"Frame {number}" in title.text and group.get("id") == f"frame-{number}"
        assert ground.get("fill") == THEMES[theme] and len(svg) <= 4 * 1024 * 1024
        # A plot has numbers at its ends. All other lettering belongs to the author.
        lettering = [t for t in group.iter(NS + "text") if not t.get("data-path")]
        found = [(t.text, float(t.get("x")), float(t.get("y"))) for t in lettering]
        assert [t[0] for t in found] == [t[0] for t in numbers], "visible page text"
        assert all(abs(a - b) < 1e-9 for f, n in zip(found, numbers) for a, b in zip(f[1:], n[1:])), found
        # Only a plot has words of its own beside the drawing. They name its scale at the size of a page.
        assert len(legend) == bool(scale)
        for part in legend:
            # Every line is 14 high with 8 below it.
            assert part.attrib == {"id": f"scale-{number}", "transform": f"translate(0 {height - 22 * len(scale)})"}
            assert [t.text for t in part] == list(scale) and all(line in desc.text for line in scale)
            lines = [("8", str(14 + 22 * i), "14") for i in range(len(scale))]
            assert [(t.get("x"), t.get("y"), t.get("font-size")) for t in part] == lines
        return title.text, desc.text, group


def discovery(cli):
    catalog = cli.call(None, verb="schema")
    for key, path, count in [("", "gauges", 1), ("rows", "observations/lock", 2), ("trial", "composition/garden", 3)]:
        data = example(path)
        reader = catalog[key] if key else catalog
        info = cli.call(data, verb="inspect")
        assert info["schema"] == reader["schema"]
        flags = reader["commands"]["render"]["flags"]
        spec = flags["--frame"]
        frames = info[spec["frames_from"].removeprefix("/")]
        if "kind_field" in spec:
            frames = [panel for panel in frames if panel[spec["kind_field"]] == spec["kind"]]
        n = len(frames)
        assert n == count
        given = {"NUMBER": str(n), "WIDTH": "400", "HEIGHT": "455"}
        opts = [given[name] for name in spec["args"]]
        root = static_svg(cli.call(data, "--frame", *opts))
        assert root[3].get("id") == f"frame-{n}"
        cli.call(data, "--frame", str(n + 1), "400", "236", error="unknown_frame")
    cli.call(example("loom"), "--frame", "1", "400", "236", error="unknown_frame")
    select = ("--frame", "1", "400", "236")
    for other in [("--width", "960"), ("--compare", "coverage", "change")]:
        for flags in (select + other, other + select):
            cli.call(b"invalid", *flags, error="usage")
    cli.call(example("gauges"), *select, "--scene", "absent", error="unknown_scene")
    cli.call(b"\xef\xbb\xbf" + example("observations/lock").removeprefix(b"\xef\xbb\xbf"),
             *select, "--pick", "now", "absent", error="unknown_row")
    cli.call(example("composition/kite"), *select, "--pick", "view", "absent", error="unknown_row")


def scenes(cli, theme):
    """The later scene has 5 m. A preview of 4 puts the grip at 112 - 4 * 20 in a drawing of 160 x 124."""
    title, desc, group = cli.drawing(example("gauges"), 1, theme, "--scene", "later", "--preview", "east", "4",
                                     width=180, height=144)
    assert "Scene later · Trial" in title and "East 4 m. West 1 m." in desc and "Trial · later.east = 4 m" in desc
    assert group.get("transform") == "translate(10 10)" and fitted(group, 160, 124, 1)
    assert group.find(".//*[@id='mark-0-pull']").get("transform") == "translate(64 32)"


def lesson(cli, theme):
    """The pipeline lesson from #112. A shorter reading moves a crop of the page and leaves the frame alone."""
    first = LESSON.read_bytes()
    reading = b"LOAD at byte 120 supplies ADD at byte 124. ADD holds in cycle 4 and executes in cycle 5."
    assert first.count(reading) == 1
    crops, frames = [], []
    for data, words in [(first, reading), (first.replace(reading, b"ADD waits."), b"ADD waits.")]:
        page = static_svg(cli.call(data, "--theme", theme, "--width", "448"))
        crops.append(page.find(NS + "g").get("transform"))
        title, desc, group = cli.drawing(data, 1, theme)
        assert "Illustration" not in title and words.decode() in title and words.decode() in desc
        assert group.get("transform") == "translate(0 0)" and fitted(group, 400, 236, 1)
        hold, = [t for t in group.iter(NS + "text") if t.get("data-path") == "addHold"]
        assert hold.text == "HOLD" and float(hold.get("font-size")) == 13
        frames.append(ET.tostring(group))
    assert crops[0] != crops[1], "the crop must move"
    assert frames[0] == frames[1]


def kites(cli, theme):
    """46 m qualifies in the yard and not in the park. The marker stands at the same place."""
    data, box = example("composition/kite"), dict(width=320, height=264)
    def marker(group):
        return [ET.tostring(m) for m in group.iter() if m.get("data-path", "").startswith("marker.")]
    seen = {}
    for place, answer in [("yard", "Some values qualify."), ("park", "No values qualify.")]:
        title, desc, group = cli.drawing(data, 1, theme, "--pick", "view", place, "--sample", "ribbon", "46", **box)
        assert f"view = {place}" in title and "ribbon = 46 m" in title and "ribbon = 46 m" in desc and answer in desc
        seen[place] = marker(group)
    assert seen["yard"] and seen["yard"] == seen["park"]
    title, _, group = cli.drawing(data, 1, theme, "--pick", "view", "yard", **box)
    assert "ribbon = 42 m" in title and marker(group) != seen["yard"]
    title, _, asked = cli.drawing(data, 1, theme, "--pick", "view", "yard", "--sample", "ribbon", "42", **box)
    assert "ribbon = 42 m" in title and ET.tostring(asked) == ET.tostring(group)


def fitted(group, width, height, factor):
    """The clip and background can agree while both are the wrong size."""
    for rect in (group[0][0][0], group[1]):
        if (float(rect.get("width")), float(rect.get("height"))) != (width, height):
            return False
    scales = [g[0].get("transform", "") for g in group if g.get("clip-path")]
    return bool(scales) and all(s.startswith("scale(") and s.endswith(")") and float(s[6:-1]) == factor
                                for s in scales)


SCALE = ("time  0 to 5 min  ·  left to right", "level  0 to 5 m  ·  bottom to top")
LONGER = (SCALE[0].replace("5", "6"), SCALE[1])
READINGS = {"enter": (0, 1), "shut": (1, 1), "wait": (4, 4), "go": (5, 4)}


def ends(factor, last=290):
    """Centres of the four numbers. The digits stand on a line four below the centre."""
    below = 220 * factor + 24
    return (("0 min", 20 * factor, below), ("5 min", last * factor, below),
            ("0 m", -26.5, 190 * factor + 4), ("5 m", -26.5, 10 * factor + 4))


def plots(cli, theme):
    """The words take 44 of the height and the numbers 28, with 41 and 22 beside the plot.
    A box of 389 by 308 keeps the plot at its own size."""
    data = example("observations/lock")
    for key, time, gates, x in [("wait", 4, "Both shut", 236), ("go", 5, "Upper open", 290)]:
        title, desc, group = cli.drawing(data, 2, theme, "--pick", "now", key, width=389, height=308,
                                         scale=SCALE, numbers=ends(1))
        assert f"now = {key}" in title and f"At {time} min the chamber reads 4 m. Gates — {gates}." in desc
        for row, (minute, level) in READINGS.items():
            assert f"{row} · time = {minute} min  ·  level = {level} m" in desc, row
        assert group.get("transform") == "translate(49 8)"
        fixed, ring, points = group.findall(NS + "g")
        assert fixed.get("clip-path") == points.get("clip-path") == "url(#clip-1)"
        assert fitted(group, 310, 220, 1)
        assert "clip-path" not in ring.attrib and ring.get("aria-hidden") == "true"
        assert ring.get("id") == f"selected-1-{key}" and ring.get("transform") == f"translate({x} 46)"
        assert len([e for e in points.iter() if e.get("id", "").startswith("mark-1-dot-")]) == 4
    pick = ("--pick", "now", "go")
    _, _, group = cli.drawing(data, 2, theme, *pick, height=264, scale=SCALE, numbers=ends(0.8))
    assert group.get("transform") == "translate(85.5 8)" and fitted(group, 248, 176, 0.8)
    # The box of the guide.
    _, _, group = cli.drawing(data, 2, theme, *pick, scale=SCALE, numbers=ends(148 / 220))
    assert fitted(group, 148 * 310 / 220, 148, 148 / 220)
    # The numbers would collide in 38 of height. The words stay and the plot takes 66.
    _, _, group = cli.drawing(data, 2, theme, *pick, height=126, scale=SCALE)
    assert group.get("transform") == "translate(153.5 8)" and fitted(group, 93, 66, 0.3)
    # Neither line fits in 218, so each breaks before its direction.
    broken = [half for line in SCALE for half in line.split("  ·  ")]
    _, _, group = cli.drawing(data, 2, theme, *pick, width=234, height=242, scale=broken, numbers=ends(0.5))
    assert group.get("transform") == "translate(49 8)" and fitted(group, 155, 110, 0.5)
    # Minute 5 is at 304 in both ranges. The second one ends outside of the frame and has only words.
    for scale, fits, left, box in [
        ("0..5 min to 20..304", True, 49, dict(width=389, height=308, scale=SCALE, numbers=ends(1, 304))),
        ("0..5 min to 20..304.001", False, 49, dict(width=389, height=308, scale=SCALE, numbers=ends(1, 304.001))),
        ("0..6 min to 20..360.8", True, 8, dict(width=326, height=280, scale=LONGER)),
        ("0..6 min to 20..360.802", False, 8, dict(width=326, height=280, scale=LONGER)),
    ]:
        trial = data.replace(b"0..5 min to 20..290", scale.encode())
        _, desc, group = cli.drawing(trial, 2, theme, *pick, **box)
        assert group.get("transform") == f"translate({left} 8)"
        point = group.find(".//*[@id='mark-1-dot-go']")
        ring = group.find(".//*[@id='selected-1-go']")
        notices = cli.call(trial, *pick, verb="inspect")["notices"]
        if fits:
            assert not notices and point.get("cx") == "304" and point.get("r") == "6"
            assert ring.get("transform") == "translate(304 46)"
            outer = ring[0]
            assert 304 + float(outer.get("r")) + float(outer.get("stroke-width")) / 2 == 317.5
            assert left + 317.5 < box["width"]
        else:
            notice, = notices
            assert notice["code"] == "outside_frame" and notice["message"] in desc
            assert point is None and ring is None


def labels(cli, theme):
    tall = (b'glide trial 1\nframe 400 472 fill paper {\n tag = text "I" at (200,236) size 22 fill ink\n}\n'
            b'say "See https://example.invalid/ and <animate> as text."')
    _, desc, group = cli.drawing(tall, 1, theme)
    assert "https://example.invalid/ and <animate>" in desc
    assert group.get("transform") == "translate(100 0)"
    label, = group.iter(NS + "text")
    assert label.get("font-size") == "11" and label.get("data-path") == "tag"
    wide = tall.replace(b"400 472", b"960 236").replace(b"200,236", b"480,118").replace(b"size 22", b"size 11")
    cli.drawing(wide, 1, theme, width=960)
    for data in (tall.replace(b"size 22", b"size 21.999"), wide):
        error = cli.call(data, "--frame", "1", "400", "236", "--theme", theme, error="label_limit")
        assert "'tag'" in error["message"] and "11" in error["message"]
        span = error["span"]
        assert data[span["start"]:span["end"]] == b"tag"
    # Centred and exactly at the minimum. One pixel less height is too small.
    even = tall.replace(b"400 472", b"400 236").replace(b"200,236", b"200,118").replace(b"size 22", b"size 11")
    cli.drawing(even, 1, theme)
    cli.call(even, "--frame", "1", "400", "235", "--theme", theme, error="label_limit")
    # The two commands of docs/single-frame.md.
    garden = example("composition/garden")
    _, _, group = cli.drawing(garden, 2, theme, height=455)
    word, = [t for t in group.iter(NS + "text") if t.get("data-path") == "studio"]
    assert float(word.get("font-size")) == 15
    error = cli.call(garden, "--frame", "2", "400", "236", "--theme", theme, error="label_limit")
    assert "'studio'" in error["message"]


def identity(cli):
    source = (b"glide trial 1\nframe 400 236 fill paper {\n amber = circle (20,20) radius 5 fill gold\n}\n"
              b"frame 400 236 fill paper {\n dawn = circle (20,20) radius 5 fill gold\n}\n"
              b'say "Two mornings."')
    groups = [cli.drawing(source, n, "dark")[2] for n in (1, 2)]
    def second(group):
        mark, = group.iter(NS + "circle")
        return group.get("id") == "frame-2" and mark.get("id") == "mark-2-0" and mark.get("data-path") == "dawn"
    assert second(groups[1]) and not second(groups[0])
    check_mutations(cli.call(source, "--frame", "2", "400", "236"))
    plot = cli.call(example("observations/lock"), "--frame", "2", "389", "308", "--pick", "now", "go")
    assert plot.count(b'clip-path="url(#clip-1)"') == 2
    check_mutations(plot)
    clipped = static_svg(plot)[3]
    assert fitted(clipped, 310, 220, 1)
    for rect in (clipped[0][0][0], clipped[1]):
        rect.set("width", "1")
        rect.set("height", "1")
    assert not fitted(clipped, 310, 220, 1)


def page_bytes(cli, before, changed):
    """Every page of a named example must differ from the base and say the same. All others keep each byte."""
    assert not cli.path.samefile(before.path)
    pages = [
        ("gauges", "--scene later --preview east 4"), ("loom", ""), ("observations/lock", "--pick now go"),
        ("composition/garden", ""), ("composition/wheels", "--pick exhibit dune"),
        ("composition/turntable", "--sample cue 60"), ("composition/quay", "--pick leg out --sample speaker 1"),
        ("composition/kite", "--sample ribbon 42"), ("composition/kite", "--sample ribbon 42 --compare coverage change"),
    ]
    assert changed <= {name for name, _ in pages}, "unknown example"
    same = other = 0
    for name in ("gauges", "observations/lock"):
        for theme in THEMES:
            args = ("--frame", "1", "400", "236", "--theme", theme)
            assert before.call(example(name), *args) == cli.call(example(name), *args), (name, args)
            same += 1
    for name, options in pages:
        data = example(name)
        for extra in [()] + [("--theme", t, "--width", w) for t in THEMES for w in ("320", "960")]:
            args = (*options.split(), *extra)
            old, new = before.call(data, *args), cli.call(data, *args)
            assert (old != new) == (name in changed), (name, args)
            # A new layout says the same.
            words = [[static_svg(page).findtext(NS + tag) for tag in ("title", "desc")] for page in (old, new)]
            assert words[0] == words[1], (name, args)
            other += name in changed
            same += name not in changed
    return same, other


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable Python assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glide", type=Path)
    parser.add_argument("--before", type=Path, help="CLI from the unmodified base")
    parser.add_argument("--changed", action="append", default=[], metavar="EXAMPLE",
                        help="example whose pages must differ from the base")
    args = parser.parse_args()
    if args.changed and not args.before:
        parser.error("--changed needs --before")
    with tempfile.TemporaryDirectory(prefix="glide-frames-") as tmp:
        tool = Cli(args.glide, Path(tmp))
        discovery(tool)
        identity(tool)
        for mode in THEMES:
            plots(tool, mode)
            labels(tool, mode)
            scenes(tool, mode)
            lesson(tool, mode)
            kites(tool, mode)
        parity = ""
        if args.before:
            same, other = page_bytes(tool, Cli(args.before, Path(tmp)), set(args.changed))
            parity = f", {same} unchanged and {other} changed exports"
        print(f"PASS  {tool.calls} candidate calls for frame identity, fitting, readings and refusals{parity}.")
