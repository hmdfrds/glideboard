"""Follow each pictured link from a source reference to the printed and native arrowhead."""
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from arrow_probes import cloth_controls, moved_head, native, wings
from check_art_svg import PALETTE, check_arrow_mutations, colour, frame_checks, near, page
from check_composition import paint_fields, spelling
from check_print_view import EXAMPLES, Probe, Run, close, rgb
from check_rows_view import rgb_rows
from check_sampling import trace as model_trace
from check_single_frame import fitted
from static_svg import static_svg


def weaving(station):
    y = {1: 94, 2: 118}[station]
    return {
        "feed": (("warp.end", (84, 46)), ("loom.top", (128, y - 22))),
        "pass": (("shuttle.nose", (92, 154)), ("loom.side", (128, y + 22))),
        "draw": (("loom.exit", (208, y)), ("cloth.edge", (254, 106))),
    }


RAIN = {
    "gather": (("roof.gutter", (100, 110)), ("tank.west", (86, 150))),
    "divert": (("awning.drain", (221, 110)), ("tank.east", (140, 150))),
    "water": (("tank.tap", (169, 195)), ("bed.inlet", (209, 195))),
}
GREYS = dict(dusk=22, slate=102, chalk=245, clay=153, rain=187, mint=215)
FEED = b"feed = warp.end -> loom.top stroke ink width 3"


def grey(data):
    for name, byte in GREYS.items():
        match = f"swatch {name} = ".encode()
        old, = [line for line in data.splitlines() if line.startswith(match)]
        data = data.replace(old, match + f"rgb({byte},{byte},{byte})".encode())
    return data


def point(mark, key):
    return tuple(mark[key][axis] for axis in "xy")


def trace(run, data, args, key):
    report = run.inspect(data, *args)
    f, = report["frames"]
    assert f["number"] == report["frame_count"] == 1
    assert len(f["instances"]) == 4
    if args:
        terms = model_trace(data, report)
        station = int(args[-1])
        assert terms["station"]["value"] == station
        assert terms["loomY"]["value"] == {1: 94, 2: 118}[station]
        assert [w["term"]["name"] for w in report["words"] if "term" in w] == ["station", "loomY"]
        loom, = [c for c in f["instances"] if c["path"] == "loom"]
        assert [t["name"] for t in loom["terms"]] == ["loomY"]
        labels = ["Warp", "Shuttle", "Loom", "Cloth"]
    else:
        labels = ["Roof", "Awning", "Tank", "Herb bed"]
    assert [m["text"] for m in f["marks"] if m["kind"] == "text"] == labels
    anchors = {p["path"]: point(p, "position") for p in f["anchors"]}
    arrows = {m["path"]: m for m in f["marks"] if m["kind"] == "arrow"}
    assert [m["path"] for m in f["marks"] if m["kind"] == "arrow"] == list(key)
    assert len(key) == 3 and len(report["words"]) > len(key)
    assert all(("arrow_span" in m) == (m["kind"] == "arrow") for m in f["marks"])
    assert report["caption"] == "".join(w["text"] for w in report["words"])
    p = run.invoke(data, run.cli, "inspect", run.path, *args, "--text")
    assert p.returncode == 0 and not p.stderr and report["caption"] in p.stdout.decode().splitlines()
    words = report["words"][-len(key):]
    for word, (name, endpoints) in zip(words, key.items()):
        (start, a), (end, b) = endpoints
        mark = arrows[name]
        assert mark["parent"] == "" and spelling(data, mark["span"]) == name
        statement = mark["statement"]
        assert spelling(data, statement) == data.splitlines()[statement["line"] - 1].strip().decode()
        first, last = mark["links"]
        op = mark["arrow_span"]
        assert spelling(data, op) == "->"
        assert statement["start"] == mark["span"]["start"] < first["span"]["start"]
        assert first["span"]["end"] <= op["start"] < op["end"] <= last["span"]["start"]
        assert last["span"]["end"] < mark["ink"]["span"]["start"] < statement["end"]
        assert [x["path"] for x in mark["links"]] == [start, end]
        raw = [spelling(data, x["span"]) for x in mark["links"]]
        expected = ["warp . end" if path == "warp.end" and b"warp . end" in data else path
                    for path in (start, end)]
        assert raw == expected
        assert mark["width"] == 3 and anchors[start] == a and anchors[end] == b
        assert point(mark, "a") == a and point(mark, "b") == b
        for wing, expected in zip(("left", "right"), wings(a, b)):
            near(point(mark, wing), expected)
        assert word == {"text": f" {name} from {start} to {end}.", "span": statement}
        selected = run.inspect(data, *args, "--at", "1", name)
        frame = dict(f, instances=[], anchors=[], marks=[mark])
        assert selected == dict(report, frames=[frame], **paint_fields(data, report, 1, name))
        assert spelling(data, mark["ink"]["span"]) == ("ink" if args else "chalk")
    return report


