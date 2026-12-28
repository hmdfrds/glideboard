"""Compare two real prints with a model that omits only the visible Fixed inks list."""

from copy import deepcopy
from xml.etree import ElementTree as ET

from check_art_svg import NS, PALETTE, coords, frame_checks, page
from check_composition import trace


FLOWER = b"""glide trial 1
swatch rose = rgb(190,83,60)
swatch lake = rgb(30,139,190)
frame 272 168 fill paper {
  north = circle (136,46) radius 26 fill rose
  east = circle (174,84) radius 26 fill rose
  south = circle (136,122) radius 26 fill rose
  west = circle (98,84) radius 26 fill rose
  rim = circle (136,84) radius 21 fill paper
  centre = circle (136,84) radius 16 fill lake
}
say "Four petals."
"""

FABRIC = b"""glide trial 1
swatch Warp = rgb(190,83,60)
swatch Weft = rgb(30,139,190)
frame 272 168 fill paper {
  down = line (136,38) (136,150) stroke Warp width 20
  left = line (74,94) (120,94) stroke Weft width 12
  right = line (152,94) (198,94) stroke Weft width 12
  above = text "Warp" at (136,25) size 16 fill ink
  beside = text "Weft" at (232,100) size 16 fill ink
}
say "Crossed threads."
"""

CODES = ("#BE533C", "#1E8BBE")


def grey(code):
    r, g, b = bytes.fromhex(code[1:])
    return (299 * r + 587 * g + 114 * b + 500) // 1000


def thread_key(frame):
    # The same words also occur in the description and under Fixed inks.
    clip = frame[2]
    labels = [(t.text, *coords(t, "x", "y")) for t in clip.findall(NS + "text")]
    assert labels == [("Warp", 136, 25), ("Weft", 232, 100)], "thread labels"
    strokes, top, warp, side, weft = clip
    effects = {"opacity", "fill-opacity", "stroke-opacity", "display", "visibility",
               "style", "mask", "filter", "stroke-dasharray"}
    assert all(not node.attrib.keys() & effects for node in frame.iter()), "hidden thread key"
    label_fields = {"id", "data-path", "x", "y", "font-size", "text-anchor", "fill",
                    "{http://www.w3.org/XML/1998/namespace}space"}
    assert all(set(t.attrib) == label_fields and len(t) == 0 for t in (warp, weft)), "thread placement"
    assert float(top.get("y")) + float(top.get("height")) < 38
    assert float(side.get("x")) > 198
    assert grey(warp.get("fill")) == grey(weft.get("fill")) != grey(frame[1].get("fill"))

    # Only these three flat-ended strokes cross y=94. Check the exposed paper
    # on each side of the vertical band even when both inks become grey 112.
    assert strokes.get("stroke-linecap") == "butt" and strokes.get("transform") == "scale(1)"
    assert all("transform" not in s.attrib for s in [clip, *strokes, top, warp, side, weft])
    assert all("stroke-linecap" not in s.attrib for s in strokes)
    assert [grey(s.get("stroke")) for s in strokes] == [112, 112, 112]
    assert grey(frame[1].get("fill")) != 112
    down, left, right = [list(map(float, s.get("d")[1:].replace("L", "").split())) for s in strokes]
    assert down == [136, 38, 136, 150]
    assert left[:2] == [74, 94] and left[3] == right[1] == 94 and right[2:] == [198, 94]
    widths = [float(s.get("stroke-width")) for s in strokes]
    assert widths == [20, 12, 12]
    assert down[0] - widths[0] / 2 - left[2] == right[0] - down[0] - widths[0] / 2 == 6, "paper gaps"


