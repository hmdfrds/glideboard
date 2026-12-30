"""Check the SVG export of a board through the built program (#111, docs/board-svg.md).

Each rule of `audit` is also run on a page that breaks it, so a rule that catches
nothing fails here. Pixels are not compared. That needs a browser and is a step in the guide.
"""

from pathlib import Path
from math import isfinite
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

if not __debug__:
    raise SystemExit("This check requires Python assertions. Remove -O and PYTHONOPTIMIZE.")

ROOT = Path(__file__).resolve().parents[1]
BOARDS = ROOT / "examples" / "boards"
SVG = "{http://www.w3.org/2000/svg}"
SPACE = "{http://www.w3.org/XML/1998/namespace}space"
# The whole vocabulary of cmd/boardsvg/svg.blood. Anything else is refused, so a script,
# an address, an event handler or a style sheet needs no rule of its own.
ALLOWED = {
    "svg": {"width", "height", "viewBox", "role", "aria-labelledby", "aria-describedby", "font-family"},
    "title": {"id"}, "desc": {"id"}, "g": {"id"},
    "rect": {"x", "y", "width", "height", "rx", "fill", "stroke", "stroke-width"},
    "path": {"d", "fill", "stroke", "stroke-width", "stroke-dasharray", "stroke-dashoffset", "stroke-linecap", "pathLength"},
    "text": {"x", "y", "font-size", "font-weight", "font-family", "text-anchor", "textLength", "fill", SPACE},
}
SANS = "Segoe UI Variable Text, Segoe UI, Arial, sans-serif"
MONO = "Cascadia Mono, Consolas, monospace"
PINNED = ("seed: Seed {{ left: 0; top: 40 }}\ntray: Tray {{ left: 260; top: 40 }}\n"
          "leaf: Leaf {{ left: 540; top: 40 }}\n{}: plant\ntray -> leaf: grow\n")


def run(program, *arguments, data=b""):
    return subprocess.run([program, *arguments], input=data, capture_output=True, timeout=60)


def export(program, *arguments, data=b""):
    done = run(program, *arguments, data=data)
    assert done.returncode == 0, (arguments, done.returncode, done.stderr[:400])
    return done.stdout.decode("utf-8"), done.stderr.decode("utf-8")


def refused(program, status, words, *arguments, data=b""):
    """A refusal says why and writes no part of a picture."""
    done = run(program, *arguments, data=data)
    assert done.returncode == status and not done.stdout, (arguments, done.returncode, done.stdout[:80])
    assert words in done.stderr.decode("utf-8"), (words, done.stderr[:400])


def layer(page, name):
    found = [g for g in page.findall(SVG + "g") if g.get("id") == name]
    assert len(found) == 1, ("layer", name)
    return found[0]


