"""Author-supplied words, fixed inks and an independent ten-position answer key."""
from check_print_view import rgb


EN = "Indigo wash. Lower bound {reading.low}, upper bound {reading.high}. Seam at {seam}."
MS = ("Celupan nila. Had bawah ialah {reading.low} dan had atas ialah {reading.high}. "
      "Kedudukan jahitan ialah {seam}.")
INKS = dict(linen="FFF9E8", midnight="101B3A", indigo="25407B", flax="87CCDE", saffron="FFBC56", madder="B83426")
GREY = dict(linen="FFFFFF", midnight="161616", indigo="444444", flax="B8B8B8", saffron="D5D5D5", madder="747474")

# Seam, class and nearest change for the inclusive interval [38, 46].
# Only 38 guarantees contact. Only 47 excludes it.
KEY = [
    (38, "all", 39), (39, "some", 38), (40, "some", 38), (41, "some", 38), (42, "some", 38),
    (43, "some", 47), (44, "some", 47), (45, "some", 47), (46, "some", 47), (47, "none", 46),
]
CLASSES = [row[1] for row in KEY]


def replace(data, before, after):
    """Require the exact source token or statement before challenging a reading."""
    assert data.count(before) == 1 and before != after, before
    return data.replace(before, after)


def edition(data, caption, inks):
    def paint(name, value):
        return (f"swatch {name} = rgb(%d,%d,%d)" % rgb(value)).encode()

    assert data.count(EN.encode()) == 1 and inks.keys() == INKS.keys()
    if caption != EN:
        data = replace(data, EN.encode(), caption.encode())
    for name, value in INKS.items():
        if inks[name] != value:
            data = replace(data, paint(name, value), paint(name, inks[name]))
    return data


def prepared(caption, value, low=38, high=46):
    lower = "not recorded" if low is None else f"{low} cm"
    return (caption.replace("{reading.low}", lower)
            .replace("{reading.high}", f"{high} cm")
            .replace("{seam}", f"{value} cm"))
