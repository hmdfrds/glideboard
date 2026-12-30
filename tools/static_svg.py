"""Test the static SVG dialect emitted by Glideboard. Only for generated fixtures."""

import io
from math import isfinite
import re
from xml.etree import ElementTree as ET


NS = "{http://www.w3.org/2000/svg}"
SPACE = "{http://www.w3.org/XML/1998/namespace}space"
ATTRS = {
    NS + "svg": {"width", "height", "viewBox", "role", "aria-labelledby", "aria-describedby", "font-family"},
    NS + "title": {"id"},
    NS + "desc": {"id"},
    NS + "defs": set(),
    NS + "clipPath": {"id"},
    NS + "g": {"id", "role", "aria-label", "data-path", "data-from", "data-to", "transform", "clip-path", "stroke-linecap", "fill", "aria-hidden",
               "pointer-events", "font-family", "font-size", "text-anchor"},
    NS + "text": {"id", "aria-hidden", "data-path", "x", "y", "font-size", "font-weight", "text-anchor", "fill", SPACE},
    NS + "rect": {"id", "x", "y", "width", "height", "rx", "fill", "stroke", "stroke-width", "stroke-opacity"},
    NS + "circle": {"id", "data-path", "cx", "cy", "r", "fill", "stroke", "stroke-width"},
    NS + "line": {"id", "x1", "x2", "y1", "y2", "stroke", "stroke-width"},
    NS + "path": {"id", "data-path", "d", "fill", "stroke", "stroke-width", "stroke-opacity"},
}
NUMBER = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
# Other allowed attributes are numeric. Geometry and theme checks live with each reader.
VALUES = {
    "id": r"[A-Za-z][A-Za-z0-9_-]*",
    "data-path": r"[A-Za-z][A-Za-z0-9_.\[\]]*",
    # The ends of a link in a graph that is drawn as lists. Its words for a screen reader are any text.
    "data-from": r"[A-Za-z][A-Za-z0-9_.]*",
    "data-to": r"[A-Za-z][A-Za-z0-9_.]*",
    "aria-label": r"[^\x00-\x1f]+",
    "viewBox": rf"0 0 {NUMBER} {NUMBER}",
    "role": "img|graphics-document document|list|listitem",
    "aria-labelledby": "title",
    "aria-describedby": "desc",
    "aria-hidden": "true",
    "pointer-events": "none",
    "font-family": "Segoe UI, Arial, sans-serif|Consolas, monospace",
    "text-anchor": "middle",
    SPACE: "preserve",
    "fill": "none|#[0-9A-F]{6}",
    "stroke": "#[0-9A-F]{6}",
    "stroke-linecap": "butt|round",
    "d": r"M[0-9MLQCHVhlvZeE .+-]+",
    "transform": rf"translate\({NUMBER} {NUMBER}\)|scale\({NUMBER}\)",
    "clip-path": r"url\(#clip-[0-9]+\)",
}


# Colours and names can look like numbers. Only these texts are measured.
MEASURED = {"viewBox", "d", "transform"}


def _clips(parent):
    # Each scaled layer needs its own reference to the same local rectangle.
    # A plot can have an unscaled cue between its fixed and measured layers.
    clips = []
    layers = []
    for child in parent:
        if child.get("transform", "").startswith("scale("):
            # Scaled artwork outside of a clip could cover the whole page.
            assert child is parent[0] and parent.attrib.keys() == {"clip-path"}
        if child.tag == NS + "clipPath":
            assert parent.tag == NS + "defs"
        if child.tag == NS + "defs":
            assert len(child) == 1 and child[0].tag == NS + "clipPath"
            clip = child[0]
            assert len(clip) == 1 and clip[0].tag == NS + "rect"
            assert parent[0] is child and parent[1].tag == NS + "rect"
            # An off-page clip can hide all the marks while leaving a cue.
            assert clip[0].attrib == {d: parent[1].get(d) for d in ("width", "height")}
            assert parent[1].get("x", "0") == parent[1].get("y", "0") == "0"
            clips.append(clip.get("id"))
        if len(child) and child[0].get("transform", "").startswith("scale("):
            assert child.tag == child[0].tag == NS + "g"
            layers.append(child)
        else:
            assert "clip-path" not in child.attrib
    if clips or layers:
        assert len(clips) == 1 and 1 <= len(layers) <= 2
        for layer in layers:
            assert layer.attrib == {"clip-path": f"url(#{clips[0]})"}
            assert layer[0].get("transform") == layers[0][0].get("transform")
        if len(layers) == 2:
            assert parent[-1] is layers[1]
            cues = [c for c in parent if c.get("id", "").startswith("selected-")]
            assert not cues or parent.findall(NS + "g") == [layers[0], *cues, layers[1]]
            assert len(cues) <= 1