def audit(text):
    """The rules for every page. Returns its root."""
    assert not re.search(r"<[!?]", text), "a declaration, comment or instruction"
    page = ET.fromstring(text)
    assert page.tag == SVG + "svg"
    ids = [e.get("id") for e in page.iter() if e.get("id") is not None]
    assert len(ids) == len(set(ids)), "an id is used twice"
    for e in page.iter():
        name = e.tag.removeprefix(SVG)
        assert name in ALLOWED and e.tag.startswith(SVG), ("element", e.tag)
        assert not set(e.attrib) - ALLOWED[name], ("attribute", name, e.attrib)
        if e is page:
            assert e.get("font-family") == SANS, "board font"
        elif e.tag == SVG + "text":
            assert e.get("font-family") in (None, MONO), "text font"
            assert re.fullmatch(r"#[0-9a-f]{6}", e.get("fill", "")), "missing text ink"
        for key in ("fill", "stroke"):
            assert re.fullmatch(r"none|#[0-9a-f]{6}", e.get(key, "none")), ("colour", e.get(key))
    wide, high = float(page.get("width")), float(page.get("height"))
    assert page.get("viewBox") == f"0 0 {page.get('width')} {page.get('height')}" and wide > 0 and high > 0
    assert page.get("role") == "img" and page.get("aria-labelledby") == "title" and page.get("aria-describedby") == "desc"
    assert page[0].tag == SVG + "title" and page[0].text and page[1].tag == SVG + "desc" and page[1].text
    assert page[0].get("id") == page.get("aria-labelledby") and page[1].get("id") == page.get("aria-describedby")
    assert [item.tag for item in page] == [SVG + tag for tag in ("title", "desc", "rect", "g", "g", "g", "g")], "paint order"
    paper = page[2]
    assert paper.get("width") == page.get("width") and paper.get("height") == page.get("height")
    assert paper.get("fill") != "none" and [g.get("id") for g in page[3:]] == ["groups", "arrows", "cards", "labels"]
    for node in page.iter():
        if node.tag not in (SVG + "svg", SVG + "g"):
            assert not list(node)
    for item in layer(page, "labels"):
        assert item.tag == SVG + "g" and [part.tag for part in item] == [SVG + "rect", SVG + "text"]
    for kind in ("groups", "cards"):
        parts = [node.tag for node in layer(page, kind)]
        assert parts == [SVG + "rect"] * parts.count(SVG + "rect") + [SVG + "text"] * parts.count(SVG + "text")
    for group in layer(page, "arrows"):
        assert group.tag == SVG + "g" and len(group) > 0
        assert group[0].get("fill") == "none" and group[0].get("pathLength") is None, "missing shaft"
        for index, part in enumerate(group):
            assert part.tag == SVG + "path"
            if part.get("fill") == "none":
                assert re.fullmatch(r"#[0-9a-f]{6}", part.get("stroke", "")), "invisible shaft"
                width = float(part.get("stroke-width", "0"))
                assert isfinite(width) and width > 0
                if index:
                    assert part.get("pathLength") == "1", "duplicate shaft"
                value = r"-?[0-9]+(?:\.[0-9]+)?"
                point = rf"{value} {value}"
                assert re.fullmatch(rf"M{point}(?:Q{point} {point})+", part.get("d", "")), "missing curve"
                continue
            assert re.fullmatch(r"#[0-9a-f]{6}", part.get("fill", "")), "invisible head"
            points = re.fullmatch(r"M([^ ]+) ([^L]+)L([^ ]+) ([^L]+)L([^ ]+) ([^Z]+)Z", part.get("d", ""))
            assert points, "head shape"
            coords = [float(v) for v in points.groups()]
            assert all(isfinite(v) for v in coords)
            x, y, a, b, c, d = coords
            # Two rounded coordinates per corner. The full triangle has area 48.
            assert abs(abs((a-x)*(d-y) - (c-x)*(b-y)) - 96) < 0.5, "collapsed or stretched head"
    for r in page.iter(SVG + "rect"):
        x, y, w, h = (float(r.get(k, "0")) for k in ("x", "y", "width", "height"))
        assert w > 0 and h > 0 and x >= 0 and y >= 0 and x + w <= wide + 0.01 and y + h <= high + 0.01, "a box over the edge"
    for t in page.iter(SVG + "text"):
        x, y, long = (float(t.get(k)) for k in ("x", "y", "textLength"))
        left = x - long * {"start": 0, "middle": 0.5, "end": 1}[t.get("text-anchor")]
        # A text may be one point wider than its room, as in the window.
        assert t.text and left >= -1 and left + long <= wide + 1 and 0 < y < high, ("text over the edge", t.text)
    return page


def sentences(page):
    return page[1].text.split("\n")


def arrows(page):
    return [g.get("id") for g in layer(page, "arrows")]


def words(page):
    return [t.text for t in page.iter(SVG + "text")]


def require_heads(page, expected):
    counts = [sum(node.get("fill") != "none" for node in group) for group in layer(page, "arrows")]
    assert counts == expected, ("arrowheads", counts, expected)


