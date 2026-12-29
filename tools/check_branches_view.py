"""Test one edit to a named crossing and the signal on the lock register."""

from pathlib import Path
import sys
import tempfile
from xml.etree import ElementTree as ET

sys.dont_write_bytecode = True
from check_art_svg import NS, PALETTE
from check_conditions import REPORT, ANSWERS, span
from check_print_view import Probe, Run, close, rgb, rgb_rows
from check_weave import KEYS, CENTRES, variant
from check_weave_view import proof
from static_svg import static_svg

CROSSINGS = REPORT.with_name("crossings.glide")
RULES = ("northwest", "northeast", "southwest", "southeast")


def thread(mask, i):
    return "weft" if mask & (1 << i) else "warp"


def recorded(mask):
    source = CROSSINGS.read_bytes()
    for i, key in enumerate(KEYS):
        old = f'  {key} "{thread(6, i)}"'.encode()
        assert source.count(old) == 1
        source = source.replace(old, f'  {key} "{thread(mask, i)}"'.encode())
    return source


def export(run, data, selection, theme):
    p = run.invoke(data, run.cli, "render", run.path, *selection, "--width", "320", "--theme", theme)
    assert p.returncode == 0 and not p.stderr, p.stderr
    return static_svg(p.stdout)


def native_reading(run, data, args, width, theme, sentence, *, missing=False, check_visible=False, upper=None):
    """Compare the whole native still with a copy spelling out the expected conclusion."""
    lines = data.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(b'say "'))
    base, *choices = lines[start:]
    assert base.endswith(b'"') and choices and all(line.startswith(b"say if ") for line in choices)
    if upper is not None:
        assert base.count(b"{cell.upper}") == 1
        base = base.replace(b"{cell.upper}", upper.encode())
    drawing = lines[:start]
    if missing:
        # A missing art-only test would automatically add its own explanation.
        omitted, = [line for line in drawing if line.strip().startswith(b"answer = if held ")]
        drawing.remove(omitted)

    def capture(source):
        return run.capture(source, *args, width=width, height=1200, theme=theme)

    actual = capture(data)

    def matches(words):
        fixed = capture(b"\n".join([*drawing, base[:-1] + b" " + words.encode() + b'"']))
        return actual == fixed or all(a == b for a, b in zip(rgb_rows(actual), rgb_rows(fixed)))

    assert matches(sentence), (width, theme, sentence)
    if check_visible:
        # A viewer that drops both readings must fail even when the pictures agree.
        assert not matches(sentence[:-1] + "!"), (width, theme, "invisible conclusion")
    return actual


def verify_picks(run):
    """The selected thread changes while the four named crossings remain fixed."""
    source = CROSSINGS.read_bytes()
    baseline = run.inspect(source)
    reading = "NW warp. NE weft. SW weft. SE warp."
    for key, upper in (("NW", "warp"), ("NE", "weft"), ("SW", "weft")):
        args = ("--pick", "cell", key)
        result = run.inspect(source, *args)
        assert result["pick"]["key"] == key
        assert result["caption"] == f"Weft runs across and warp runs down. Selected upper thread — {upper}. {reading}"
        word, = [w for w in result["words"] if "cell" in w]
        cell = span(source, f'"{upper}"', span(source, "  " + key + " ")["end"])
        assert word["text"] == upper and word["span"] == span(source, "{cell.upper}")
        assert word["cell"] == dict(column="upper", key=key, span=cell)
        for field in ("frames", "decisions"):
            assert result[field] == baseline[field]
        if key == "NE":
            native_reading(run, source, args, 320, "dark", reading, upper=upper)
    assert CROSSINGS.read_bytes() == source


