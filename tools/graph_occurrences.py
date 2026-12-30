"""Trace repeated arrows through the two CLI readings and the exported pictures."""

from copy import deepcopy
from hashlib import sha256
import json
from xml.etree import ElementTree as ET

from check_svg import NS, ROLES, page


def member_pairs(pairs):
    obj = dict(pairs)
    assert len(obj) == len(pairs), "duplicate JSON member"
    if "start" in obj:
        assert all(type(n) is int for n in obj.values()), "integer byte positions"
    return obj


def verify(data, offsets, gap, panels, text):
    """`offsets` are the hand-counted arrows of the one graph. These fixtures use one-letter names."""
    def span(start, end):
        return dict(start=start, end=end, line=1 + data.count(b"\n", 0, start),
                    column=start - data.rfind(b"\n", 0, start))

    lines = ["Scene  base", "Graph · panel 1"]
    panel, = panels
    assert panel["kind"] == "chain"
    assert len(panel["edges"]) == len(offsets), "number of links"
    assert panel["span"] == span(offsets[0] - gap - 1, offsets[-1] + 3 + gap)
    first = {}
    for edge, arrow in zip(panel["edges"], offsets):
        left, right = arrow - gap - 1, arrow + 2 + gap
        a, b = data[left:left + 1].decode(), data[right:right + 1].decode()
        assert data[arrow:arrow + 2] == b"->" and a.isalpha() and b.isalpha()
        source, token, target = span(left, left + 1), span(arrow, arrow + 2), span(right, right + 1)
        assert edge == {"group": [], "from": [a], "to": [b], "from_span": source, "arrow_span": token,
                        "to_span": target}, "edge occurrence"
        first.setdefault(a, source)
        first.setdefault(b, target)
        lines.append(f"{a} → {b}  ·  line {token['line']}  ·  from [{left},{left + 1})  "
                     f"arrow [{arrow},{arrow + 2})  to [{right},{right + 1})")
    assert panel["nodes"] == [dict(path=[k], made_by="mention", span=s) for k, s in first.items()], "first mention"
    lines += [f"{k}  ·  made by mention on line {s['line']}" for k, s in first.items()]
    assert text == ("\n".join(lines) + "\n").encode(), "text reading"


def reject(reason, *args):
    try:
        verify(*args)
    except AssertionError as error:
        assert error.args == (reason,), error
    else:
        raise AssertionError(f"Accepted an incorrect {reason}")


def substitutions(data, offsets, panels, text):
    # Try equal spellings in another role, link or comment, then wrong positions and names.
    edges = panels[0]["edges"]
    for key, wrong in (("from_span", edges[2]["from_span"]), ("to_span", edges[2]["to_span"]),
                       ("arrow_span", edges[5]["arrow_span"]),
                       ("arrow_span", dict(start=40, end=42, line=4, column=5)),
                       ("arrow_span", dict(start=21, end=23, line=3, column=4)),
                       ("arrow_span", dict(edges[0]["arrow_span"], column=4)), ("to", ["a"]), ("to", "b")):
        altered = deepcopy(panels)
        altered[0]["edges"][0][key] = wrong
        reject("edge occurrence", data, offsets, 1, altered, text)
    altered = deepcopy(panels)
    edge = altered[0]["edges"][0]
    edge["arrow"] = edge.pop("arrow_span")
    reject("edge occurrence", data, offsets, 1, altered, text)
    altered = deepcopy(panels)
    altered[0]["edges"].pop()
    reject("number of links", data, offsets, 1, altered, text)
    altered = deepcopy(panels)
    altered[0]["nodes"][1]["span"] = edges[2]["to_span"]
    reject("first mention", data, offsets, 1, altered, text)
    altered = deepcopy(panels)
    altered[0]["nodes"][1]["made_by"] = "line"
    reject("first mention", data, offsets, 1, altered, text)
    reject("text reading", data, offsets, 1, panels, text.replace(b"to [23,24)", b"to [33,34)", 1))
    lines = text.splitlines(keepends=True)
    lines[2], lines[4] = lines[4], lines[2]
    reject("text reading", data, offsets, 1, panels, b"".join(lines))