def controls(text):
    """Break one good page in every way that `audit` has to notice."""
    box = re.search(r'<rect x="[^"]*" y="[^"]*" width="', text).group()
    paper = re.search(r'<rect width="[^"]+" height="[^"]+" fill="#[a-f0-9]+"/>', text).group()
    bad_head = re.sub(r'M([^ "]+) ([^L"]+)L[^"]+Z"', r'M\1 \2L\1 \2L\1 \2Z"', text, count=1)
    missing = re.sub(r'(<g id="arrow-2">[^\n]*?)<path d="M[^"]+Z" fill="#[0-9a-f]{6}"/>', r'\1', text, count=1)
    assert missing != text and arrows(audit(missing)) == ["arrow-1", "arrow-2"]
    try:
        require_heads(audit(missing), [1, 1])
    except AssertionError as e:
        assert e.args[0][0] == "arrowheads"
    else:
        raise AssertionError("a missing second arrowhead passed")
    broken = {
        "missing board font": text.replace(f' font-family="{SANS}"', "", 1),
        "hidden word": re.sub(r'(<text [^>]*?)fill="#[0-9a-f]{6}"', r'\1fill="none"', text, count=1),
        "hidden by a label": text.replace("</text></g>", "</text>" + paper + "</g>", 1),
        "collapsed head": bad_head,
        "invisible second shaft": re.sub(r'(<g id="arrow-2"><path [^>]*?stroke=)"#[0-9a-f]{6}"',
                                         r'\1"none"', text, count=1),
        "missing second shaft": re.sub(r'(<g id="arrow-2">)<path [^>]+/>', r'\1', text, count=1),
        "missing second curve": re.sub(r'(<g id="arrow-2"><path d=)"[^"]+"', r'\1""', text, count=1),
        "occluded drawing": text.replace("</svg>", paper + "</svg>", 1),
        "unlinked title": text.replace('id="title"', 'id="other"', 1),
        "unlinked description": text.replace('id="desc"', 'id="other"', 1),
        "script": text.replace("</desc>", "</desc><script>1</script>", 1),
        "handler": text.replace(box, box.replace("<rect", '<rect onload="1"'), 1),
        "address": text.replace(box, box.replace("<rect", '<rect href="https://example.com"'), 1),
        "animation": text.replace("</svg>", "<animate/></svg>"),
        "remote paint": re.sub(r'fill="#[0-9a-f]{6}"', 'fill="url(https://example.com)"', text, count=1),
        "entity": "<!DOCTYPE svg>" + text,
        "twin id": text.replace('id="cards"', 'id="arrows"', 1),
        "no description": re.sub(r"<desc id=\"desc\">.*?</desc>", '<desc id="desc"></desc>', text, flags=re.S),
        "lost layer": re.sub(r'<g id="labels">.*</g>\n</svg>', "</svg>", text, flags=re.S),
        "box outside": text.replace(box, '<rect x="99999" y="0" width="', 1),
        "text outside": re.sub(r'<text x="[^"]*"', '<text x="99999"', text, count=1),
        "cut short": text[:-8],
    }
    for name, page in broken.items():
        assert page != text, ("control changed nothing", name)
        try:
            audit(page)
        except (AssertionError, ET.ParseError):
            continue
        raise AssertionError(f"The check does not notice: {name}")
    return len(broken) + 1


def nursery(program):
    path = str(BOARDS / "nursery.board")
    seen = []
    for theme in ("light", "dark"):
        text, notes = export(program, path, "--theme", theme)
        assert notes == "" and export(program, path, "--theme", theme)[0] == text, "not repeatable"
        page = audit(text)
        assert page[0].text == "Seed to shoot"
        assert sentences(page) == ["Box Seed.", "Box Nursery tray.", "Box First leaf.",
                                   "Arrow from \"Seed\" to \"Nursery tray\": plant.", "Arrow from \"Nursery tray\" to \"First leaf\": grow."]
        assert arrows(page) == ["arrow-1", "arrow-2"]
        require_heads(page, [1, 1])
        assert words(page) == ["Seed", "Nursery tray", "First leaf", "plant", "grow"]
        # The places written in the source, on the page at full size.
        cards = [r for r in layer(page, "cards").findall(SVG + "rect") if r.get("stroke")]
        assert len(cards) == 3
        x, y = ([float(r.get(k)) for r in cards] for k in ("x", "y"))
        assert abs(x[1] - x[0] - 260) < 0.02 and abs(x[2] - x[0] - 540) < 0.02 and max(y) - min(y) < 0.02
        seen.append((text, re.sub(r"#[0-9a-f]{6}", "#", text)))
    assert seen[0][0] != seen[1][0] and seen[0][1] == seen[1][1], "the theme may change colours only"
    later, _ = export(program, path, "--scene", "later")
    page = audit(later)
    assert page[0].text == "Seed to shoot · Later"
    assert "Box Young shoot." in sentences(page) and sentences(page)[-1] == "Arrow from \"First leaf\" to \"Young shoot\"."
    assert arrows(page) == ["arrow-1", "arrow-2", "arrow-3"]
    require_heads(page, [1, 1, 1])
    refused(program, 1, "Scenes: later", path, "--scene", "sooner")
    return seen[0][0]