def verify_crossings(run):
    # A single flipped record must give the same picture as explicitly
    # changing that call in the earlier, hand-written control.
    baseline = CROSSINGS.read_bytes()
    assert recorded(6) == baseline
    for mask in (6, 7, 4, 2, 14, 9):
        data = recorded(mask)
        selected = KEYS[(mask ^ 6).bit_length() - 1] if mask not in (6, 9) else "NW"
        args = ("--pick", "cell", selected)
        trace = run.inspect(data, *args)
        frame, = trace["frames"]
        assert [d["name"] for d in trace["decisions"]] == list(RULES)
        assert [site["path"] for site in frame["branches"]] == list(KEYS)
        expected = []
        for i, (site, d) in enumerate(zip(frame["branches"], trace["decisions"])):
            upper = thread(mask, i)
            expected.append(f"{KEYS[i]} {upper}.")
            verdict = "yes" if upper == "warp" else "no"
            operand = d["comparisons"][0]["left"]
            assert operand["source"] == "row" and operand["cell"]["key"] == KEYS[i] and operand["value"] == upper
            use = site["decision"]
            assert use["name"] == RULES[i] and use["result"] == d["result"] == verdict
            assert site["drawn"] and site["before"] == 16 + 3 * i
            assert use["chosen"] == use["then" if verdict == "yes" else "else"]
            mark = frame["marks"][site["before"] + 2]
            assert mark["path"] == KEYS[i] + ".through" and mark["ink"]["name"] == upper
            word, = [w for w in trace["words"] if w["text"] == expected[-1]]
            assert word["decision"]["name"] == RULES[i] and word["decision"]["result"] == verdict
        reading = " ".join(expected)
        assert trace["caption"].endswith(reading)
        printed = export(run, data, args, "dark")
        control = export(run, variant(mask), (), "dark")
        assert trace["caption"] in printed.findtext(NS + "desc")
        assert trace["caption"] in "".join(e.text or "" for e in printed.findall(NS + "text"))
        # Remove the page offset only. The reading is longer over the new print.
        picture, = printed.findall(NS + "g")
        original, = control.findall(NS + "g")
        for group in (picture, original):
            group.attrib.pop("transform")
        assert ET.tostring(picture) == ET.tostring(original)
        png = native_reading(run, data, args, 320, "dark", reading, check_visible=mask == 6,
                             upper=thread(mask, KEYS.index(selected)))
        cells, _ = proof(png, 320, mask)
        if mask == 6:
            before = cells
        for i, centre in enumerate(CENTRES):
            assert close(cells[centre], before[centre]) == (thread(mask, i) == thread(6, i))
        assert close(cells[106, 45], before[106, 45])
        if mask in (6, 4):
            # Flip only NE on a wider, light page. Check the gaps and
            # unchanged rail independently of the apparent caption.
            light = native_reading(run, data, ("--pick", "cell", "NE"), 960, "light", reading,
                                   upper=thread(mask, KEYS.index("NE")))
            wide, _ = proof(light, 960, mask)
            if mask == 6:
                reference = wide
            else:
                for key, (x, y) in zip(KEYS, CENTRES):
                    for spot in ((x, y), (x + 9, y), (x, y - 9)):
                        assert close(wide[spot], reference[spot]) == (key != "NE"), (key, spot)
                assert close(wide[106, 45], reference[106, 45])
    assert CROSSINGS.read_bytes() == baseline


def verify_stamp(run):
    src = REPORT.read_bytes()
    assert b'go    5 4 "open"' in src
    for verdict, data in [("yes", src), ("no", src.replace(b"go    5", b"go    3")),
                          ("missing", src.replace(b"go    5 4", b"go    3 _"))]:
        trace = run.inspect(data)
        assert trace["caption"].endswith(ANSWERS[verdict])
        for width, theme in [(320, "light"), (960, "dark")]:
            inks = {name: rgb(code) for name, code in PALETTE[theme].items()}
            png = native_reading(run, data, (), width, theme, ANSWERS[verdict],
                                 missing=verdict == "missing", check_visible=verdict == "yes")
            k = min((width-48)/420, 540/240)
            tile = Probe(list(rgb_rows(png)), (width - 420*k)/2, k, 420, 240, inks["paper"], inset=9)
            for x, outcome, role in [(116, "yes", "teal"), (304, "no", "coral")]:
                # Sample the flat ink above the crossbar. Below it the white hull
                # reaches the old probe at 320 px after antialiasing.
                wanted = inks[role if verdict == outcome else "paper"]
                for dx in (-11, 11):
                    actual = tile.at(x + dx, 118)
                    assert close(actual, wanted, 22), (verdict, width, theme, x, dx, wanted, actual)
                assert close(tile.at(x + 35.5, 129), inks["ink"], 54)
    assert REPORT.read_bytes() == src


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Run python tools/check_branches_view.py PATH_TO_VIEWER PATH_TO_GLIDE.")
    with tempfile.TemporaryDirectory(prefix="glide-branches-") as folder:
        run = Run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(folder))
        verify_picks(run)
        verify_crossings(run)
        verify_stamp(run)
        print(f"PASS  {run.calls} checks for recorded crossings, true underpasses and a three-way lock report.")