def _spoken(root):
    """What a screen reader finds. A list holds items and the lines between them. An item has no name, for nobody hears it (W3C, ARIA Authoring Practices, names by role).
    It holds images with a name, then at most one list. Nothing else has a role or a name, and the rows of an image are hidden, for its name says
    them. A group without a role holds none either, so no list stands in a part that is hidden. A page with a list is a document: an image would
    hide all of it."""
    holds = {"page": {None, "list"}, "plain": {None}, "list": {None, "listitem"}, "listitem": {None, "img", "list"}, "img": {None}}
    lists = 0

    def walk(node, role):
        nonlocal lists
        inner = [child.get("role") for child in node]
        assert set(inner) <= holds[role], (role, inner)
        if role == "list":
            lists += 1
            assert "listitem" in inner, "empty list"
            assert all(kind or child.tag == NS + "path" for child, kind in zip(node, inner)), "more than items and lines between them"
        if role == "listitem":
            known = [kind for kind in inner if kind]
            images = ["img"] * known.count("img")
            assert images and known in (images, [*images, "list"]), inner
        for child, kind in zip(node, inner):
            assert ("aria-label" in child.attrib) == (kind in ("list", "img")), child.attrib
            assert kind is None or "aria-hidden" not in child.attrib, "hidden list"
            if role in ("listitem", "img"):
                assert child.tag != NS + "text" or child.get("aria-hidden") == "true", "heard twice"
                assert kind or child.tag != NS + "g", "a group without a role"
            walk(child, kind or "plain")

    walk(root, "page")
    assert (lists > 0) == (root.get("role") == "graphics-document document")


def static_svg(data: bytes) -> ET.Element:
    if not __debug__:
        raise RuntimeError("SVG checks require assertions enabled.")
    # The writer emits UTF-8 and escapes literal '<'. Reject declarations and
    # processing instructions before ElementTree can consume or discard them.
    assert b"<!" not in data and b"<?" not in data and b"\0" not in data
    try:
        root = ET.fromstring(data.decode("utf-8"))
    except (UnicodeDecodeError, ET.ParseError) as error:
        raise AssertionError("Expected a UTF-8 SVG document") from error
    # ElementTree drops declarations of unused namespaces. Only the one of SVG may occur.
    assert [name for _, name in ET.iterparse(io.BytesIO(data), events=("start-ns",))] == [("", NS[1:-1])]
    assert root.tag == NS + "svg" and root.attrib.keys() == ATTRS[root.tag]
    assert root.get("role") in ("img", "graphics-document document")
    for name in ("title", "desc"):
        parts = root.findall(NS + name)
        assert len(parts) == 1 and parts[0].get("id") == name and (parts[0].text or "").strip(), name
    ids = set()
    for node in root.iter():
        assert node.tag in ATTRS and (node is root or node.tag != root.tag), node.tag
        assert node.attrib.keys() <= ATTRS[node.tag], (node.tag, node.attrib.keys() - ATTRS[node.tag])
        for name, value in node.items():
            assert re.fullmatch(VALUES.get(name, NUMBER), value), (node.tag, name, value)
            if name not in VALUES or name in MEASURED:
                assert all(isfinite(float(n)) for n in re.findall(NUMBER, value)), (node.tag, name, value)
        if "id" in node.attrib:
            key = node.get("id")
            assert key not in ids, key
            ids.add(key)
        _clips(node)
    _spoken(root)
    return root


