"""Measure complete UTF-8 sources with LF endings and verify each pair via glide inspect."""

import json
from pathlib import Path
import re
import subprocess
import sys

GARDEN = Path(__file__).resolve().parents[1] / "examples/composition/garden.glide"


def leaves(uses):
    """The same two strokes, directly in each frame or declared once and called."""
    strokes = """  left = quad (20,34) (2,20) (20,6) stroke tint width 3
  right = quad (20,34) (38,20) (20,6) stroke tint width 3
"""
    shared = direct = "glide trial 1\n\n"
    shared += "part leaf(tint paint) {\n" + strokes + "}\n\n"
    for tint in ("teal", "moss", "coral")[:uses]:
        shared += "frame 40 40 fill paper {\n  bud = leaf(" + tint + ")\n}\n\n"
        direct += "frame 40 40 fill paper {\n" + strokes.replace("tint", tint) + "}\n\n"
    caption = 'say "Leaf study."\n'
    return shared + caption, direct + caption


def explicit_calls(match):
    n, tint, page, pollen = match.groups()
    n = int(n)
    assert n in (6, 10, 16)  # Exact decimal stretches and turns for these three counts.
    stretch = "" if n == 6 else f" stretch ({6 / n:g},1)"
    lines = []
    for i in range(n):
        turn = "" if i == 0 else f" turn ({360 * i / n:g})"
        lines.append(f"  p{i} = petal({tint},{page}){stretch}{turn} at (177,203)")
    lines.append(f"  flower = centre({page},{pollen}) at (177,203)")
    return "\n".join(lines)


def garden(uses):
    """Expand only the petals. Both versions reuse the petal, rings and border."""
    shared = GARDEN.read_text(encoding="utf-8")
    if uses == 1:
        # Include just the first print's paints and give it its own reading.
        shared = (shared[:shared.index("swatch peach")]
                  + shared[shared.index("# Overlapping"):shared.index("frame 354 455 fill peach")]
                  + 'say "Night Garden at Moon House. Ember has six petals."\n')
    direct = (shared[:shared.index("part bloom(")] + "part centre(page paint, pollen paint) {\n"
              + shared[shared.index("  heart ="):])
    call = r"  flower = bloom\((\d+),(\w+),(\w+),(\w+)\) at \(177,203\)"
    direct, replaced = re.subn(call, explicit_calls, direct)
    assert replaced == uses and shared.count("repeat i in n") == 1
    return shared, direct


def inspect(program, source):
    data = source.encode()
    process = subprocess.run([program, "inspect", "-"], input=data, capture_output=True, timeout=10)
    assert process.returncode == 0 and not process.stderr, process.stderr[:400]
    doc = json.loads(process.stdout)
    assert doc["schema"] == "glide-trial/1" and doc["ok"] is True and doc["bytes"] == len(data)

    def paint(ink):
        return ink["name"], ink.get("hex")

    # Call paths and token addresses necessarily differ. Compare all actual
    # mark properties in paint order, plus the ground, anchors and words.
    pages, drawings = [], []
    for frame in doc["frames"]:
        anchors = [a["position"] for a in frame["anchors"]]
        pages.append((frame["width"], frame["height"], paint(frame["ground"]), anchors))
        marks = []
        for item in frame["marks"]:
            shape = {k: v for k, v in item.items() if k not in ("path", "parent", "span", "statement", "links")}
            shape["ink"] = paint(item["ink"])
            marks.append(shape)
        drawings.append(marks)
    return (doc["caption"], pages), drawings


def compare(program, make, totals, edits):
    for uses in (1, 3):
        shared, direct = make(uses)
        before = inspect(program, shared)
        assert before == inspect(program, direct)
        assert list(map(len, before[1])) == totals[:uses]
        a, b = (len(text[:text.index("\nframe ") + 1].encode()) for text in (shared, direct))
        unit = "frame" if uses == 1 else "frames"
        print(f"{make.__name__}  {uses} {unit}  {len(shared.encode())} / {len(direct.encode())} bytes"
              f"  including {a} / {b} before the first frame")

    # Edit the three-frame sources. A site is one literal occurrence in
    # these fixtures, independent of how an editor replaces the occurrences.
    for field, old, new, expected_sites, affected in edits:
        sites = shared.count(old), direct.count(old)
        assert sites == expected_sites
        after = inspect(program, shared.replace(old, new))
        assert after == inspect(program, direct.replace(old, new))
        assert before[0] == after[0] and list(map(len, after[1])) == totals
        changed = []
        for first, last in zip(before[1], after[1]):
            delta = [(a, b) for a, b in zip(first, last) if a != b]
            assert all(b == {**a, field: b[field]} for a, b in delta)
            changed.append(len(delta))
        assert changed == affected
        print(f"  {field}  {sites[0]} / {sites[1]} edit sites  {changed} changed marks by frame")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_reuse.py PATH_TO_GLIDE with assertions enabled.")
    cli = Path(sys.argv[1]).resolve()
    print("Shared / explicit   UTF-8 with LF, including declarations")
    compare(cli, leaves, [2, 2, 2], [
        ("control", "(2,20)", "(4,20)", (1, 3), [1, 1, 1]),
        ("ink", "moss", "gold", (1, 2), [0, 2, 0]),
    ])
    compare(cli, garden, [117, 149, 197], [
        ("control", "(-46,-39)", "(-42,-39)", (1, 1), [6, 10, 16]),
        ("ink", "rose,peach", "plum,peach", (1, 10), [0, 60, 0]),
    ])
    print("PASS  Equal ordered drawings before and after each change")