def loom_motion(run, data, first, second):
    old, new = first["frames"][0], second["frames"][0]
    assert [c["path"] for c in new["instances"]] == ["warp", "shuttle", "loom", "cloth"]
    for a, b in zip(old["instances"], new["instances"]):
        if a["path"] == "loom":
            assert point(a, "origin") == (168, 94) and point(b, "origin") == (168, 118)
        else:
            assert a == b
    for path, pos in weaving(2)["feed"]:
        result = run.inspect(data, "--sample", "station", "2", "--at", "1", path)
        f, = result["frames"]
        owner, = f["instances"]
        anchor, = f["anchors"]
        assert anchor["path"] == path and point(anchor, "position") == pos
        assert anchor["parent"] == owner["path"] == path.split(".")[0]
        assert owner in new["instances"] and anchor in new["anchors"] and f["marks"] == []
    a, b = (next(m for m in f["marks"] if m["path"] == "draw") for f in (old, new))
    assert a["b"] == b["b"] and a["left"] != b["left"] and a["right"] != b["right"]


def pictures(run, data, args, report, key, width, theme):
    svg = run.invoke(data, run.cli, "render", run.path, *args, "--width", str(width), "--theme", theme)
    assert svg.returncode == 0 and not svg.stderr, (theme, width, svg.stderr[:200])
    group, = page(svg.stdout, report, width, theme)
    frame, = report["frames"]
    height = 960 if width == 960 else 1200
    photo = run.capture(data, *args, width=width, height=height, theme=theme)
    return svg.stdout, group, photo, native(photo, frame, key, width, theme)


def single_frame(run, data, args, report):
    request = ("--theme", "light", "--frame", "1", "672", "428")
    svg = run.invoke(data, run.cli, "render", run.path, *args, *request)
    assert svg.returncode == 0 and not svg.stderr, svg.stderr[:200]
    root = static_svg(svg.stdout)
    assert (root.get("width"), root.get("height"), root.get("viewBox")) == ("672", "428", "0 0 672 428")
    title, desc, ground, group = root
    assert f"station = {args[-1]}" in title.text and report["caption"] in desc.text
    assert ground.get("fill") == PALETTE["light"]["paper"]
    assert group.get("transform") == "translate(0 0)" and fitted(group, 672, 428, 2)
    frame_checks(group, report["frames"][0], "light")
    saved = Path(__file__).resolve().parents[1] / "docs/design/pictures" / f"loom-station-{args[-1]}.svg"
    assert saved.read_bytes() == svg.stdout, ("station picture", args[-1])
    return svg.stdout


def reverse(data, key, name):
    first, last = key[name]
    pair = f"{first[0]} -> {last[0]}".encode()
    assert data.count(pair) == 1
    return data.replace(pair, f"{last[0]} -> {first[0]}".encode()), {**key, name: (last, first)}


def reverse_one(run, data, key, original, args, name, before):
    fresh, backwards = reverse(data, key, name)
    changed = trace(run, fresh, args, backwards)
    a, b = original["frames"][0], changed["frames"][0]
    assert a["anchors"] == b["anchors"] and a["instances"] == b["instances"]
    assert [m for m in a["marks"] if m["path"] != name] == [m for m in b["marks"] if m["path"] != name]
    assert changed["caption"] != original["caption"]
    assert original["words"][:-3] == changed["words"][:-3]
    _, _, photo, after = pictures(run, fresh, args, changed, backwards, 960, "dark")
    mark, = [m for m in a["marks"] if m["path"] == name]
    flipped, = [m for m in b["marks"] if m["path"] == name]
    assert flipped["ink"] == mark["ink"] and (flipped["a"], flipped["b"]) == (mark["b"], mark["a"])
    moved_head(before, after, key[name], rgb(colour(mark["ink"], "dark")))
    return photo


