"""Sample the real pinned renderer after each host prefix."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from check_rows_view import png_size, rgb_rows


def check(program, folder):
    teal, red = bytes.fromhex("086653"), bytes.fromhex("D4493A")
    pictures = []
    for flags, witness in [((), red), (("--separate",), teal), ((), red)]:
        def run(*args):
            return subprocess.run([program, *args], stdin=subprocess.DEVNULL, capture_output=True,
                                  cwd=folder, timeout=45)
        result = run(*flags)
        assert result.returncode == 0 and not result.stderr, (flags, result.stderr)
        raw = result.stdout
        assert not list(folder.iterdir())
        assert png_size(raw) == (960, 240)
        rows = list(rgb_rows(raw))

        def sample(x, y, colour):
            # Check a square around each witness, away from the painted edges.
            for row in rows[y-1:y+2]:
                for i in range(x-1, x+2):
                    pixel = row[3*i:3*i+3]
                    assert max(abs(a - b) for a, b in zip(pixel, colour)) <= 4, (flags, x, y, pixel, colour)

        # Centre the explanation under the strip without moving any witness.
        header = [x for x in range(960)
                  if any(row[x * 3] < 130 for row in rows[48:94])]
        assert header and header[0] > 120 and abs(header[0] + header[-1] - 959) <= 8, flags
        sample(825, 26, witness)
        for x, colour in [(160, teal), (480, teal), (800, red)]:
            sample(x, 136, colour)
            sample(x, 116, teal)
            sample(x - 80, 136, red)
        refused = run("--unknown")
        assert refused.returncode == 2 and not refused.stdout and refused.stderr and not list(folder.iterdir())
        pictures.append(raw)
    assert pictures[0] != pictures[1] and pictures[0] == pictures[2]
    print("PASS  Both host histories, late content, ordered stroke control, replay and file exclusion.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_order.py PATH_TO_ORDER_PROOF with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-order-") as temp:
        check(Path(sys.argv[1]).resolve(), Path(temp))
