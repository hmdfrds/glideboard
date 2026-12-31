"""Exercise the native viewer without polling or injecting platform input."""

import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib


def png_size(raw):
    assert raw.startswith(b"\x89PNG\r\n\x1a\n")
    offset = 8
    chunks = []
    while offset < len(raw):
        length, tag = struct.unpack_from(">I4s", raw, offset)
        stop = offset + 8 + length
        assert stop + 4 <= len(raw)
        assert zlib.crc32(raw[offset + 4:stop]) == struct.unpack_from(">I", raw, stop)[0]
        chunks.append(tag)
        offset = stop + 4
    assert chunks[0] == b"IHDR" and b"IDAT" in chunks and chunks[-1] == b"IEND"
    return struct.unpack_from(">II", raw, 16)


def check(program, examples, folder):
    calls = 0

    def capture(name, width, theme, *extra, hint="light", code=0, filename=None, height=760, frames=2, src=None):
        nonlocal calls
        calls += 1
        dst = folder / (filename or f"view {calls}.png")
        src = src or examples / f"{name}.glide"
        original = src.read_bytes()
        before = dst.read_bytes() if dst.exists() else None
        args = [
            program, src, "--theme", theme, "--width", str(width), "--height", str(height),
            "--headless-render", dst, "--frames", str(frames), *extra,
        ]
        result = subprocess.run(
            args, capture_output=True, stdin=subprocess.DEVNULL, timeout=40,
            env=dict(os.environ, GLIDE_THEME=hint),
        )
        assert result.returncode == code, (calls, result.returncode, result.stderr[:400])
        assert src.read_bytes() == original
        if code:
            assert result.stderr
            assert (dst.read_bytes() if dst.exists() else None) == before
            return result.stderr
        assert before is None
        raw = dst.read_bytes()
        assert png_size(raw) == (width, height)
        return raw

    help_text = subprocess.run(
        [program, "--help"], capture_output=True, stdin=subprocess.DEVNULL, timeout=10
    )
    assert help_text.returncode == 0 and not help_text.stderr and b"Page Down" in help_text.stdout
    calls += 1
    for width in (320, 960):
        day = capture("harbour", width, "light", hint="dark")
        night = capture("harbour", width, "dark")
        assert day != night
        # Auto has its own button label, even when it resolves to Light.
        assert day == capture("harbour", width, "light")
        auto_day = capture("harbour", width, "auto", hint="light")
        assert auto_day == capture("harbour", width, "auto", hint="unknown")
        assert auto_day != capture("harbour", width, "auto", hint="dark")
        trial = capture("harbour", width, "light", "--preview", "tide", "4.5")
        assert day != trial
        capture("twin-gauges", width, "dark", "--scene", "later", "--preview", "west", "0")
        capture("gauges", width, "light", "--scene", "later", "--preview", "east", "4", "--compare")
        capture("loom", width, "light")

    # Rows hold still. The first frame has to be the last word on where they break, or they would move under a pointer (#182, #231). The library keeps
    # 1,024 widths of texts and goes over a frame at most four times. Four pages passed one of these limits when the viewer measured every beginning of a
    # row, or each row after the one before it: 64 things with a few words, a path through eight groups, three long captions, and that path beside a
    # caption (at 320 its last names stand below the picture). The 31 links between 32 long names held still then too. They are here because the same
    # code draws them now. "numbers" has what the viewer still measures: 120 different numbers in one word, above that path.
    words = "the harbour pump sends one record for every boat at the gate"
    full = "".join(f'n{i} = "{i} {words}"\n' for i in range(64)) + "".join(f"n{i} -> n{i + 32}\n" for i in range(8))
    groups = ("signal_mast", "pilot_station", "ice_hold", "tilting_platform", "cold_store", "utility_tunnel", "market_hall", "village")
    deep = "".join(f'{name} = "G" {{\n' for name in groups) + 'lower_deck = "T"\n' + "}\n" * len(groups)
    row = "the harbour pump sends one record for every boat"
    long = ['say "' + " ".join(f"{k}{i} {row}" for i in range(22)) + '"\n' for k in "abc"]
    links = "".join(f"n{i}_{'harbour_' * 6}pump -> n{i + 1}_{'harbour_' * 6}pump\n" for i in range(31))
    numbers = "x = 12.5 m\n" + "".join(f'say "{text}"\n' for text in ("harbour_gate_water_line={x}", ",".join(["{x}"] * 30), "the gate={x} and the harbour_gate_water_line={x} at noon", ",".join(f"{i} m" for i in range(120)))) + deep
    pages = {"full graph": full, "deep graph": deep, "captions": "".join(long), "deep graph and caption": long[0] + deep, "links": links, "numbers": numbers}
    drawn = set()
    for name, body in pages.items():
        page = folder / f"{name}.glide"
        page.write_text("glide 1\n" + body, encoding="utf-8")
        for width in (320, 1120):
            first, later = (capture(name, width, "light", height=1600, frames=n, src=page) for n in (1, 5))
            assert first == later, f"the rows of the {name} moved after the first frame at {width}"
            drawn.add(first)
    assert len(drawn) == 2 * len(pages)  # An empty page holds still too.
    # The shipped drawings moved as well, with a caption and a help line of one or two rows (#231).
    for name in ("gauges", "harbour", "twin-gauges"):
        for width in (320, 1120):
            first, later = (capture(name, width, "light", height=1600, frames=n) for n in (1, 5))
            assert first == later, f"the rows of {name} moved after the first frame at {width}"
    page = folder / "too many things.glide"
    page.write_text("glide 1\n" + "".join(f'n{i} = "N"\n' for i in range(65)), encoding="utf-8")
    assert b"It has 65 things in graphs. A window holds 64." in capture("too many", 320, "light", code=1, src=page)

    (folder / "existing.png").write_bytes(b"keep this data")
    refused = capture("shoot", 320, "light", filename="existing.png", code=3)
    assert refused.decode("utf-8").splitlines() == ["Capture failed. Choose a new PNG path and check the output directory."], refused
    capture("shoot", 319, "dark", code=2)
    capture("shoot", 320, "dark", "--preview", "height", "4.25", code=1)
    capture("shoot", 320, "dark", "--scene", "unknown", code=1)
    print(f"PASS  {calls} viewer invocations, both themes and widths, existing bytes preserved")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run the native viewer checks without -O.")
    with tempfile.TemporaryDirectory(prefix="glide-stills-") as directory:
        check(Path(sys.argv[1]).resolve(), Path(__file__).resolve().parents[1] / "examples", Path(directory))