def hand_drawn(run, data):
    # A line between anchors follows the loom. Two strokes at fixed positions cannot follow it.
    a, b = (84, 46), (128, 72)
    assert data.count(FEED) == 1
    lines = ["feed = line warp.end loom.top stroke ink width 3"]
    for name, (x, y) in zip(("leftWing", "rightWing"), wings(a, b)):
        lines.append(f"{name} = line ({x:.3f},{y:.3f}) (128,72) stroke ink width 3")
    manual = data.replace(FEED, "\n  ".join(lines).encode())
    for station in (1, 2):
        report = run.inspect(manual, "--sample", "station", str(station))
        assert "feed from" not in report["caption"] and "pass from" in report["caption"]
        marks = {m["path"]: m for m in report["frames"][0]["marks"]}
        end = point(marks["feed"], "b")
        assert end == weaving(station)["feed"][1][1]
        for wing in ("leftWing", "rightWing"):
            assert marks[wing]["kind"] == "line" and "arrow_span" not in marks[wing]
            assert math.dist(end, point(marks[wing], "b")) == (0 if station == 1 else 24)
    # Count UTF-8 statements without indentation, one LF between lines
    # and no trailing LF. The copy used above keeps the frame's indentation.
    return len(FEED), len("\n".join(lines).encode())


def visibility(run):
    source = b"""glide trial 1
part peg() {
    anchor tip = (0,0)
}
frame 100 60 fill paper {
    a = peg() at (20,20)
    b = peg() at (80,20)
    edge = a.tip -> b.tip stroke ink width 2
}
say "A single direction."
"""
    wing = b'    tag = text "I" at (72,16) size 4.5 fill ink\n'
    behind = b"    band = line (17,20) (83,20) stroke ink width 20\n"
    overlap = b"    again = b.tip -> a.tip stroke ink width 2\n"
    narrow = source.replace(b"100 60", b"544 330").replace(b"width 2", b"width 2.5")
    under = source.replace(b"    edge =", behind + b"    edge =")
    for theme in ("light", "dark"):
        for data in [source, narrow, under, source.replace(b"}\nsay", wing.replace(b",16", b",11") + b"}\nsay")]:
            p = run.invoke(data, run.cli, "render", run.path, "--theme", theme, "--width", "320")
            assert p.returncode == 0 and not p.stderr, p.stderr[:180]
            report = run.inspect(data)
            page(p.stdout, report, 320, theme)
            picture = run.capture(data, width=320, height=740, theme=theme)
            paper = rgb(PALETTE[theme]["paper"])
            ink = rgb(PALETTE[theme]["ink"])
            if data == narrow:
                # At the 1.25 px threshold the shaft can straddle two rows.
                tile = Probe(list(rgb_rows(picture)), 24, .5, 544, 330, paper)
                assert any(close(tile.at(46, y), ink, 100) for y in (18, 20, 22))
                continue
            probe = Probe(list(rgb_rows(picture)), 24, 2.72, 100, 60, paper)
            assert all(close(probe.at(76, y), ink, 42) for y in (18, 22))
            if data == under:
                for y, wanted in [(20, ink), (22, paper), (25, ink)]:
                    assert close(probe.at(46, y), wanted, 20)
        for data in [narrow.replace(b"width 2.5", b"width 2.499"),
                     source.replace(b"stroke ink", b"stroke paper"),
                     source.replace(b"}\nsay", overlap + b"}\nsay"),
                     source.replace(b"}\nsay", wing + b"}\nsay")]:
            p = run.invoke(data, run.cli, "render", run.path, "--theme", theme, "--width", "320")
            assert p.returncode == 1 and not p.stdout, (data, p.returncode)
            assert json.loads(p.stderr)["diagnostics"][0]["code"] == "render_limit"
            run.capture(data, width=320, height=740, theme=theme, refused=1)


