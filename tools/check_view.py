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
            return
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

    # A full graph holds still. Its first frame has to be the last word on where the rows break, or they would move under a pointer. The viewer gets the
    # widths of texts from a store of 1,024, which 64 things with a few words each go beyond when every beginning of a row is measured (#182).
    full = folder / "full graph.glide"
    words = "the harbour pump sends one record for every boat at the gate"
    things = "".join(f'n{i} = "{i} {words}"\n' for i in range(64))
    full.write_text("glide 1\n" + things + "".join(f"n{i} -> n{i + 32}\n" for i in range(8)), encoding="utf-8")
    for width in (320, 960):
        first, later = (capture("full graph", width, "light", height=1600, frames=n, src=full) for n in (1, 5))
        assert first == later, f"the rows of a full graph moved after the first frame at {width}"

    (folder / "existing.png").write_bytes(b"keep this data")
    capture("shoot", 320, "light", filename="existing.png", code=3)
    capture("shoot", 319, "dark", code=2)
    capture("shoot", 320, "dark", "--preview", "height", "4.25", code=1)
    capture("shoot", 320, "dark", "--scene", "unknown", code=1)
    print(f"PASS  {calls} viewer invocations, both themes and widths, existing bytes preserved")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run the native viewer checks without -O.")
    with tempfile.TemporaryDirectory(prefix="glide-stills-") as directory:
        check(Path(sys.argv[1]).resolve(), Path(__file__).resolve().parents[1] / "examples", Path(directory))
