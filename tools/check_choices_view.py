"""Compare the sea star's visible arm tips to each named record."""
import math
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
from check_print_view import EXAMPLES, Probe, Run, close, rgb
from check_rows_view import rgb_rows


def check(run):
    path = EXAMPLES / "field-guide.glide"
    source = path.read_bytes()
    water, reef = rgb("103D4C"), rgb("EC6544")
    for key, arms, diameter in (("dawn", 5, "17.5 cm"), ("noon", 6, "not recorded"), ("dusk", 7, "23 cm")):
        args = () if key == "noon" else ("--pick", "star", key)
        report = run.inspect(source, *args)
        assert report["pick"]["key"] == key
        assert report["caption"].startswith(f"Sea star with {arms} arms. Diameter — {diameter}.")
        frame, = report["frames"]
        points = [m for m in frame["marks"] if m["path"].endswith(".point")]
        assert len(points) == arms
        for width, theme in ((960, "light"), (320, "dark")):
            image = run.capture(source, *args, width=width, height=1220, theme=theme)
            k = min((width - 48) / 400, 540 / 240)
            p = Probe(list(rgb_rows(image)), (width - 400*k)/2, k, 400, 240, water)
            assert close(p.at(123, 120), rgb("FFE6C0"))
            for i, tip in enumerate(points):
                theta = math.tau*i/arms
                x, y = 123 + 80*math.sin(theta), 120 - 80*math.cos(theta)
                assert tip["path"] == f"animal.arm[{i}].point"
                assert math.dist((x, y), (tip["centre"]["x"], tip["centre"]["y"])) < .001
                assert close(p.at(x, y), reef, 20), (key, width, i)
                # The midpoint between tips is open water, away from the pebbles.
                mid = theta + math.pi/arms
                assert close(p.at(123 + 70*math.sin(mid), 120 - 70*math.cos(mid)), water, 20)
    run.capture(source.replace(b'"Rock"  "Under', b'"Rokc"  "Under'), refused=1)
    run.capture(source.replace(b"arms number", b"arms number?").replace(b"dawn  5", b"dawn  _"), refused=1)
    assert source == path.read_bytes()
    print(f"PASS  {run.calls} checks, six native sea stars, optional readings and two rejected records.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Run python tools/check_choices_view.py PATH_TO_VIEWER PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-choices-") as folder:
        check(Run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(folder)))
