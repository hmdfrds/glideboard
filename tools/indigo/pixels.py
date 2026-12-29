"""Measure the cloth in native one-pixel-per-point captures at 320 and 960."""

from check_print_view import Probe, close, rgb
from check_question_view import ribbon_x
from check_questions import reject
from check_rows_view import rgb_rows
from indigo.readings import GREY, KEY, MS, edition, replace


def _dot(p, value, inks):
    cx = p.left + ribbon_x(value) * p.k
    cy = p.top + 202 * p.k
    colour = rgb(inks["madder"])
    ink = {(x, y) for y in range(round(cy - 6 * p.k), round(cy + 6 * p.k))
           for x in range(round(p.left), round(p.left + p.width))
           if close(p.pixel(x, y), colour, 32)}

    # Antialiased ticks can match the grey dot. Its linen ring separates
    # the connected fill at the selected centre from those stray pixels.
    pending = [(int(cx), int(cy))]
    dot = []
    while pending:
        x, y = pending.pop()
        if (x, y) in ink:
            ink.remove((x, y))
            dot.append((x, y))
            pending.extend(((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))
    assert dot, f"missing seam dot at {value} cm"
    for axis, centre, positions in zip("xy", (cx, cy), zip(*dot)):
        lo, hi = min(positions), max(positions) + 1
        # Each antialiased edge can shift by a physical pixel.
        assert abs(hi - lo - 8 * p.k) <= 2, f"wrong seam diameter on {axis}"
        assert abs((lo + hi) / 2 - centre) <= 1, f"displaced seam dot on {axis}"

    # Even at 320 a second radius-four dot leaves a solid 3 by 3 core.
    duplicate = any(all((x + i, y + j) in ink for i in range(3) for j in range(3))
                    for x, y in ink)
    assert not duplicate, f"extra seam dot alongside {value} cm"


def _numbers(p, inks):
    # Stay below the notches and inside the midpoints between neighbours.
    ink = rgb(inks["midnight"])
    top, bottom = (round(p.top + y * p.k) for y in (216, 236))
    for tick, _, _ in KEY:
        centre = p.left + ribbon_x(tick) * p.k
        xs = [x for x in range(round(centre - 14 * p.k), round(centre + 14 * p.k))
              if any(close(p.pixel(x, y), ink, 64) for y in range(top, bottom))]
        assert len(xs) > 4, f"missing printed number {tick}"
        # Allow for the side bearings of the native face, as on the kite.
        error = (xs[0] + xs[-1] + 1) / 2 - centre
        assert abs(error) <= max(2, 1.5 * p.k), f"displaced printed number {tick}"


def pixels(png, width, value, inks):
    """Find the paper independently of wrapping and check the selected seam."""
    k = min((width - 48) / 320, 540 / 274)
    linen, midnight = rgb(inks["linen"]), rgb(inks["midnight"])
    p = Probe(list(rgb_rows(png)), (width - 320 * k) / 2, k, 320, 274, linen)
    value = int(value)
    _dot(p, value, inks)
    _numbers(p, inks)
    for tick, _, _ in KEY:
        x = ribbon_x(tick)
        head = rgb(inks["madder"]) if tick == value else linen
        assert close(p.at(x + 2, 20), head), f"wrong pin at {tick} cm"
        if tick != value:
            assert close(p.at(x, 197), midnight, 96), f"missing notch at {tick} cm"
    x = ribbon_x(value)
    for y in range(44, 173, 16):
        assert close(p.at(x, y), linen, 12), f"missing stitch at {value} cm, y={y}"
    for y in (32, *range(52, 165, 16), 186):
        assert close(p.at(x, y), midnight, 12), f"missing shaft at {value} cm, y={y}"
    for a, b, name in ((38, 70, "indigo"), (160, 108, "saffron"), (64, 108, "flax")):
        assert close(p.at(a, b), rgb(inks[name]), 12), (width, value, name, p.at(a, b))
    return p


def _digits(p, reference):
    # Match the actual glyphs against a literal 46 on this machine only.
    assert (p.left, p.top, p.k) == (reference.left, reference.top, reference.k)
    left, right = (round(p.left + x * p.k) * 3 for x in (251, 279))
    top, bottom = (round(p.top + y * p.k) for y in (216, 236))
    assert all(p.rows[y][left:right] == reference.rows[y][left:right]
               for y in range(top, bottom)), "wrong digits under the 46 tick"


def reject_changes(run, data):
    """Ten grey captures. Every damaged source must render before its pixels fail."""
    grey = edition(data, MS, GREY)
    marker = b"  marker = stitches() at (seamX,0)"
    nl = b"\r\n" if b"\r\n" in grey else b"\n"
    stale = replace(grey, marker, b"  stale = circle (265,202) radius 4 fill madder" + nl + marker)

    def picture(source, width=960):
        png = run.capture(source, "--question", "reach", "change", width=width, height=1600)
        return pixels(png, width, 42, GREY)

    def pair(width):
        clean = picture(grey, width)
        reject("extra seam dot alongside 42 cm", picture, stale, width)
        return clean

    pair(320)
    original = pair(960)
    point = b"point = circle (0,202) radius 4 fill madder"
    reject("missing seam dot at 42 cm", picture, replace(grey, point, b""))
    stitch = b"e = line (0,103) (0,113) stroke linen width 4.5"
    reject("missing stitch at 42 cm, y=108", picture, replace(grey, stitch, b""))

    label = b'label46 = text "46" at tick46.centre offset (0,30) size 16 fill midnight'
    reject("missing printed number 46", picture, replace(grey, label, b""))
    moved = replace(grey, label, label.replace(b"(0,30)", b"(4,30)"))
    reject("displaced printed number 46", picture, moved)
    direct = replace(grey, b"tick46.centre offset (0,30)", b"(265,232)")
    reference = picture(direct)
    _digits(original, reference)
    wrong = replace(grey, label, label.replace(b'"46"', b'"38"'))
    reject("wrong digits under the 46 tick", _digits, picture(wrong), reference)
