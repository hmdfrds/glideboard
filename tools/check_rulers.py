"""Exercise the ruler study with the compiled reader and real SVG exports."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from rulers import bars, cells, contrast, ink, limits, palette, readings

JOURNEYS = Path(__file__).parent / "rulers" / "journeys.glide"


class Comparison:
    def __init__(self, program, folder):
        self.program = program
        self.folder = folder
        self.calls = self.exports = self.failures = self.controls = 0

    def call(self, data, verb, *flags, error=None):
        args = [self.program, verb, "-", *flags]
        result = subprocess.run(args, cwd=self.folder, input=data, capture_output=True, timeout=15)
        self.calls += 1
        assert result.returncode == int(error is not None), (verb, flags, result.stderr[:400])
        assert not (result.stdout if error else result.stderr), (verb, flags)
        assert not any(self.folder.iterdir()), (verb, flags)
        if not error and verb == "render":
            assert result.stdout.startswith(b"<svg ")
            self.exports += 1
            return result.stdout
        if not error and "--text" in flags:
            return result.stdout.decode("utf-8").splitlines()

        report = json.loads(result.stderr if error else result.stdout)
        header = data.removeprefix(b"\xef\xbb\xbf").splitlines()[0]
        schema = {b"glide rows 1": "glide-rows/1", b"glide trial 1": "glide-trial/1"}[header]
        assert report["schema"] == schema and report["ok"] is (error is None), report
        if error:
            assert report["diagnostics"][0]["code"] == error, (error, report)
            assert not {"words", "frames", "table", "swatches"}.intersection(report)
            self.failures += 1
        else:
            assert report["command"] == verb and report["bytes"] == len(data)
        return report

    def inspect(self, data, *flags):
        return self.call(data, "inspect", *flags)

    def render(self, data, width, theme, *flags):
        return self.call(data, "render", "--width", str(width), "--theme", theme, *flags)

    def refuse(self, data, code, verb, *flags):
        return self.call(data, verb, *flags, error=code)

    def broken(self, check, reason, *args):
        """A wrong answer must fail at the intended assertion."""
        try:
            check(*args)
        except AssertionError as exc:
            assert str(exc) == reason, (check.__name__, exc, reason)
            self.controls += 1
        else:
            raise AssertionError(f"{check.__name__} missed {reason}")


def check(run):
    source = JOURNEYS.read_bytes()
    limits.check()
    cells.check(run, source)
    bars.check(run, source)
    readings.check(run, source)
    ink.check(run)
    palette.check(run)
    contrast.check(run)
    assert source == JOURNEYS.read_bytes()
    print(f"Ruler study checked {run.calls} commands including {run.exports} SVGs and "
          f"{run.failures} refusals. Caught {run.controls} altered results.")
    print("PASS  Journey scales, keyed readings, paint origins, contrast and print legends.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_rulers.py PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-rulers-") as work:
        check(Comparison(Path(sys.argv[1]).resolve(), Path(work)))
