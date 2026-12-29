"""Trace repeated arrows through the two CLI readings and the exported panels."""

from copy import deepcopy
from hashlib import sha256
import json

from check_svg import NS, ROLES, page


def member_pairs(pairs):
    obj = dict(pairs)
    assert len(obj) == len(pairs), "duplicate JSON member"
    if "start" in obj:
        assert all(type(n) is int for n in obj.values()), "integer byte positions"
    return obj


def verify(data, groups, gap, panels, text):
    """Each group lists hand-counted arrow offsets. These fixtures use one-letter names."""
    def span(start, end):
        return dict(start=start, end=end, line=1 + data.count(b"\n", 0, start),
                    column=start - data.rfind(b"\n", 0, start))

    lines = ["Scene  base"]
    assert len(panels) == len(groups)
    for number, (panel, offsets) in enumerate(zip(panels, groups), 1):
        lines.append(f"Graph · panel {number}")
        assert panel["kind"] == "chain"
        assert len(panel["edges"]) == len(offsets), "panel membership"
        assert panel["span"] == span(offsets[0] - gap - 1, offsets[-1] + 3 + gap)
        first = {}
        for edge, arrow in zip(panel["edges"], offsets):
            left, right = arrow - gap - 1, arrow + 2 + gap
            a, b = data[left:left + 1].decode(), data[right:right + 1].decode()
            assert data[arrow:arrow + 2] == b"->" and a.isalpha() and b.isalpha()
            source, token, target = span(left, left + 1), span(arrow, arrow + 2), span(right, right + 1)
            assert edge == {"from": a, "to": b, "from_span": source, "arrow_span": token,
                            "to_span": target}, "edge occurrence"
            first.setdefault(a, source)
            first.setdefault(b, target)
            lines.append(f"{a} → {b}  ·  line {token['line']}  ·  from [{left},{left + 1})  "
                         f"arrow [{arrow},{arrow + 2})  to [{right},{right + 1})")
        assert panel["nodes"] == [dict(name=k, span=s) for k, s in first.items()], "first mention"
    assert text == ("\n".join(lines) + "\n").encode(), "text reading"


def reject(reason, *args):
    try:
        verify(*args)
    except AssertionError as error:
        assert error.args == (reason,), error
    else:
        raise AssertionError(f"Accepted an incorrect {reason}")


def substitutions(data, groups, panels, text):
    # Try equal spellings in another role, panel or comment, then wrong positions and names.
    edges = panels[0]["edges"]
    for key, wrong in (("from_span", edges[2]["from_span"]), ("to_span", edges[2]["to_span"]),
                       ("arrow_span", panels[1]["edges"][0]["arrow_span"]),
                       ("arrow_span", dict(start=40, end=42, line=4, column=5)),
                       ("arrow_span", dict(start=21, end=23, line=3, column=4)),
                       ("arrow_span", dict(edges[0]["arrow_span"], column=4)), ("to", "a")):
        altered = deepcopy(panels)
        altered[0]["edges"][0][key] = wrong
        reject("edge occurrence", data, groups, 1, altered, text)
    altered = deepcopy(panels)
    edge = altered[0]["edges"][0]
    edge["arrow"] = edge.pop("arrow_span")
    reject("edge occurrence", data, groups, 1, altered, text)
    altered = deepcopy(panels)
    altered[0]["nodes"][1]["span"] = edges[2]["to_span"]
    reject("first mention", data, groups, 1, altered, text)
    reject("text reading", data, groups, 1, panels, text.replace(b"to [23,24)", b"to [33,34)", 1))
    lines = text.splitlines(keepends=True)
    lines[2], lines[4] = lines[4], lines[2]
    reject("text reading", data, groups, 1, panels, b"".join(lines))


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
    graph = b"glide 1\n  a->b"
    notes = f'glide 1\n# a->b\nsay "{heading}"\nsay "{link}"'.encode()
    assert graph[10:14] == notes[10:14] == b"a->b"
    genuine = run(graph, "inspect", "--text").decode()
    assert genuine == f"Scene  base\n{heading}\n{link}\n"
    panels = json.loads(run(notes, "inspect"))["panels"]
    assert [p["kind"] for p in panels] == ["caption", "caption"]
    assert [p["text"] for p in panels] == [heading, link]
    # A plain concatenation of the authored lines used to imitate the real report.
    assert "Scene  base\n" + "".join(p["text"] + "\n" for p in panels) == genuine
    labelled = run(notes, "inspect", "--text").decode()
    assert labelled == f"Scene  base\nCaption · panel 1  {heading}\nCaption · panel 2  {link}\n"
    assert labelled != genuine