def utf16_alias(data, edges):
    units = data.decode().encode("utf-16-le")
    assert len(data) == 26 and len(units) == 2 * 23
    for edge, arrow in zip(edges, (17, 20)):
        for key, start, end in (("from_span", arrow - 1, arrow), ("arrow_span", arrow, arrow + 2),
                                ("to_span", arrow + 2, arrow + 3)):
            for side, unit in (("start", start), ("end", end)):
                prefix = data[:edge[key][side]]
                assert prefix.decode().encode("utf-16-le") == units[:2 * unit]
                assert units[:2 * unit].decode("utf-16-le").encode() == prefix
    # Taking the first edge's bytes as code units silently selects the second edge.
    left, right = edges[0]["from_span"]["start"], edges[0]["to_span"]["end"]
    assert (left, right) == (19, 23) and units[2 * left:2 * right].decode("utf-16-le") == "a->a"
    arrow = edges[0]["arrow_span"]
    assert units[2 * arrow["start"]:2 * arrow["end"]].decode("utf-16-le") == "->"


def authored_heading(run):
    heading = "Graph · panel 1"
    link = "a → b  ·  line 2  ·  from [10,11)  arrow [11,13)  to [13,14)"
    made = [f"{name}  ·  made by mention on line 2" for name in "ab"]
    graph = b"glide 1\n  a->b"
    authored = [heading, link, *made]
    notes = ("glide 1\n# a->b\n" + "\n".join(f'say "{words}"' for words in authored)).encode()
    assert graph[10:14] == notes[10:14] == b"a->b"
    genuine = run(graph, "inspect", "--text").decode()
    assert genuine == "\n".join(["Scene  base", *authored]) + "\n"
    panels = json.loads(run(notes, "inspect"))["panels"]
    assert [p["kind"] for p in panels] == ["caption"] * 4
    assert [p["text"] for p in panels] == authored
    # A plain concatenation of the authored lines used to imitate the real report.
    assert "Scene  base\n" + "".join(p["text"] + "\n" for p in panels) == genuine
    labelled = run(notes, "inspect", "--text").decode()
    assert labelled == "Scene  base\n" + "".join(f"Caption · panel {i}  {words}\n" for i, words in enumerate(authored, 1))
    assert labelled != genuine