def reversal(program):
    """Turn one arrow. Only its own line, its words and its sentence may change."""
    pages = [export(program, "-", data=PINNED.format(way).encode())[0] for way in ("seed -> tray", "tray -> seed")]
    for page in pages:
        audit(page)
    before, after = (page.splitlines() for page in pages)
    assert len(before) == len(after)
    changed = [(a, b) for a, b in zip(before, after) if a != b]
    for a, _ in changed:
        assert a.startswith(('<g id="arrow-1">', '<g id="label-1">')) or "Arrow from &quot;Seed&quot; to &quot;Tray&quot;: plant." in a, a
    assert any(a.startswith('<g id="arrow-1">') for a, _ in changed)
    assert any("Arrow from &quot;Tray&quot; to &quot;Seed&quot;: plant." in b for _, b in changed)
    # The head of an arrow is its last path, and the first point there is the tip.
    tips = []
    for page in pages:
        head = layer(ET.fromstring(page), "arrows")[0][-1].get("d")
        tips.append(float(re.match(r"M(\S+) ", head).group(1)))
    assert tips[0] > tips[1], "the head did not go to the other box"


def covered_tips(program):
    """At 140 the cards leave only 40 points. The label hides each direction."""
    for theme in ("light", "dark"):
        for edge, start, end in (("a -> b", "A", "B"), ("b -> a", "B", "A")):
            close = f"a: A {{ left: 0; top: 0 }}\nb: B {{ left: 140; top: 0 }}\n{edge}: warehouse\n"
            args = "-", "--theme", theme
            refused(program, 1, "Label 1 hides an arrowhead of arrow 1", *args, data=close.encode())
            text, errors = export(program, *args, data=close.replace("140", "260").encode())
            page = audit(text)
            assert not errors and f'Arrow from "{start}" to "{end}": warehouse.' in sentences(page)
            require_heads(page, [1])
            head = layer(page, "arrows")[0][-1].get("d")
            tip_x = float(re.match(r"M(\S+) ", head).group(1))
            back = layer(page, "labels")[0][0]
            left = float(back.get("x"))
            right = left + float(back.get("width"))
            assert (tip_x > right if end == "B" else tip_x < left), "wrong or hidden direction"


def repeated_name(program):
    """Repeated names grow much faster in XML than in the source."""
    note = "n: |md\n  ok\n|\nn.label: " + "&" * 4096 + "\n"
    lines = [f"n -> n: label{k}\n" for k in range(102)]
    text, notices = export(program, "-", data=(note + "".join(lines[:100])).encode())
    assert 4_000_000 < len(text.encode()) <= 4 * 1024 * 1024
    assert notices.count("Not drawn,") == 100
    refused(program, 1, "larger than 4 MiB", "-", data=(note + "".join(lines)).encode())


def market(program):
    path = str(BOARDS / "market.board")
    for theme in ("light", "dark"):
        text, notes = export(program, path, "--theme", theme)
        page = audit(text)
        assert notes == "", notes
        said = sentences(page)
        for want in ("Group Harbour.", "Box Fishing boat in Harbour.", "Group Market hall.", "Box Till in Market hall.",
                     "Table Stock: item text, crates int, landed date.", "Box Market keeper.",
                     "Arrow from \"Ice house\" to \"Scales\": cart.", "Arrow both ways between \"Stock\" and \"Market keeper\": check.",
                     "Line between \"rule\" and \"Market keeper\".", "Arrow from \"Market keeper\" to \"count\": runs."):
            assert want in said, (want, said)
        assert arrows(page) == [f"arrow-{k}" for k in range(1, 11)]
        require_heads(page, [1, 1, 1, 1, 1, 1, 1, 2, 0, 1])
        assert words(page).count("sell") == 2
        assert [g.get("id") for g in layer(page, "labels")] == [f"label-{k}" for k in (1, 2, 3, 4, 5, 6, 7, 8, 10)]
        shown = words(page)
        for want in ("Harbour", "Quay", "Market hall", "Bread stall", "Stock", "crates", "date", "Market keeper"):
            assert want in shown, want
        assert '"ice <now> & soon"' in "".join(shown), "code has to stay as it was written"


