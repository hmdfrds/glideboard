"""Trace two equal strokes through explicit arguments and fixed swatches."""

from copy import deepcopy
from xml.etree import ElementTree as ET

import check_art_svg
import check_composition

from .paint import opaque_frame


SOURCE = """glide trial 1
# Café routes
swatch rose = rgb(180,32,64)
swatch plum = rgb(180,32,64)
part stripe(tone paint) {
  river = line (10,18) (100,18) stroke tone width 4
  park = line (10,42) (70,42) stroke rose width 4
}
part pair(colour paint) {
  routes = stripe(colour)
}
frame 120 60 fill paper {
  map = pair(rose)
}
say "River above Park."
""".encode()


def token(data, span, prefix, text):
    # Equal spellings can still point at the wrong occurrence.
    assert check_composition.spelling(data, span) == text
    site = (prefix + text).encode()
    assert data.count(site) == 1
    assert span["start"] == data.index(site) + len(prefix.encode()), "paint site"


def owners(data, report, outer, rose):
    check_composition.trace(report, data)
    colours = {"rose": rose, "plum": "#B42040"}
    assert [s["name"] for s in report["swatches"]] == list(colours)
    for swatch in report["swatches"]:
        name = swatch["name"]
        assert swatch["hex"] == colours[name]
        token(data, swatch["span"], "swatch ", name)
        rgb = ",".join(map(str, bytes.fromhex(colours[name][1:])))
        token(data, swatch["value_span"], f"swatch {name} = ", f"rgb({rgb})")

    frame, = report["frames"]
    assert (frame["width"], frame["height"], frame["ground"]["name"]) == (120, 60, "paper")
    assert report["caption"] == "River above Park."
    parent, child = frame["instances"]
    assert (parent["path"], child["path"]) == ("map", "map.routes")
    origin = parent["arguments"][0]["argument"]
    for call, part, parameter, supplied in ((parent, "pair", "colour", outer),
                                            (child, "stripe", "tone", "colour")):
        arg, = call["arguments"]
        assert (call["part"], arg["kind"], arg["name"]) == (part, "paint", parameter)
        token(data, arg["parameter"], f"part {part}(", parameter)
        token(data, arg["argument"], f"= {part}(", supplied)
        assert arg["value"]["span"] == arg["argument"]
        assert arg["origin"] == arg["value"]["origin"] == origin
        assert (arg["value"]["name"], arg["value"].get("hex")) == (outer, colours.get(outer))

    river, park = frame["marks"]
    for mark, path, y, end, site, paint in ((river, "river", 18, 100, "tone", outer),
                                           (park, "park", 42, 70, "rose", "rose")):
        assert mark["path"] == "map.routes." + path
        assert (mark["kind"], mark["width"]) == ("line", 4)
        assert mark["a"] == dict(x=10, y=y) and mark["b"] == dict(x=end, y=y)
        ink = mark["ink"]
        token(data, ink["span"], f"({end},{y}) stroke ", site)
        assert (ink["name"], ink.get("hex")) == (paint, colours.get(paint))
    assert river["ink"]["origin"] == origin, "river owner"
    assert park["ink"]["origin"] == park["ink"]["span"], "park owner"


def stroke_frame(root):
    frame = opaque_frame(root)
    assert check_art_svg.coords(frame[1], "width", "height") == [480, 240]
    clip = frame[2]
    strokes, = clip
    assert strokes.get("transform") == "scale(4)" and "transform" not in clip.attrib
    assert len(strokes) == 2 and all("transform" not in line.attrib for line in strokes)


def check(run):
    def draw(data, outer, rose="#B42040"):
        report = run.inspect(data)
        owners(data, report, outer, rose)
        frame, = report["frames"]
        for mark in frame["marks"]:
            focused = run.inspect(data, "--at", "1", mark["path"])
            fields = check_composition.paint_fields(data, report, 1, mark["path"])
            assert focused == {**report, "frames": [{**frame, "marks": [mark]}], **fields}
        pages = []
        for theme in ("light", "dark"):
            svg = run.render(data, 528, theme)
            check_art_svg.page(svg, report, 528, theme)
            root = ET.fromstring(svg)
            stroke_frame(root)
            if outer == "moss":
                # Mutate the tree only. Keep the printed bytes and reported ink intact.
                line = root.find(f".//{check_art_svg.NS}path[@data-path='map.routes.river']")
                line.set("stroke-opacity", "0")
                run.broken(stroke_frame, "opaque paint", root)
            pages.append(svg)
        return report, pages

    original, pages = draw(SOURCE, "rose")
    wrong = deepcopy(original)
    river, park = wrong["frames"][0]["marks"]
    river["ink"]["origin"] = park["ink"]["origin"]
    run.broken(owners, "river owner", SOURCE, wrong, "rose", "#B42040")
    wrong = deepcopy(original)
    a, b = wrong["swatches"]
    a["value_span"] = b["value_span"]
    run.broken(owners, "paint site", SOURCE, wrong, "rose", "#B42040")

    # Changing the caller alone leaves Park fixed. Changing a declaration
    # reaches both strokes only when both name the same swatch.
    def argument(paint):
        span = original["frames"][0]["instances"][0]["arguments"][0]["argument"]
        return SOURCE[:span["start"]] + paint + SOURCE[span["end"]:]

    draw(argument(b"moss"), "moss")
    separate = argument(b"plum")
    aliases, same = draw(separate, "plum")
    assert same == pages
    for data, report, outer in ((SOURCE, original, "rose"), (separate, aliases, "plum")):
        span = report["swatches"][0]["value_span"]
        changed = data[:span["start"]] + b"rgb(32,64,180)" + data[span["end"]:]
        draw(changed, outer, "#2040B4")

    bad = argument(b"rosy")
    for verb in ("inspect", "render"):
        error = run.refuse(bad, "unknown_paint", verb)
        assert set(error) == {"schema", "ok", "diagnostics"}
        issue, = error["diagnostics"]
        assert issue["message"] == "Choose a swatch, paint argument or theme role."
        token(bad, issue["span"], "= pair(", "rosy")
