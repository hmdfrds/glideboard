"""Measure arrowheads in native prints independently of the reported wing positions."""
import math
from copy import copy

from check_art_svg import colour, luminance
from check_print_view import Probe, close, rgb
from check_rows_view import rgb_rows


def wings(a, b):
    """Polar construction for the three-unit strokes in the two illustrations."""
    angle = math.atan2(b[1] - a[1], b[0] - a[0])
    run = math.hypot(12, 6)
    for side in (1, -1):
        theta = angle + side * math.atan2(6, 12)
        yield b[0] - run * math.cos(theta), b[1] - run * math.sin(theta)


def painted(p, x, y, ink):
    # Allow one pixel for the estimated page edge and antialiasing at 320 px.
    u, v = int(p.left + x * p.k), int(p.top + y * p.k)
    return any(close(p.pixel(u + i, v + j), ink, 42) for i in (-1, 0, 1) for j in (-1, 0, 1))


def wing_ink(p, a, b, ink, match=all):
    # Near each end and along the wing, clear of the shaft.
    return tuple(match((painted(p, x, y, ink), painted(p, (3*x + b[0])/4, (3*y + b[1])/4, ink)))
                 for x, y in wings(a, b))


def objects(tile, frame, expected, theme):
    """Look inside all four pictures. Arrows and labels alone cannot pass."""
    if "draw" in expected:
        y = expected["draw"][0][1][1]
        probes = [("warp.yarn", 50, 40), ("shuttle.weft", 50, 154),
                  ("loom.beam", 168, y - 33), ("cloth.fabric", 269, 110)]
    else:
        probes = [("roof.wall", 42, 85), ("awning.stripeA", 221, 66),
                  ("tank.pool", 113, 202), ("bed.box", 273, 210)]
    marks = {m["path"]: m for m in frame["marks"]}
    for path, x, y in probes:
        ink = colour(marks[path]["ink"], theme)
        assert painted(tile, x, y, rgb(ink)), (path, theme, x, y, ink)


def check_arrows(photo, frame, expected, width, theme):
    w, h = frame["width"], frame["height"]
    k = min((width - 48) / w, 540 / h)
    ground = colour(frame["ground"], theme)
    tile = Probe(list(rgb_rows(photo)), (width - w * k) / 2, k, w, h, rgb(ground))
    for mark in frame["marks"]:
        paint = colour(mark["ink"], theme)
        if mark["kind"] == "text":
            x, y = (mark["at"][d] + mark["offset"][d] for d in "xy")
            count = tile.ink_count((x - 20, y - 14), (x + 20, y), rgb(paint))
            assert count > 4, (mark["text"], width, theme, x, y, count, paint)
        if mark["kind"] != "arrow":
            continue
        name = mark["path"]
        (_, a), (_, b) = expected[name]
        low, high = sorted([luminance(ground), luminance(paint)])
        assert (high + .05) / (low + .05) >= 4.5
        midpoint = tuple((x + y) / 2 for x, y in zip(a, b))
        assert painted(tile, *midpoint, rgb(paint)), (name, width, theme, "shaft")
        mask = wing_ink(tile, a, b, rgb(paint))
        assert all(mask), (name, width, theme, mask)
    return tile


def native(photo, frame, expected, width, theme):
    tile = check_arrows(photo, frame, expected, width, theme)
    objects(tile, frame, expected, theme)
    return tile


def one_old_wing(before, after, tip, wing):
    """Copy the outer half of one real wing, clear of the shaft and its sibling."""
    assert before.k == after.k and before.left == after.left
    stale = copy(after)
    stale.rows = after.rows.copy()
    shift = round(before.top - after.top)
    radius = math.ceil(1.5 * after.k)
    for step in range(11):
        x, y = (w + (t - w) * step / 20 for t, w in zip(tip, wing))
        u, v = int(after.left + after.k * x), int(after.top + after.k * y)
        left, right = 3 * (u - radius), 3 * (u + radius + 1)
        for j in range(v - radius, v + radius + 1):
            row = stale.rows[j]
            stale.rows[j] = row[:left] + before.rows[j + shift][left:right] + row[right:]
    return stale


def moved_head(before, after, link, ink):
    # Only the deliberately reversed feed and water links have known clear
    # space at both ends. At the tail even one old sample must disappear.
    (_, a), (_, b) = link

    def correct(p, start, end):
        return all(wing_ink(p, start, end, ink)) and not any(wing_ink(p, end, start, ink, any))

    assert correct(before, a, b) and correct(after, b, a)
    for i, wing in enumerate(wings(a, b)):
        stale = one_old_wing(before, after, b, wing)
        assert all(wing_ink(stale, b, a, ink))
        assert wing_ink(stale, a, b, ink) == (i == 0, i == 1)
        assert not correct(stale, b, a), ("accepted old wing", i)


def cloth_controls(first, second, link, ink, paper):
    """Keep the second caption, tip and shaft midpoint. Change only the head area."""
    (_, a), (_, b) = link
    assert first.k == second.k and first.left == second.left
    k = second.k
    stale = copy(second)
    stale.rows = second.rows.copy()
    left, right = (3 * round(second.left + x*k) for x in (237, 258))
    shift = round(first.top - second.top)
    for y in range(round(second.top + 92*k), round(second.top + 120*k)):
        row = second.rows[y]
        stale.rows[y] = row[:left] + first.rows[y + shift][left:right] + row[right:]
    assert stale.rows != second.rows and stale.at(231, 112) == second.at(231, 112)
    # The old shaft can meet the new left wing. The new right wing is clear.
    assert not wing_ink(stale, a, b, ink)[1], "accepted the station 1 head"

    for i, (x, y) in enumerate(wings(a, b)):
        covered = copy(second)
        covered.rows = second.rows.copy()
        u, v = int(second.left + k*x), int(second.top + k*y)
        radius = math.ceil(2*k)
        l, r = 3 * (u - radius), 3 * (u + radius + 1)
        for j in range(v - radius, v + radius + 1):
            row = second.rows[j]
            covered.rows[j] = row[:l] + bytes(paper) * (2*radius + 1) + row[r:]
        assert covered.at(*b) == second.at(*b)
        assert wing_ink(covered, a, b, ink) == (i != 0, i != 1), ("obscured wing", i)
