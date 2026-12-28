"""Check an opaque label and measure one arrow against its adjacent paint."""

from xml.etree import ElementTree as ET

from check_art_svg import NS, page
from check_composition import trace
from check_svg import contrast


SIGN = b"""glide trial 1
swatch card = rgb(250,249,244)
swatch letters = rgb(115,115,114)
swatch night = rgb(16,38,48)
swatch guide = rgb(108,108,115)
frame 272 144 fill card {
  band = line (16,52) (256,52) stroke night width 72
  shaft = line (48,52) (224,52) stroke guide width 6
  upper = line (200,32) (224,52) stroke guide width 6
  lower = line (200,72) (224,52) stroke guide width 6
  direction = text "East" at (136,120) size 16 fill letters
}
say "The trail heads east."
"""


def ratio(ink, ground, expected, minimum):
    actual = contrast(ink, ground)
    assert abs(actual - expected) < 1e-6, (ink, ground, actual)
    assert f"{actual:.2f}" == f"{minimum:.2f}"
    assert (actual >= minimum) == (expected >= minimum), "rounded contrast"


def adjacent(root, arrow, expected):
    frame, = root.findall(NS + "g")
    defs, card, clip = frame
    strokes, panel, label = clip
    assert defs[0][0].attrib == {"width": "272", "height": "144"}
    assert [p.get("data-path") for p in strokes] == ["band", "shaft", "upper", "lower"], "paint order"
    assert strokes.get("transform") == "scale(1)" and strokes.get("stroke-linecap") == "butt"
    assert all("transform" not in p.attrib for p in [clip, *strokes, panel, label])
    for node in [root, *frame.iter()]:
        assert not node.attrib.keys() & {"opacity", "stroke-opacity", "fill-opacity", "stroke-dasharray",
                                         "style", "mask", "filter", "visibility", "display"}, "opaque paint"
    # The band spans x=16..256, y=16..88. Including half the stroke width,
    # the arrow fits inside x=45..227, y=29..75. Its label backing starts below.
    assert [(p.get("d"), p.get("stroke-width")) for p in strokes] == [
        ("M16 52 L256 52", "72"), ("M48 52 L224 52", "6"),
        ("M200 32 L224 52", "6"), ("M200 72 L224 52", "6"),
    ], "arrow geometry"
    assert float(panel.attrib["y"]) > 88 and label.text == "East"
    assert card.get("fill") == panel.get("fill") == "#FAF9F4" and label.get("fill") == "#737372"
    ratio(label.attrib["fill"], panel.attrib["fill"], 4.502783, 4.5)
    ground = strokes[0].attrib["stroke"]
    assert ground == "#102630", "local background"
    for part in strokes[1:]:
        ink = part.attrib["stroke"]
        assert ink == arrow
        assert contrast(ink, card.attrib["fill"]) > 3  # The card alone would pass both arrows.
        ratio(ink, ground, expected, 3)


def check(run):
    # Each neighbour changes only one blue channel. Both arrows may render.
    for data, letters, text_ratio, arrow, arrow_ratio in (
        (SIGN, "#737372", 4.502783, "#6C6C73", 3.003237),
        (SIGN.replace(b"115,115,114", b"115,115,115"), "#737373", 4.498127, "#6C6C73", 3.003237),
        (SIGN.replace(b"108,108,115", b"108,108,114"), "#737372", 4.502783, "#6C6C72", 2.999824),
    ):
        report = run.inspect(data)
        trace(report, data)
        frame, = report["frames"]
        marks = frame["marks"]
        assert (frame["width"], frame["height"], frame["ground"]["hex"]) == (272, 144, "#FAF9F4")
        assert [m["path"] for m in marks] == ["band", "shaft", "upper", "lower", "direction"]
        assert all(m["ink"]["origin"] == m["ink"]["span"] for m in marks)
        assert [m["ink"]["hex"] for m in marks] == ["#102630", arrow, arrow, arrow, letters]
        assert marks[-1]["text"] == "East" and marks[-1]["size"] == 16
        ratio(marks[-1]["ink"]["hex"], frame["ground"]["hex"], text_ratio, 4.5)
        for theme in ("light", "dark"):
            if text_ratio < 4.5:
                error = run.refuse(data, "render_limit", "render", "--width", "320", "--theme", theme)
                assert error["schema"] == "glide-trial/1"
                message = "Check label placement, colours and frame dimensions at this width."
                assert error["diagnostics"][0]["message"] == message
                continue
            svg = run.render(data, 320, theme)
            page(svg, report, 320, theme)
            root = ET.fromstring(svg)
            adjacent(root, arrow, arrow_ratio)
            strokes = root.find(NS + "g")[2][0]
            band = strokes[0].attrib.copy()
            for key, value, reason in (("stroke-opacity", "0.5", "opaque paint"),
                                       ("stroke-width", "12", "arrow geometry"),
                                       ("stroke", "#FAF9F4", "local background")):
                strokes[0].set(key, value)
                run.broken(adjacent, reason, root, arrow, arrow_ratio)
                strokes[0].attrib = band.copy()
            strokes[0], strokes[1] = strokes[1], strokes[0]
            run.broken(adjacent, "paint order", root, arrow, arrow_ratio)