def check(run):
    spec = run.invoke(b"", run.cli, "schema")
    assert spec.returncode == 0 and not spec.stderr
    schema = json.loads(spec.stdout)
    assert schema["ok"] is True and schema["schema"] == "glide/1"
    catalog = schema["trial"]["arrow"]
    assert catalog["max_per_drawing"] == 32 and catalog["min_length_in_widths"] == 6
    assert catalog["min_stroke"] == 1.25 and catalog["min_contrast"] == 4.5
    weave = (EXAMPLES / "weave-room.glide").read_bytes()
    rain = (EXAMPLES / "rain-collector.glide").read_bytes()
    lengths = hand_drawn(run, weave)
    visibility(run)
    spaced = weave.replace(b"warp.end -> loom.top", b"warp . end->loom.top")
    assert spaced != weave
    trace(run, spaced, ("--sample", "station", "1"), weaving(1))
    stills, tiles, reports = {}, {}, {}
    mutations = 0
    for data, args, key in [
        (weave, ("--sample", "station", "1"), weaving(1)),
        (weave, ("--sample", "station", "2"), weaving(2)),
        (rain, (), RAIN), (grey(rain), (), RAIN),
    ]:
        report = trace(run, data, args, key)
        station = int(args[-1]) if args else None
        if station:
            reports[station] = report
            stills[f"loom-station-{station}.svg"] = single_frame(run, data, args, report)
        elif data != rain:
            assert {s["name"]: rgb(s["hex"]) for s in report["swatches"]} == {
                name: (n, n, n) for name, n in GREYS.items()}
        for width in (320, 960):
            groups = {}
            for theme in ("light", "dark"):
                svg, groups[theme], png, tile = pictures(run, data, args, report, key, width, theme)
                if station == 1:
                    tiles[width, theme] = tile
                    if width == 960 and theme == "light":
                        mutations = check_arrow_mutations(svg, report, width, theme)
                elif station == 2:
                    palette = PALETTE[theme]
                    cloth_controls(tiles[width, theme], tile, key["draw"], rgb(palette["ink"]), rgb(palette["paper"]))
                if width == 960 and theme == "dark":
                    if data == rain:
                        stills["rain.png"] = png
                    elif station == 1:
                        stills["loom-feed.png"] = png
                    if station != 2:
                        opposite = reverse_one(run, data, key, report, args, "feed" if args else "water", tile)
                        if args:
                            stills["loom-reverse.png"] = opposite
                if width == 320 and theme == "light" and not args and data != rain:
                    stills["rain-mono.svg"] = svg
            assert (groups["light"] == groups["dark"]) == (not args)
    loom_motion(run, weave, reports[1], reports[2])
    for wrong, code in [(weave.replace(b"warp.end -> loom.top", b"warp.end -> warp.end"), "arrow_geometry"),
                        (weave.replace(b"warp.end -> loom.top", b"wrong.end -> loom.top"), "unknown_anchor")]:
        failure = run.invoke(wrong, run.cli, "render", run.path)
        assert failure.returncode == 1 and not failure.stdout
        assert json.loads(failure.stderr)["diagnostics"][0]["code"] == code
        run.capture(wrong, refused=1)
    assert (EXAMPLES / "weave-room.glide").read_bytes() == weave and (EXAMPLES / "rain-collector.glide").read_bytes() == rain
    assert len(stills) == 6 and len(tiles) == 4 and mutations == 12 and run.calls == 129
    summary = (f"PASS  {run.calls} calls, 27 SVG/PNG pairs, 2 frame SVGs, 3 reversals, 10 paired refusals. "
               f"Rejected {mutations} SVG changes, 4 stale heads, 6 leftover wings and 8 covered wings. "
               f"One link {lengths[0]} bytes vs three lines {lengths[1]} bytes. Fixed wings missed by 24 units.")
    return stills, summary


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) not in (3, 4):
        raise SystemExit("Run python tools/check_arrows.py PATH_TO_VIEWER PATH_TO_GLIDE [NEW_DIRECTORY] with assertions enabled.")
    with TemporaryDirectory(prefix="glide-arrows-") as work:
        captures, summary = check(Run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(work)))
    if len(sys.argv) == 4:
        folder = Path(sys.argv[3])
        folder.mkdir()
        for name, data in captures.items():
            with (folder / name).open("xb") as output:
                output.write(data)
    print(summary)
