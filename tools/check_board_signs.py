"""Check the three board comparison signs at 12 through 22 points on both themes."""
import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
from board_fixture import ROOT, build, prepare, rgba_rows, run
from sign_pixels import check, greyed, measure, shifted

SHEETS = {f"{theme}-{scale}.png": scale for theme in ("light", "dark") for scale in (1, 2)}


def capture(source, output, prefix=""):
    with tempfile.TemporaryDirectory(prefix="board-signs-") as folder:
        work = Path(folder).resolve()
        lock = prepare(work, "board_signs", "signproof", source)
        # The fixture exercises the internal painter without exporting it to consumers.
        with (work / "pkg/boardview/sign_grid.blood").open("xb") as dest:
            dest.write((ROOT / "tools/board_signs/grid.blood.in").read_bytes())
        binary = build(work, lock, "signproof.main")
        views = work / "views"
        views.mkdir()
        run(views, str(binary))
        if {p.name for p in views.iterdir()} != set(SHEETS):
            raise ValueError("Expected one sheet for each theme and scale.")
        for name in SHEETS:
            shutil.copyfile(views / name, output / (prefix + name))


def sheet(path, scale):
    rows = list(rgba_rows(path, (396 * scale, 108 * scale)))
    value = 28 if "dark" in path.name else 255
    assert tuple(rows[0][:4]) == (value, value, value, 255), (path.name, "wrong theme")
    return rows


def prove(rows, scale):
    check(rows, scale)
    offsets = [measure(rows, scale, ix, row) for row in range(3) for ix in range(11)]
    for row in range(3):
        dx, dy = offsets[11 * row + 10]
        altered = shifted(rows, scale, row=row, dx=0, dy=2)
        assert measure(altered, scale, 10, row) == (dx, dy + 2)
        try:
            check(altered, scale)
        except AssertionError as error:
            if error.args[0] != ((scale, 10, row), "off centre", dx, dy + 2):
                raise
        else:
            raise AssertionError("Accepted a sign two pixels too low.")
    # A grey plus has the same measured extent as the actual plus.
    wrong = greyed(rows, scale, 10, 0)
    assert measure(wrong, scale, 10, 0) == offsets[10]
    try:
        check(wrong, scale)
    except AssertionError as error:
        if error.args[0] != ((scale, 10, 0), "sign colour"):
            raise
    else:
        raise AssertionError("Accepted the wrong sign colour.")
    return max(abs(v) for offset in offsets for v in offset)


def main():
    if not __debug__:
        raise SystemExit("Enable Python assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for the pictures")
    parser.add_argument("--before", type=Path, help="trusted local checkout with the original letter signs")
    args = parser.parse_args()
    if os.path.lexists(args.output):
        parser.error("Choose an unused output directory.")
    args.output.mkdir(parents=True)
    capture(ROOT, args.output)
    if args.before:
        capture(args.before.resolve(), args.output, "before-")
    for name, scale in SHEETS.items():
        if args.before:
            old = sheet(args.output / ("before-" + name), scale)
            # At 2x the 12 and 13 pt disks have 20 and 22 px of colour inside the rim.
            for column in (0, 1, 10):
                dx, dy = measure(old, scale, column, 0)
                print(f"{name}  previous {12+column} pt plus offset ({dx}, {dy}) px")
                assert dy > 0.5, (name, column, "old plus should be low", dy)
        worst = prove(sheet(args.output / name, scale), scale)
        print(f"{name}  33 signs, largest absolute offset on either axis {worst} px")
    print("PASS  132 signs on Light and Dark at 1x and 2x, 12 displaced and 4 recoloured signs rejected.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(f"Sign proof failed. {error}")
