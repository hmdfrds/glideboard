"""Visibility conditions shared by the single-frame illustration checks."""

from check_art_svg import NS


def opaque_frame(root):
    """Check the drawing and its ancestors. Palette chips have their own borders."""
    frame, = root.findall(NS + "g")
    effects = {"opacity", "fill-opacity", "stroke-opacity", "stroke-dasharray",
               "style", "mask", "filter", "visibility", "display"}
    assert all(not node.attrib.keys() & effects for node in [root, *frame.iter()]), "opaque paint"
    assert "transform" not in root.attrib
    assert frame.get("transform") == "translate(24 78)"
    return frame