def omissions(program):
    source = b"a: Boat { icon: star; link: https://example.com/private }\nb: Quay\na -> b\nb -> b: again\n"
    text, notes = export(program, "-", data=source)
    said = sentences(audit(text))
    for want in ("The icon of Boat is not included.", "The link of Boat is not included.",
                 "Not drawn, because one end is the other or lies in it: Arrow from \"Quay\" to \"Quay\": again."):
        assert want in said and want in notes.splitlines(), want
    assert "example.com" not in text and arrows(ET.fromstring(text)) == ["arrow-1"]


def hostile(program):
    text, _ = export(program, "-", data=b'a: "<script>alert(1)</script> & more"\nb: "]]> &lt;"\na -> b\n')
    assert "<script>alert(1)</script> & more" in words(audit(text)) and "]]> &lt;" in words(ET.fromstring(text))
    assert "<script" not in text
    for way, reading in (("a -> c", "Arrow from \"[1] Till\" to \"[3] Till (a)\"."),
                         ("c -> a", "Arrow from \"[3] Till (a)\" to \"[1] Till\".")):
        page, _ = export(program, "-", data=("a: Till\nb: Till\nc: Till (a)\n" + way).encode())
        assert reading in sentences(audit(page))
    page, notes = export(program, "-", data="n: |md\n  Wait\n|\na: Wait…".encode())
    assert not notes and "Note n: Wait." in sentences(audit(page))
    table = b"t: Stock { shape: sql_table; crates: int }"
    assert "crates" in words(audit(export(program, "-", data=table)[0]))
    refused(program, 1, "match its box", "-", data=table + b"\nt.child: Receipt")
    for way, reading in (("a -> b", 'Arrow from "A" to "A to A".'), ("b -> a", 'Arrow from "A to A" to "A".')):
        svg, _ = export(program, "-", data=("a: A\nb: A to A\n" + way).encode())
        assert reading in sentences(audit(svg))
    page, _ = export(program, "-", data=b'c: |java\n  // comment\n  run();\n|')
    assert re.search(r"// comment\n[ \t]*run\(\);", audit(page)[1].text)
    bad = run(program, "-", data="a: { shape: bad\u202evalue }".encode())
    assert bad.returncode == 1 and not bad.stdout and b"control character" in bad.stderr
    assert "\u202e".encode() not in bad.stderr


def refusals(program):
    refused(program, 1, "Line 2:", "-", data=b"a: One\nb: {{{\n")
    refused(program, 1, "no boxes", "-", data=b"# nothing\n")
    refused(program, 1, "UTF-8", "-", data=b"a: \xff\n")
    refused(program, 1, "control character", "-", data="a: One\u202e two\n".encode())
    refused(program, 1, "separators", "-", data=b"a;" * 1025)
    refused(program, 3, "Expected a board", "-", data=b"#" * 65537)
    for axis in ("left", "top"):
        pin = f"a: One {{ {axis}: -9000 }}\nb: Two {{ left: 0; top: 0 }}"
        refused(program, 1, "too large", "-", data=pin.encode())
        audit(export(program, "-", data=pin.replace("-9000", "-100").encode())[0])
    refused(program, 2, "boardsvg FILE.board", "x.glide")
    refused(program, 2, "boardsvg FILE.board", "-", "--theme", "auto")
    with tempfile.TemporaryDirectory(prefix="board-svg-") as folder:
        refused(program, 3, "Expected a board", str(Path(folder) / "none.board"))
        path = Path(folder) / "two words.board"
        source = b"a: One\r\nb: Two\r\na -> b\r\n"
        path.write_bytes(source)
        from_file, _ = export(program, str(path))
        assert from_file == export(program, "-", data=source.replace(b"\r\n", b"\n"))[0], "line ends change the page"
        assert from_file == export(program, "-", data=b"\xef\xbb\xbf" + source)[0], "a byte order mark changes the page"
        refused(program, 1, "control character", "-", data=b"\xef\xbb\xbf" * 2 + source)
        assert path.read_bytes() == source and len(list(Path(folder).iterdir())) == 1, "the input was touched"


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: check_board_svg.py BOARDSVG")
    program = sys.argv[1]
    page = nursery(program)
    noticed = controls(page)
    reversal(program)
    covered_tips(program)
    repeated_name(program)
    market(program)
    omissions(program)
    hostile(program)
    refusals(program)
    print(f"PASS  Board SVG in both themes, one turned arrow, omissions, refusals and {noticed} broken pages")


if __name__ == "__main__":
    main()