def drawing(root, theme):
    teal = ROLES[theme][2]
    # The last panel needs separate rows solely because of the duplicate.
    rows, chain, parallel = root.findall(f"{NS}g/{NS}g")
    assert [t.text for t in root.findall(NS + "text")][2:] == [f"Graph · panel {i}" for i in (1, 2, 3)]
    row_tips = [(472, 24 + 52 * i) for i in range(5)]
    description = "Scene base "
    for number, (group, labels, words, tips) in enumerate((
        (rows, "abbaababaa", "a to b. b to a. a to b. a to b. a to a. ", row_tips),
        (chain, "abc", "a to b. b to c. ", [(406, 26), (550, 26)]),
        (parallel, "abab", "a to b. a to b. ", row_tips[:2]),
    ), 1):
        description += f"Graph · panel {number} " + words
        assert group.findtext(NS + "desc") == words
        assert [t.text for t in group.findall(NS + "text")] == list(labels)
        paths = group.findall(NS + "path")
        assert len(paths) == 2 * len(tips)
        length = 44 if group is chain else 32
        for (x, y), shaft, head in zip(tips, paths[::2], paths[1::2]):
            line = f"M{x - length} {y}H{x - 7}"
            tip = f"M{x} {y}l-9 -5v10Z"
            assert shaft.attrib == {"d": line, "fill": "none", "stroke": teal, "stroke-width": "2"}, "shaft"
            assert head.attrib == {"d": tip, "fill": teal}, "head"
    assert root.findtext(NS + "desc") == description


def visible_links(svg, theme):
    root = page(svg, 960, theme)
    drawing(root, theme)
    # Keep coordinates, labels and descriptions intact. A valid palette permits 'none'.
    for panel in range(3):
        for index, attribute, part in ((0, "stroke", "shaft"), (1, "fill", "head")):
            changed = deepcopy(root)
            group = changed.findall(f"{NS}g/{NS}g")[panel]
            group.findall(NS + "path")[index].set(attribute, "none")
            try:
                drawing(changed, theme)
            except AssertionError as error:
                assert error.args == (part,), error
            else:
                raise AssertionError(f"Accepted an invisible {part} in panel {panel + 1}")
    print(f"Rejected three invisible shafts and three invisible arrowheads in {theme}.")


def check_occurrences(run):
    def inspect(data, groups, gap=1):
        report = json.loads(run(data, "inspect").decode(), object_pairs_hook=member_pairs)
        assert report["schema"] == "glide/1" and report["ok"] is True and report["scene"] == "base"
        result = report["panels"], run(data, "inspect", "--text")
        verify(data, groups, gap, *result)
        return result

    authored_heading(run)
    prefix = "glide 1\r\n# Café\r\n".encode()
    inspect(prefix + b"a -> b\r\na -> b", [[20, 28]])
    chain = prefix + b"a -> b -> a -> b"
    inspect(chain, [[20, 25, 30]])
    loops = "glide 1\r\n# é🪶\r\na->a->a".encode()
    panels, _ = inspect(loops, [[20, 23]], 0)
    utf16_alias(loops, panels[0]["edges"])

    original = "glide 1\n# Café\na->b\n#\na->b\n \na->b".encode()
    swapped = "glide 1\n# Café\na->b\n \na->b\n#\na->b".encode()
    prior = inspect(original, [[17, 24], [31]], 0)
    current, _ = inspect(swapped, [[17], [24, 31]], 0)
    reject("panel membership", swapped, [[17], [24, 31]], 0, *prior)
    reject("text reading", swapped, [[17], [24, 31]], 0, current, prior[1])

    crlf = chain + b"\r\n# a -> b\r\na -> b\r\na -> a\r\n\r\na -> b -> c\r\n\r\na -> b\r\na -> b"
    bom = b"\xef\xbb\xbf" + crlf.replace(b"\r\n", b"\n")
    groups = [[20, 25, 30, 48, 56], [66, 71], [81, 89]]
    substitutions(crlf, groups, *inspect(crlf, groups))
    inspect(bom, [[21, 26, 31, 47, 54], [62, 67], [75, 82]])
    hashes = []
    for theme in ("light", "dark"):
        flags = ("--width", "960", "--theme", theme)
        svg = run(crlf, "render", *flags)
        assert svg == run(bom, "render", *flags), "graph changed with source encoding"
        visible_links(svg, theme)
        hashes.append(f"{theme}_svg={sha256(svg).hexdigest()}")
    print("Checked seven graph sources, a caption imitation, UTF-16 alias, panel ownership and both SVG layouts.", *hashes)