def without_list(root, inks):
    """Reclaim only the final row and its heading. Keep the frame and bottom margin."""
    model = deepcopy(root)
    heading, chip1, name1, code1, chip2, name2, code2 = model[-7:]
    assert heading.tag == NS + "text" and heading.text == "Fixed inks"
    assert coords(heading, "x", "y") == [24, 276]
    for x, chip, name, code in ((24, chip1, name1, code1), (160, chip2, name2, code2)):
        assert chip.tag == NS + "rect" and coords(chip, "x", "y", "width", "height") == [x, 294, 27, 34]
        assert name.tag == code.tag == NS + "text" and chip.get("fill") == code.text
        assert coords(name, "x", "y") == [x + 36, 306] and coords(code, "x", "y") == [x + 36, 327]
    assert [(name1.text, code1.text), (name2.text, code2.text)] == inks
    del model[-7:]
    frame = model[-1]
    assert frame.tag == NS + "g" and frame.get("transform") == "translate(24 78)"
    assert coords(frame[1], "width", "height") == [272, 168]
    # 14 before the heading, 16 + 8 for its line, 8 before the two
    # columns, then 14 + 8 and 13 + 8 for their shared name and code lines.
    height = 78 + 168 + 24
    assert int(root.get("height")) - height == 89
    model.set("height", str(height))
    model.set("viewBox", f"0 0 320 {height}")
    model[2].set("height", str(height))
    return model


def check(run):
    for data, names, caption in ((FLOWER, ("rose", "lake"), "Four petals."),
                                 (FABRIC, ("Warp", "Weft"), "Crossed threads.")):
        report = run.inspect(data)
        trace(report, data)
        frame, = report["frames"]
        inks = list(zip(names, CODES))
        assert [(s["name"], s["hex"]) for s in report["swatches"]] == inks
        assert report["caption"] == caption and frame["ground"]["name"] == "paper"
        assert (frame["width"], frame["height"]) == (272, 168)
        paints = ([names[0]] * 4 + ["paper", names[1]] if data == FLOWER
                  else ["Warp", "Weft", "Weft", "ink", "ink"])
        assert [m["ink"]["name"] for m in frame["marks"]] == paints
        assert all(m["ink"]["span"] == m["ink"]["origin"] for m in frame["marks"])
        for theme in ("light", "dark"):
            svg = run.render(data, 320, theme)
            original, = page(svg, report, 320, theme)
            root = ET.fromstring(svg)
            model = without_list(root, inks)
            assert int(model.get("height")) <= 320 < int(root.get("height"))
            assert root.get("viewBox") == "0 0 320 359"
            assert frame_checks(model[-1], frame, theme) == original
            assert model[1].tag == NS + "desc" and model[1].get("id") == "desc"
            description = model[1].text
            assert description == root[1].text and "Fixed inks " + " ".join(
                f"{name} {code}" for name, code in inks) in description
            assert [t.text for t in model.findall(NS + "text")] == [f"Illustration · {theme.title()}", caption]
            if data == FLOWER:
                circles = model[-1][2][0]
                assert [coords(c, "cx", "cy", "r") for c in circles] == [
                    [136, 46, 26], [174, 84, 26], [136, 122, 26], [98, 84, 26], [136, 84, 21], [136, 84, 16]]
                assert circles[4].get("fill") == PALETTE[theme]["paper"]
                continue
            assert "Frame 1. Warp. Weft." in description
            thread_key(root.find(NS + "g"))
            thread_key(model[-1])
            hidden = deepcopy(model[-1])
            hidden[2][2].set("display", "none")
            run.broken(thread_key, "hidden thread key", hidden)
            displaced = deepcopy(model[-1])
            displaced[2][2].set("dx", "300")
            run.broken(thread_key, "thread placement", displaced)
            wrong = deepcopy(model[-1])
            wrong[2][2].text, wrong[2][4].text = "Weft", "Warp"
            run.broken(thread_key, "thread labels", wrong)
            del wrong[2][1:]
            run.broken(thread_key, "thread labels", wrong)
            joined = deepcopy(model[-1])
            joined[2][0][1].set("d", "M74 94 L126 94")
            run.broken(thread_key, "paper gaps", joined)
