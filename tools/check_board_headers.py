"""Compare native table headers on the shipped themes, with and without focus."""
import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
from board_fixture import ROOT, build, prepare, rgba_rows, run
from check_svg import contrast


def pixel(rows, x, y):
    assert rows[y][4*x+3] == 255, (x, y, "expected an opaque sample")
    return tuple(rows[y][4*x:4*x+3])


def near(sample, level):
    return all(abs(c - level) <= 1 for c in sample)


def pictures(work, source):
    work.mkdir()
    lock = prepare(work, "board_headers", "headingproof", source)
    binary = build(work, lock, "headingproof.main")
    output = work / "views"
    output.mkdir()
    run(output, str(binary))
    expected = {f"{name}{focus}.png" for name in ("dark", "light") for focus in ("", "-focus")}
    if {p.name for p in output.iterdir()} != expected:
        raise ValueError("Expected the two themes and two selections.")
    return output, {name: list(rgba_rows(output / name, (480, 128))) for name in sorted(expected)}


def title(rows, x, ground, name):
    # Ignore antialiased edges. Require enough interior ink in both directions
    # that one bright dot or a line cannot stand in for a title.
    base = "#%02x%02x%02x" % ground
    ink = []
    for y in range(23, 46):
        for col in range(x, x + 56):
            rgb = pixel(rows, col, y)
            if rgb != ground and contrast("#%02x%02x%02x" % rgb, base) >= 4.5:
                ink.append((col, y))
    assert (len(ink) >= 12 and len({p[0] for p in ink}) >= 8
            and len({p[1] for p in ink}) >= 4), (name, "missing or faint", len(ink))


def check(name, rows, previous):
    assert len(rows) == 128 and all(len(row) == 480 * 4 for row in rows), (name, "expected RGBA")
    dark = name.startswith("dark")
    focused = "-focus" in name
    # Fixed 170 x 92 tables at (33, 18) and (277, 18).
    ground = pixel(rows, 150, 33)
    stock = pixel(rows, 394, 33)
    assert near(ground, 35 if dark else (251 if focused else 252)), (name, ground)
    assert near(stock, 19 if dark else 138), (name, stock)
    for y in (27, 33, 40):
        stripe = pixel(rows, 41, y)
        if dark:
            assert near(stripe, 147 if focused else 255), (name, stripe)
        else:
            assert stripe == ground, (name, stripe, ground)
    title(rows, 47, ground, name + " Sales")
    title(rows, 291, stock, name + " Stock")

    # Selection thickens Stock's border and independently dims Sales.
    raised = 35 if dark else 250
    accent = (185, 155, 255) if dark else (96, 66, 190)
    expected = accent if focused else (raised,) * 3
    for x in (278, 445):
        edge = pixel(rows, x, 73)
        assert all(abs(a - b) <= 1 for a, b in zip(edge, expected)), (name, "Stock edge", edge)
    body = pixel(rows, 172, 72)
    assert near(body, (30 if dark else 254) if focused else raised), (name, "Sales body", body)
    if previous is None:
        return
    old_ground = pixel(previous, 150, 33)
    if not focused and dark:
        assert near(old_ground, 134), (name, old_ground)
    changed = [(x, y) for y, (old, new) in enumerate(zip(previous, rows)) if old != new
               for x in range(480) if old[4*x:4*x+4] != new[4*x:4*x+4]]
    assert bool(changed) == (dark or focused), (name, len(changed))
    assert all(32 <= x < 204 and 17 <= y < 51 for x, y in changed), (name, "changed outside Sales heading")
    print(f"{name}  {len(changed)} changed pixels. Sales background {old_ground} to {ground}.")


def main():
    if not __debug__:
        raise SystemExit("Enable Python assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="a new directory for the pictures")
    parser.add_argument("--before", type=Path, help="a trusted local checkout before the header change")
    args = parser.parse_args()
    if os.path.lexists(args.output):
        parser.error("Choose an unused output directory.")
    with tempfile.TemporaryDirectory(prefix="heading-proof-") as folder:
        work = Path(folder).resolve()
        output, views = pictures(work / "current", ROOT)
        previous = {}
        if args.before:
            old, previous = pictures(work / "baseline", args.before.resolve())
            for name in previous:
                shutil.copyfile(old / name, output / ("before-" + name))
        for name, rows in views.items():
            check(name, rows, previous.get(name))
        shutil.copytree(output, args.output)
    print("PASS  Market table headings on Light and Dark, with and without Stock highlighted.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(f"Heading proof failed. {error}")
