"""Probe real native canvases in source units, including the gaps below each crossing."""
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
from check_print_view import Probe, Run, close, rgb, rgb_rows
from check_weave import CENTRES, EXAMPLE, expected_ink, palette, variant


def proof(raw, width, mask, *, stripes=True, mono=False, edited=False):
    colours = {k: rgb(v) for k, v in palette(mono, edited).items()}
    k = min((width - 48)/128, 540/148)
    box = Probe(list(rgb_rows(raw)), (width - k*128)/2, k, 128, 148, colours["linen"])
    readings = {}
    points = [(106, 45), (45, 106), (13 + 3, 45), (83, 13 + 3)]
    for x, y in CENTRES:
        points.append((x, y))
        for d in (-15, -9, 9, 15):
            points.extend([(x + d, y), (x, y + d)])
    for x, y in points:
        expected = colours[expected_ink(x, y, mask, stripes)]
        got = box.at(x, y)
        assert close(got, expected, 12), (mask, width, x, y, got, expected)
        readings[x, y] = got
    assert close(box.at(18, 132), colours["weft"])
    assert close(box.at(110, 132), colours["warp"])
    # The lettering straddles two different opaque bands. Its backing spans
    # the join. In colour, the orange rail must vanish under the panel.
    words = ((34, 127), (94, 135))
    assert box.ink_count(*words, colours["linen"]) > 150 * k * k
    assert box.ink_count(*words, colours["weft"]) > 12 * k * k
    if not mono:
        assert box.ink_count(*words, colours["warp"]) == 0
    return readings, box.inside()


def below_print(raw, width):
    rows = list(rgb_rows(raw))
    k = min((width - 48)/128, 540/148)
    box = Probe(rows, (width - k*128)/2, k, 128, 148, rgb(palette()["linen"]))
    return rows[round(box.top + box.height) + 4:]


def check(run):
    original = EXAMPLE.read_bytes()
    assert original == variant()
    probes = {}
    for mask in range(16):
        raw = run.capture(variant(mask), width=320, height=820)
        probes[mask], _ = proof(raw, 320, mask)
    # Flip one of four crossings and keep the other three intact.
    for mask, before in probes.items():
        for i in range(4):
            after = probes[mask ^ (1 << i)]
            for j, (x, y) in enumerate(CENTRES):
                assert close(before[x, y], after[x, y]) == (i != j)
                for p in [(x + 9, y), (x, y - 9)]:
                    assert close(before[p], after[p]) == (i != j)
            assert close(before[106, 45], after[106, 45])

    for width in (320, 960):
        def capture(data, theme="light"):
            return run.capture(data, width=width, height=980, theme=theme)
        light = capture(original)
        dark = capture(original, "dark")
        normal, colour = proof(light, width, 6)
        assert dark != light and proof(dark, width, 6)[1] == colour
        swapped, _ = proof(capture(variant(4)), width, 4)
        assert not close(swapped[83, 36], normal[83, 36])
        plain, _ = proof(capture(variant(stripes=False)), width, 6, stripes=False)
        assert not close(plain[83, 36], normal[83, 36]) and close(plain[106, 45], normal[106, 45])
        for mask in (6, 9):
            proof(capture(variant(mask, mono=True)), width, mask, mono=True)
        # Preserve the authored channel even if a backend rounds both pixels
        # to the same displayed colour. The visible hex value must also change.
        red = variant(edited=True)
        painted = capture(red)
        painted_dark = capture(red, "dark")
        actual, picture = proof(painted, width, 6, edited=True)
        assert proof(painted_dark, width, 6, edited=True) == (actual, picture)
        assert capture(red) == painted and painted_dark != painted
        # A solid chip alone can differ by one channel. Require a visible
        # change in the legend below the print in both host themes.
        for a, b in ((light, painted), (dark, painted_dark)):
            initial, updated = below_print(a, width), below_print(b, width)
            assert len(initial) == len(updated) and initial
            assert sum(abs(c-d) > 30 for x, y in zip(initial, updated) for c, d in zip(x, y)) > 16
        print(f"{width} px at (106,45)  {normal[106, 45]} to {actual[106, 45]}")
        run.capture(original.replace(b"size 8 fill weft", b"size 8 fill linen"),
                    width=width, height=980, refused=1)
        assert capture(original) == light
    assert EXAMPLE.read_bytes() == original
    assert run.calls == 38
    print("PASS  36 native stills and 2 expected refusals, every crossing and flip, real gaps, fixed inks and replay.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_weave_view.py PATH_TO_VIEWER with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-weave-") as tmp:
        check(Run(Path(sys.argv[1]).resolve(), None, Path(tmp)))
