"""Measure sign ink against the coloured disk in a 3-by-11 RGBA proof."""
from collections import Counter
from itertools import groupby


def _linear(c):
    s = c / 255
    return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4


def _bounds(points):
    xs, ys = zip(*points)
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


def _centre(points):
    left, top, right, bottom = _bounds(points)
    return (left + right) / 2, (top + bottom) / 2


def _cell(rows, scale, ix, row):
    if not __debug__:
        raise RuntimeError("Enable Python assertions for the sign proof.")
    if scale not in (1, 2) or not 0 <= ix < 11 or not 0 <= row < 3:
        raise ValueError("Expected scale 1 or 2, column 0–10 and row 0–2.")
    size = 36 * scale
    label = (scale, ix, row)
    assert len(rows) == 3 * size and all(len(line) == 11 * size * 4 for line in rows), (label, "cropped sheet")
    page = bytes(rows[0][:4])
    assert page[3] == 255 and page[0] == page[1] == page[2], (label, "page", page)
    pixels = {}
    for y in range(size):
        line = rows[row * size + y]
        for x in range(size):
            start = 4 * (ix * size + x)
            colour = bytes(line[start:start + 4])
            assert colour[3] == 255, (label, "transparent pixel", x, y)
            pixels[x, y] = colour

    # The most frequent coloured pixel is the flat interior, even with
    # antialiasing at the rim. Identify the role independently of the mark.
    colours = Counter(p for p in pixels.values() if max(p[:3]) - min(p[:3]) > 20)
    assert colours, (label, "no disk")
    fill = colours.most_common(1)[0][0]
    r, g, b, _ = fill
    roles = (g > max(r, b) + 20, r > max(g, b) + 20 and g < b + 10,
             min(r, g) > b + 20 and r + 10 >= g)
    assert roles[row], (label, "unexpected disk colour", fill)

    # Use the channel with the strongest separation. Measure the half-
    # coverage contour in linear light, including both light and dark ink.
    channel = max(range(3), key=lambda i: abs(fill[i] - page[i]))
    base = _linear(page[channel])
    delta = _linear(fill[channel]) - base
    on_disk = {p for p in set(pixels.values()) if (_linear(p[channel]) - base) / delta >= 0.5}
    disk, ink = set(), set()
    for y in range(size):
        xs = [x for x in range(size) if pixels[x, y] in on_disk]
        if not xs:
            continue
        # On a solid disk, gaps between the two visible edges are ink.
        for x in range(xs[0], xs[-1] + 1):
            disk.add((x, y))
            if pixels[x, y] not in on_disk:
                ink.add((x, y))
    assert ink, (label, "missing sign")
    return disk, ink, fill


def _offset(disk, ink):
    x, y = _centre(disk)
    u, v = _centre(ink)
    return u - x, v - y


def measure(rows, scale, ix, row):
    """Return signed ink displacement from the disk in physical pixels."""
    disk, ink, _ = _cell(rows, scale, ix, row)
    return _offset(disk, ink)


def _shape(ink, diameter, label):
    left, top, right, bottom = _bounds(ink)
    width = right - left
    assert 0.25 * diameter <= width <= 0.65 * diameter, (label, "sign width", width)
    # Each occupied scanline should have one centred, continuous run.
    runs = []
    for y in range(top, bottom):
        xs = [x for x in range(left, right) if (x, y) in ink]
        if xs:
            assert xs[-1] - xs[0] + 1 == len(xs), (label, "split stroke", y)
            assert abs(xs[0] + xs[-1] + 1 - left - right) <= 1, (label, "crooked stroke", y)
        runs.append(len(xs))
    bands = [list(group) for present, group in groupby(runs, bool) if present]
    row = label[2]
    assert len(bands) == (2 if row == 2 else 1), (label, "separate signs", runs)
    if row != 1:
        # A plus needs a stem on both sides of a single crossbar.
        broad = [n * 3 >= width * 2 for n in bands[0]]
        assert [k for k, _ in groupby(broad)] == [False, True, False], (label, "plus", runs)
        assert abs(broad.index(True) - broad[::-1].index(True)) <= 1, (label, "uneven arms", runs)
        for wide in (False, True):
            widths = [n for n, w in zip(bands[0], broad) if w == wide]
            assert max(widths) - min(widths) <= 1, (label, "tapered plus", runs)
    if row != 0:
        bar = bands[-1]
        assert len(bar) * 2 <= width and min(bar) * 3 >= width * 2, (label, "minus", runs)
        assert max(bar) - min(bar) <= 1, (label, "tapered minus", runs)


def check(rows, scale):
    """Require every expected disk and sign, including the lower bar of ±."""
    for row in range(3):
        for ix in range(11):
            label = (scale, ix, row)
            disk, ink, _ = _cell(rows, scale, ix, row)
            diameter = (12 + ix) * scale
            # The page-coloured rim is one logical unit inside the disk.
            # Check the full silhouette, not just the surviving centre.
            radius = diameter / 2 - scale
            centre = 18 * scale
            for y in range(36 * scale):
                for x in range(36 * scale):
                    d2 = (x + 0.5 - centre) ** 2 + (y + 0.5 - centre) ** 2
                    if (x, y) in disk:
                        assert d2 <= (radius + 0.75) ** 2, (label, "outside disk", x, y)
                    else:
                        assert d2 >= (radius - 0.75) ** 2, (label, "cut disk", x, y)
            dx, dy = _offset(disk, ink)
            assert abs(dx) <= 0.5 and abs(dy) <= 0.5, (label, "off centre", dx, dy)
            _shape(ink, diameter, label)
            # The new bars are solid rectangles. Their position alone
            # cannot tell a mid-grey sign from the page colour.
            page = rows[0][:4]
            for x, y in ink:
                start = 4 * (ix * 36 * scale + x)
                assert rows[row * 36 * scale + y][start:start + 4] == page, (label, "sign colour")


def greyed(rows, scale, ix, row):
    """Keep the same contour but substitute the wrong ink in a copy."""
    _, ink, _ = _cell(rows, scale, ix, row)
    colour = 145 if rows[0][0] == 28 else 237
    copy = [bytearray(line) for line in rows]
    for x, y in ink:
        start = 4 * (ix * 36 * scale + x)
        copy[row * 36 * scale + y][start:start + 4] = bytes((colour, colour, colour, 255))
    return copy


def shifted(rows, scale, ix=10, row=0, dx=2, dy=0):
    """Copy the sheet and move one sign, keeping its disk fixed. Units are pixels."""
    disk, ink, fill = _cell(rows, scale, ix, row)
    if not all((x + dx, y + dy) in disk for x, y in ink):
        raise ValueError("The shifted sign would cross the disk edge.")
    copy = [bytearray(line) for line in rows]
    left, top = ix * 36 * scale, row * 36 * scale
    for x, y in ink:
        start = 4 * (left + x)
        copy[top + y][start:start + 4] = fill
    for x, y in ink:
        start = 4 * (left + x)
        dest = start + 4 * dx
        copy[top + y + dy][dest:dest + 4] = rows[top + y][start:start + 4]
    return copy
