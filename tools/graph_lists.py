"""Check the picture of a graph with groups, words or named links: a list of things and a list of links (#182). Standard library only."""

import re

from static_svg import NS

PAD = 8


def _box(rect):
    return tuple(float(rect.get(k)) for k in ("x", "y", "width", "height"))


def _parts(item, role):
    return [g for g in item.findall(NS + "g") if g.get("role") == role]


def _rows(part, room, at, middle):
    """The rows of one part stand in their own room and column, words in 15 and below them a path in 12. Returns the words and the path."""
    x, y, width, height = room
    assert x < at < x + width
    texts = part.findall(NS + "text")
    sizes = [int(t.get("font-size")) for t in texts]
    assert sizes == sorted(sizes, reverse=True) and set(sizes) <= {15, 12}, "a path above words"
    last = y
    for text, size in zip(texts, sizes):
        line = float(text.get("y"))
        assert last <= line - size and line + size / 4 <= y + height, ("a row outside of its room or on another one", text.text)
        assert float(text.get("x")) == at and (text.get("text-anchor") == "middle") == middle, ("another column", text.text)
        last = line + size / 4
    return tuple("".join(t.text for t, s in zip(texts, sizes) if s == size) for size in (15, 12))


def _named(words, path):
    return ", ".join(filter(None, (words, path)))


def _things(holder, room):
    """The things of one list, one below the other inside of `room`. Returns path, words and the things in it, for each."""
    found = []
    left, low, width, height = room
    for item in _parts(holder, "listitem"):
        ((x, y, w, h),) = map(_box, item.findall(NS + "rect"))
        assert left < x and low < y and x + w < left + width and y + h < room[1] + height, "a box outside of its group"
        low = y + h
        inner = _parts(item, "list")
        top = min((_box(rect)[1] for held in inner for rect in held.iter(NS + "rect")), default=y + h)
        (part,) = _parts(item, "img")
        words, path = _rows(part, (x, y, w, top - y), x + PAD, False)
        path, _, kind = path.partition(" \N{MIDDLE DOT} ")
        assert path == item.get("data-path")
        # Things in it show a group. Without them it says what it is.
        assert not (inner and kind)
        more = {"": ", a group" if inner else "", "group": ", a group", "empty group": ", an empty group"}[kind]
        assert part.get("aria-label") == _named(words, path) + more, part.get("aria-label")
        assert [g.get("aria-label") for g in inner] == ["In " + _named(words, path)] * len(inner)
        found.append((path, words, _things(inner[0], (x, top - 1, w, y + h - top + 1)) if inner else []))
    return found


def _link(item, wide):
    """One link: start, label and end, each in its place, and an arrow from the first box to the second."""
    first, second = map(_box, item.findall(NS + "rect"))
    parts = _parts(item, "img")
    label = parts[1:-1]
    assert len(parts) == 2 + len(label) and len(label) <= 1
    ends = [_rows(part, box, box[0] + box[2] // 2, True) for part, box in ((parts[0], first), (parts[-1], second))]
    x, y, width, height = first
    line, head = (p.get("d") for p in item.findall(NS + "path"))
    start, start_y, way, stop = re.fullmatch(r"M(\d+) (\d+)([HV])(\d+)", line).groups()
    tip, tip_y, shape = re.fullmatch(r"M(\d+) (\d+)(l.*)", head).groups()
    start, start_y, stop, tip, tip_y = map(float, (start, start_y, stop, tip, tip_y))
    if wide:
        assert second == (x + 2 * width, y, width, height)
        between, at = (x + width, y, width, height), x + width + width // 2
        assert (way, shape) == ("H", "l-9 -5v10Z") and start_y == tip_y and y < tip_y < y + height
        assert 0 < start - x - width < 8 and start < stop and 0 < tip - stop < 9 and 0 < second[0] - tip < 8, "an arrow with a gap"
    else:
        assert second[0] == x and second[2] == width and second[1] > y + height
        between, at = (x + 32, y + height, width - 32, second[1] - y - height), x + 40
        assert (way, shape) == ("V", "l-5 -9h10Z") and start == tip == x + 24
        assert 0 < start_y - y - height < 8 and start_y < stop and 0 < tip_y - stop < 9 and 0 < second[1] - tip_y < 8, "an arrow with a gap"
    names = ["from " + _named(*ends[0]), "to " + _named(*ends[1])]
    told = [_rows(part, between, at, wide) for part in label]
    for words, path in told:
        place = path if path.startswith("in ") else path and "named " + path
        names.insert(1, _named(place, words and "words " + words))
    assert [part.get("aria-label") for part in parts] == names
    assert [ends[0][1], ends[1][1]] == [item.get("data-from"), item.get("data-to")]
    words, path = told[0] if told else ("", "")
    assert item.get("data-path") == (path if path and not path.startswith("in ") else None)
    low = min(y, second[1])
    return (ends[0], (words, path), ends[1]), low, second[1] + second[3]


def _heading(svg, holder, words, low):
    """The line above a list, clear of what ends at `low`. Returns where the list may begin."""
    line = svg[list(svg).index(holder) - 1]
    assert line.tag == NS + "text" and line.text == words, line.text
    assert low <= float(line.get("y")) - int(line.get("font-size")), "a heading on a box"
    return float(line.get("y"))


def graph_lists(svg, things, links):
    """`things` holds (path, words, things in it), and `links` (start, label, end) with words and path each. Both are written by hand, in the order
    of the page. A screen reader hears what is seen, and nothing leaves its own place."""
    assert svg.get("role") == "graphics-document document"
    width, height = (float(svg.get(k)) for k in ("width", "height"))
    lists = _parts(svg, "list")
    assert [g.get("aria-label") for g in lists] == ["Things", "Links"][: 1 + bool(links)]
    # Words in one colour, paths in another.
    inks = {(row.get("font-size"), row.get("fill")) for row in svg.iter(NS + "text") if row.get("aria-hidden")}
    assert len(inks) == len({size for size, _ in inks}) == len({fill for _, fill in inks}) == 2, inks
    count = sum(1 for item in lists[0].iter(NS + "g") if item.get("role") == "listitem")
    low = _heading(svg, lists[0], f"{count} thing" + "s" * (count != 1), 0)
    assert _things(lists[0], (0, low, width, height - low)) == things
    if not links:
        return
    low = max(y + h for _, y, _, h in map(_box, lists[0].iter(NS + "rect")))
    low = _heading(svg, lists[1], f"{len(links)} link" + "s" * (len(links) != 1), low)
    found = []
    for item in _parts(lists[1], "listitem"):
        link, top, bottom = _link(item, width >= 720)
        assert low < top and bottom < height, "links on each other"
        low = bottom
        found.append(link)
    assert found == links
    # Below each other a line divides the links.
    assert len(lists[1].findall(NS + "path")) == (len(links) - 1 if width < 720 else 0)