def box(tint, name, x, y, width, height):
    frame = dict(x=x, y=y, width=width, height=height, rx=9, fill="none", stroke=tint)
    # The baseline of the letters lies 5 below the middle of the box.
    return [("frame", "rect", dict(frame, **{"stroke-width": 1.5}), None),
            ("label", "text", dict(x=x + width // 2, y=y + height // 2 + 5), name)]


def arrow(tint, tip, y, length):
    line = {"d": f"M{tip - length} {y}H{tip - 7}", "fill": "none", "stroke": tint, "stroke-width": 2}
    return [("shaft", "path", line, None), ("head", "path", {"d": f"M{tip} {y}l-9 -5v10Z", "fill": tint}, None)]


# Every mark of a page 960 wide, in the order of painting. The numbers are worked out by hand, not taken from the program.
def rows(tint, links):
    """One graph with equal links gets a row for each, also when nothing but the equal link asks for it."""
    return [mark for i, (a, b) in enumerate(links) for mark in (
        *box(tint, a, 4, 4 + 52 * i, 432, 40), *arrow(tint, 472, 24 + 52 * i, 32), *box(tint, b, 476, 4 + 52 * i, 432, 40))]


def chain(tint, links):
    """Without equal links the layout is a chain: all arrows, then all boxes."""
    names = links[0][0] + "".join(b for _, b in links)
    return [mark for i in range(len(links)) for mark in arrow(tint, 406 + 144 * i, 26, 44)] + [
        mark for i, name in enumerate(names) for mark in box(tint, name, 266 + 144 * i, 4, 92, 44)]


def drawing(root, theme, links, layout):
    ink, teal = ROLES[theme][1:3]
    # Nothing may stand after the graph, or it could be painted over. Its place follows from the three headings above it.
    assert [e.tag.removeprefix(NS) for e in root] == "title desc rect path text text text g".split(), "cover"
    assert root[-1].attrib == {"transform": "translate(24 105)"}, "place"
    group, = root[-1]
    assert group.attrib == {"fill": ink, "font-family": "Consolas, monospace", "font-size": "15", "text-anchor": "middle"}, "place"
    assert [t.text for t in root.findall(NS + "text")][2:] == ["Graph · panel 1"]
    words = "".join(f"{a} to {b}. " for a, b in links)
    assert root.findtext(NS + "desc") == "Scene base Graph · panel 1 " + words
    assert group.findtext(NS + "desc") == words
    # Each mark has its place in the list. One more, one inside another or one in another order could lie over an arrow.
    marks = layout(teal, links)
    shown = [e for e in group.iter() if e is not group]
    assert [e.tag.removeprefix(NS) for e in shown] == ["desc", *(tag for _, tag, _, _ in marks)], "cover"
    for element, (part, _, attributes, text) in zip(shown[1:], marks):
        assert element.attrib == {name: str(value) for name, value in attributes.items()}, part
        assert element.text == text, part


def visible_links(svg, theme, links, layout):
    root = page(svg, 960, theme)
    drawing(root, theme, links, layout)
    paper = root.find(NS + "rect")
    head = [attributes["d"] for part, _, attributes, _ in layout(ROLES[theme][2], links) if part == "head"][-1]
    x, y = map(int, head[1:head.index("l")].split())
    disc = ET.Element(NS + "circle", cx=str(x - 22), cy=str(y), r="24", fill=paper.get("fill"))
    # The last box is painted after the last arrow, so it can hide it without one more mark.
    plate = dict(x=str(x - 46), y=str(y - 24), width="48", height="48", fill=paper.get("fill"))
    inner = f"{NS}g/{NS}g"
    # Keep coordinates, labels and descriptions intact. A valid palette permits 'none'.
    for part, spoil in (
        ("shaft", lambda r: r.find(inner).findall(NS + "path")[0].set("stroke", "none")),
        ("head", lambda r: r.find(inner).findall(NS + "path")[1].set("fill", "none")),
        ("place", lambda r: r.find(NS + "g").set("transform", "translate(4000 105)")),
        ("place", lambda r: r.find(inner).set("transform", "translate(4000 0)")),
        ("cover", lambda r: r.append(deepcopy(paper))),
        ("cover", lambda r: r.find(inner).append(deepcopy(paper))),
        ("cover", lambda r: r.find(inner).append(deepcopy(disc))),
        ("frame", lambda r: r.find(inner).findall(NS + "rect")[-1].attrib.update(plate)),
        ("frame", lambda r: r.find(inner).findall(NS + "rect")[-1].set("stroke-width", "100")),
    ):
        changed = deepcopy(root)
        spoil(changed)
        try:
            drawing(changed, theme, links, layout)
        except AssertionError as error:
            assert error.args == (part,), error
        else:
            raise AssertionError(f"Accepted a graph without a visible {part} in {theme}")


def check_occurrences(run):
    def inspect(data, offsets, gap=1):
        report = json.loads(run(data, "inspect").decode(), object_pairs_hook=member_pairs)
        assert report["schema"] == "glide/1" and report["ok"] is True and report["scene"] == "base"
        result = report["panels"], run(data, "inspect", "--text")
        verify(data, offsets, gap, *result)
        return result

    authored_heading(run)
    prefix = "glide 1\r\n# Café\r\n".encode()
    inspect(prefix + b"a -> b\r\na -> b", [20, 28])
    walk = prefix + b"a -> b -> a -> b"
    inspect(walk, [20, 25, 30])
    loops = "glide 1\r\n# é🪶\r\na->a->a".encode()
    panels, _ = inspect(loops, [20, 23], 0)
    utf16_alias(loops, panels[0]["edges"])

    # A comment and a blank line change places. No token moves and the graph stays the same.
    original = "glide 1\n# Café\na->b\n#\na->b\n \na->b".encode()
    swapped = "glide 1\n# Café\na->b\n \na->b\n#\na->b".encode()
    assert inspect(original, [17, 24, 31], 0) == inspect(swapped, [17, 24, 31], 0)

    crlf = walk + b"\r\n# a -> b\r\na -> b\r\na -> a\r\n\r\na -> b -> c\r\n\r\na -> b\r\na -> b"
    bom = b"\xef\xbb\xbf" + crlf.replace(b"\r\n", b"\n")
    offsets = [20, 25, 30, 48, 56, 66, 71, 81, 89]
    substitutions(crlf, offsets, *inspect(crlf, offsets))
    inspect(bom, [21, 26, 31, 47, 54, 62, 67, 75, 82])
    single, parallel = b"glide 1\na -> b -> c", b"glide 1\na -> b\na -> b"
    inspect(single, [10, 15])
    inspect(parallel, [10, 17])
    hashes = []
    for theme in ("light", "dark"):
        flags = ("--width", "960", "--theme", theme)
        svg = run(crlf, "render", *flags)
        assert svg == run(bom, "render", *flags), "graph changed with source encoding"
        visible_links(svg, theme, ["ab", "ba", "ab", "ab", "aa", "ab", "bc", "ab", "ab"], rows)
        visible_links(run(single, "render", *flags), theme, ["ab", "bc"], chain)
        visible_links(run(parallel, "render", *flags), theme, ["ab", "ab"], rows)
        print(f"Rejected three invisible shafts, three invisible arrowheads, six moved graphs and fifteen covered graphs in {theme}.")
        hashes.append(f"{theme}_svg={sha256(svg).hexdigest()}")
    print("Checked nine graph sources, a caption imitation, UTF-16 alias and both SVG layouts.", *hashes)