def check_mutations(data: bytes) -> None:
    """Plant one edit at a time in a real CLI export, without opening it."""
    static_svg(data)

    def reject(changed, edit):
        assert changed != data, edit
        try:
            static_svg(changed)
        except AssertionError:
            return
        raise AssertionError(("accepted SVG mutation", edit))

    def insert(fragment):
        return data.replace(b"</svg>", fragment + b"</svg>", 1)

    item = b'<g role="list" aria-label="Things"><g role="listitem"><g role="img" aria-label="A"/>%s</g></g>'
    # A right list belongs on a page with lists only.
    if b' role="list" ' in data:
        static_svg(insert(item % b""))
        static_svg(insert(item % (item % b"")))
        reject(data.replace(b"graphics-document document", b"img", 1), "an image with lists")
    else:
        reject(insert(item % b""), "a list in an image")
        reject(data.replace(b' role="img"', b' role="graphics-document document"', 1), "a document without lists")
    text = b"https://example.invalid/ink.svg#red url(#clip-7)"
    good = insert(b'<text x="1" y="2">' + text + b' &lt;script&gt;</text>')
    assert static_svg(good)[-1].text == text.decode() + " <script>"
    for fragment in (
        b'<animate attributeName="width" values="1;2" dur="1s"/>',
        b'<set attributeName="fill" to="#000000"/>',
        b'<script>void 0</script>',
        b'<g onLoad="void 0"/>',
        b'<rect xmlns="urn:foreign" width="1" height="2"/>',
        b'<image href="https://example.invalid/image.png"/>',
        b'<g href="https://example.invalid/paint.svg"/>',
        b'<g xml:base="https://example.invalid/"/>',
        b'<g xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="#title"/>',
        b'<g xmlns:unused="https://example.invalid/"/>',
        b'<g style="fill: red"/>',
        b'<g role="img" aria-label="Another page"/>',
        b'<g role="list"/>',
        b'<g aria-label="Nobody hears this"/>',
        b'<g role="list" aria-label="Nothing"/>',
        b'<g role="list" aria-label="Without items"><path d="M1 2h3"/></g>',
        b'<g role="list" aria-label="An image is no item"><g role="listitem"><g role="img" aria-label="A"/></g><g role="img" aria-label="B"/></g>',
        b'<g role="list" aria-label="Words beside the items"><g role="listitem"><g role="img" aria-label="A"/></g><text x="1" y="2">B</text></g>',
        b'<g role="list" aria-label="A name on an item"><g role="listitem" aria-label="A"><g role="img" aria-label="A"/></g></g>',
        b'<g role="list" aria-label="An item without words"><g role="listitem"><rect x="1" y="2" width="1" height="1"/></g></g>',
        b'<g role="list" aria-label="No name"><g role="listitem"><g role="img"/></g></g>',
        b'<g role="list" aria-label="Heard twice"><g role="listitem"><g role="img" aria-label="A"><text x="1" y="2">A</text></g></g></g>',
        b'<g role="list" aria-label="Hidden"><g role="listitem" aria-hidden="true"><g role="img" aria-label="A"/></g></g>',
        b'<g aria-hidden="true">' + item % b"" + b"</g>",
        item % b'<g><text x="1" y="2">A</text></g>',
        item % (item % b"" * 2),
        (item % b"").replace(b'<g role="img" aria-label="A"/>', item % b"" + b'<g role="img" aria-label="A"/>'),
        b'<g filter="url(https://example.invalid/ink.svg#red)"/>',
        b'<g fill=" u&#x52;l( https://example.invalid/ink.svg#red )"/>',
        b'<g clip-path="url(#clip-999999)"/>',
        b'<g id="desc"/>',
        b'<rect width="1e999" height="2"/>',
        b'<g transform="translate(1 -1e999)"/>',
        b'<path d="M0 0L1e999 1"/>',
        b'<g><rect width="1" height="1"/><g transform="scale(1)"><circle r="9999"/></g></g>',
        b'<?xml-stylesheet href="https://example.invalid/ink.css"?>',
    ):
        reject(insert(fragment), fragment)
    reject(b"<!DOCTYPE svg>" + data, "doctype")
    reject(data.replace(b'viewBox="0 0 ', b'viewBox="0 0 1e999', 1), "infinite view box")
    for name in (b"title", b"desc"):
        reject(data.replace(b'id="' + name + b'"', b'id="missing"', 1), name)
    # A graph-only page has no clips. Where present, edit a real reference.
    clip = re.search(rb'clip-path="url\(#(clip-[0-9]+)\)"', data)
    if clip:
        start = b'<clipPath id="' + clip[1] + b'"><rect '
        reject(data.replace(start, start + b'x="1600" ', 1), "shifted clip")
        reject(insert(b'<g id="' + clip[1] + b'"/>'), "duplicate clip ID")
        reject(data.replace(clip[0], b'clip-path="url(#title)"', 1), "wrong target")
        reject(data.replace(clip[0], b'clip-path="URL( //example.invalid/art#cut )"', 1), "external clip")
        # A second scaled layer inside or beside the clip has no clip of its own.
        layer = b"<g " + clip[0] + b">"
        extra = b'<g transform="scale(9)"><circle r="1"/></g>'
        first = data.index(b"</g>", data.index(layer)) + 4
        reject(data[:first] + extra + data[first:], "second scaled layer")
        reject(data.replace(layer, extra + layer, 1), "scaled layer beside the clip")
        for i, match in enumerate(re.finditer(re.escape(clip[0]), data)):
            reject(data[:match.start()] + data[match.end():], ("lost clip", i))
