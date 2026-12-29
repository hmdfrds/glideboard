"""Sample the two fixed-ink accounts independently of the reported marks."""

from contextlib import contextmanager

from check_print_view import Probe, close, png_size, rgb, rgb_rows


SALT, TIDE, BRICK, NAVY = map(rgb, ("FFF9E7", "ABDFDE", "AF3620", "163346"))
MIDNIGHT, GLASS, IVORY, BLUE, BRASS = map(rgb, ("161F40", "071326", "FFF2CD", "63CDFF", "FFB94A"))


def _picture(png, width, w, h, paper):
    # Find the top again for every still. A longer reply can wrap onto another line.
    assert png_size(png)[0] == width
    k = min((width - 48) / w, 540 / h)
    return Probe(list(rgb_rows(png)), (width - w * k) / 2, k, w, h, paper)


def _at(tile, x, y, ink):
    actual = tile.at(x, y)
    assert close(actual, ink, 16), (x, y, ink, actual)


@contextmanager
def _reject(reason):
    try:
        yield
    except AssertionError as error:
        assert error.args == (reason,), error
    else:
        raise AssertionError(("accepted altered picture", reason))


def _travel(tile, route):
    assert route in ("crossing", "footpath", None)
    ferry, walk = route == "crossing", route == "footpath"
    _at(tile, 322, 42, rgb("F7B53E"))  # Lighthouse
    _at(tile, 174, 103, BRICK if ferry else TIDE)  # Stack
    _at(tile, 200, 128, NAVY if ferry else TIDE)  # Deck
    # Quarter points of the quadratic crossing, beyond the hull and above the ripples.
    for x in (124, 236):
        _at(tile, x, 135.25, BRICK if ferry else TIDE)
    if not ferry:
        assert tile.ink_count((84, 96), (276, 146), BRICK) == 0, "crossing fragment"

    _at(tile, 181, 177, BRICK if walk else SALT)  # Coat
    for dx, dy in ((110, 13), (107, 25), (101, 36), (93, 46), (84, 54),
                   (74, 60), (62, 65), (49, 70), (36, 74), (23, 76)):
        for x in (180 - dx, 180 + dx):
            _at(tile, x, 118 + dy, BRICK if walk else SALT)
    if not walk:
        assert tile.ink_count((66, 149), (294, 199), BRICK) == 0, "trail fragment"


def journey(png, width, route):
    tile = _picture(png, width, 360, 230, SALT)
    _travel(tile, route)
    return tile


def _sky(tile, sky):
    assert sky in ("arch", "band", None)
    for x, y in ((204, 42), (302, 77)):
        assert tile.ink_count((x - 4, y - 4), (x + 4, y + 4), IVORY) > 2, ("star", x)
    for x in (55, 135):
        _at(tile, x, 91, BLUE if sky == "arch" else GLASS)
    rim = BRASS if sky == "band" else GLASS
    for x, y in ((95, 69), (70, 86), (120, 86)):
        _at(tile, x, y, rim)
    # The bow and the bottom of the band share a position but differ in colour.
    for x, y in ((75, 115), (95, 123), (115, 115)):
        _at(tile, x, y, BLUE if sky == "arch" else rim)
    for x, y in ((95, 96), (83, 96), (107, 96), (95, 84), (95, 108)):
        _at(tile, x, y, GLASS)


def _blank(tile, a, b):
    # Require ivory across the writing area, including gaps between the strokes.
    w = int(tile.left + b[0] * tile.k) - int(tile.left + a[0] * tile.k)
    h = int(tile.top + b[1] * tile.k) - int(tile.top + a[1] * tile.k)
    assert tile.ink_count(a, b, IVORY) == w * h, ("log fragment", a, b)


def _logbook(tile, recorded):
    _at(tile, 251, 155, MIDNIGHT if recorded else IVORY)
    for y, end in ((145, 269), (155, 272), (165, 257)):
        for x in (234, end - 6):
            count = tile.ink_count((x, y - 3), (x + 4, y + 3), MIDNIGHT)
            assert (count >= 2 if recorded else count == 0), ("entry", y, x)
    if not recorded:
        _blank(tile, (226, 139), (279, 171))


def observatory(png, width, sky, recorded, *, erased=False):
    tile = _picture(png, width, 330, 228, MIDNIGHT)
    _sky(tile, sky)
    if erased:
        assert recorded
        with _reject(("entry", 165, 234)):
            _logbook(tile, True)
        _blank(tile, (227, 162), (261, 169))
        _at(tile, 244, 165, IVORY)
    else:
        _logbook(tile, recorded)
    return tile


def _patch(dst, x, y, src, u, v):
    """Copy a small square between independently located prints in memory."""
    assert dst.k == src.k
    radius = round(2 * dst.k)
    left = 3 * (int(dst.left + x * dst.k) - radius)
    old = 3 * (int(src.left + u * src.k) - radius)
    size = 3 * (2 * radius + 1)
    for dy in range(-radius, radius + 1):
        j = int(dst.top + y * dst.k) + dy
        row = dst.rows[j]
        donor = src.rows[int(src.top + v * src.k) + dy]
        # Consecutive identical decoded rows can share storage. Replace the row.
        dst.rows[j] = row[:left] + donor[old:old + size] + row[left + size:]


def reject_stale_route(crossing_png, clear_png, width):
    crossing = journey(crossing_png, width, "crossing")
    clear = journey(clear_png, width, None)
    _patch(clear, 124, 135.25, crossing, 124, 135.25)
    with _reject((124, 135.25, TIDE, crossing.at(124, 135.25))):
        _travel(clear, None)


def reject_filled_ring(png, width):
    tile = observatory(png, width, "band", True)
    # Keep the true centre clear. Transfer only a speck of brass into the glass.
    _patch(tile, 107, 96, tile, 95, 69)
    with _reject((107, 96, GLASS, tile.at(95, 69))):
        _sky(tile, "band")
