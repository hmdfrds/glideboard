"""Check a smaller linked code card on the native text renderer."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
from board_fixture import ROOT, build, prepare, rgba_rows, run

WORDS = ["return", " ", "cards", ".", "find", "(", "number", ");"]
CONTROL = "//turn cards.find(number);"
WIDTHS = [112, 166, 292]
FILES = [f"{theme}-{scale}.png" for scale in (1, 2) for theme in ("light", "dark")]


def capture(source, target, prefix=""):
    with tempfile.TemporaryDirectory(prefix="board-code-") as folder:
        work = Path(folder).resolve()
        lock = prepare(work, "board_code", "codeproof", source)
        binary = build(work, lock, "codeproof.main")
        views = work / "views"
        views.mkdir()
        output = run(views, str(binary))
        if {p.name for p in views.iterdir()} != set(FILES):
            raise ValueError("Expected three nested views per theme and backing scale.")
        for name in FILES:
            shutil.copyfile(views / name, target / (prefix + name))
        reports = [json.loads(line) for line in output.splitlines()]
        assert [r["file"] for r in reports] == FILES
        # Both native runs use the same names inside their temporary folders.
        # The saved report identifies the actual image beside it.
        for report in reports:
            report["file"] = prefix + report["file"]
            report["sha256"] = image_hash(target / report["file"])
        saved = target / (prefix + "layout.json")
        saved.write_bytes((json.dumps(reports, indent=2) + "\n").encode("utf-8"))
        persisted = json.loads(saved.read_bytes())
        assert persisted == reports
        return persisted


def layout(panel):
    card, runs = panel["card"], panel["runs"]
    assert [r["text"] for r in runs] == WORDS + [CONTROL]
    first, last = runs[0], runs[-1]
    assert 6 <= first["size"] <= 13 and first["x"] == last["x"]
    assert len({runs[i]["rgb"] for i in (0, 2, 4, 8)}) == 4
    for run in runs:
        assert run["face"] == 4 and run["size"] == first["size"] == run["stored_size"]
        assert run["advance"] > 0 and run["advance"] <= run["w"] + 0.01
        assert card["x"] < run["x"] and run["x"] + run["w"] < card["x"] + card["w"]
        assert run["y"] == first["y"] or run is last
    assert card["y"] < first["y"] and first["y"] + first["size"] < last["y"]
    assert last["y"] + last["h"] <= card["y"] + card["h"]
    for run, following in zip(runs, runs[1:-1]):
        assert abs(following["x"] - run["x"] - run["advance"]) <= 0.01, ("spacing", run["text"])
    # The second line has the same number of monospace cells in one continuous run.
    assert abs(sum(r["advance"] for r in runs[:-1]) - last["advance"]) <= 0.05


def visible(panel, image, scale):
    card, runs = panel["card"], panel["runs"]
    left, top = (math.ceil(card[k] * scale) + 3 * scale for k in ("x", "y"))
    right = math.floor((card["x"] + card["w"] - 3) * scale)
    bottom = math.floor((card["y"] + card["h"] - 3) * scale)
    assert right > left and bottom > top
    pixels = {(x, y): tuple(image[y][4*x:4*x+3])
              for y in range(top, bottom) for x in range(left, right)}
    ground = Counter(pixels.values()).most_common(1)[0][0]
    ink = {(x, y) for (x, y), rgb in pixels.items()
           if max(abs(a-b) for a, b in zip(rgb, ground)) > 20}
    if not runs:
        assert not ink, ("unexpected tiny text", len(ink))
        return
    # Sample each line independently, including its last semicolon cell.
    for run in (runs[0], runs[-1]):
        start = run["x"] * scale
        cell = runs[-1]["advance"] * scale / len(CONTROL)
        y0 = run["y"] * scale
        y1 = y0 + (runs[-1]["y"] - runs[0]["y"]) * scale
        row = {x for x, y in ink if y0 <= y + 0.5 < y1}
        for lo, hi in [(0, 6), (7, 12), (13, 17), (18, 24), (25, 26)]:
            assert any(start + lo * cell <= x + 0.5 < start + hi * cell for x in row), (
                "missing ink", panel["width"], run["text"], lo, hi)


def image_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(report, output, old=False):
    scale = report["scale"]
    name = report["file"]
    prefix = "before-" if old else ""
    assert name in {prefix + f for f in FILES}
    assert scale in (1, 2) and name.endswith(f"-{scale}.png")
    assert image_hash(output / name) == report["sha256"], ("image mismatch", name)
    assert (report["width"], report["height"], report["link"]) == (586, 144, "inside.board")
    panels = report["panels"]
    assert [p["width"] for p in panels] == WIDTHS and len({p["node"] for p in panels}) == 3
    image = list(rgba_rows(output / name, (586*scale, 144*scale)))
    page = 28 if name.startswith(prefix + "dark") else 255
    assert tuple(image[0][:4]) == (page, page, page, 255)
    for i, panel in enumerate(panels):
        card, box, runs = panel["card"], panel["box"], panel["runs"]
        for axis, span in (("x", "w"), ("y", "h")):
            assert box[axis] - 0.01 <= card[axis] < card[axis] + card[span] <= box[axis] + box[span] + 0.01
            for r in runs:
                assert abs(r[axis] - box[axis] - r["local_" + axis]) <= 0.01
        if old:
            assert [r["text"] for r in runs] == WORDS + [CONTROL]
            if i == 0:
                assert 3 <= runs[0]["size"] < 6
                short = runs[0]["x"] + runs[0]["advance"] - runs[1]["x"]
                assert short > 0.5, (name, "old spacing", short)
                print(f"{name}  original return overran its advance by {short*scale:.2f} px")
            continue
        if i == 0:
            assert not runs
        else:
            layout(panel)
            assert (6 <= runs[0]["size"] < 8 if i == 1 else runs[0]["size"] == 13)
        visible(panel, image, scale)
    if not old:
        broken = deepcopy(panels[1])
        broken["runs"][4]["x"] -= 2 / scale
        try:
            layout(broken)
        except AssertionError as error:
            if error.args != (("spacing", "."),):
                raise
        else:
            raise AssertionError("Accepted an interior word displaced by two pixels.")


def main():
    if not __debug__:
        raise SystemExit("Enable Python assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for images and measurements")
    parser.add_argument("--before", type=Path, help="trusted local checkout with the original code spacing")
    args = parser.parse_args()
    if os.path.lexists(args.output):
        parser.error("Choose an unused output directory.")
    args.output.mkdir(parents=True)
    current = capture(ROOT, args.output)
    if args.before:
        prior = capture(args.before.resolve(), args.output, "before-")
        for report, revised in zip(prior, current):
            check(report, args.output, old=True)
            # Same dimensions, theme and scale. Only the wrong image
            # digest gives away a substitution of the revised capture.
            swapped = dict(report, sha256=revised["sha256"])
            try:
                check(swapped, args.output, old=True)
            except AssertionError as error:
                if error.args != (("image mismatch", report["file"]),):
                    raise
            else:
                raise AssertionError("Accepted another painter's image digest.")
        print("PASS  Four mismatched image digests rejected.")
    for report in current:
        check(report, args.output)
    print("PASS  Linked code at three sizes, two themes, two backing scales and four displaced words.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(f"Code proof failed. {error}")
