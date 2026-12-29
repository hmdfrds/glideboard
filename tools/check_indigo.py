"""Compare two authors' seam drawings with the same interval in centimetres."""

from collections import Counter
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
from check_print_view import EXAMPLES, Run
from indigo.captions import check_captions
from indigo.pixels import pixels, reject_changes
from indigo.print import plain, printed
from indigo.readings import EN, INKS, MS, GREY, edition, replace
from indigo.strip import check_strip
from indigo.trace import check_inputs, comparison, traced


QUESTION = ("--question", "reach", "change")
COMPARE = ("--compare", "reach", "change")


class Checks(Run):
    def __init__(self, viewer, cli, folder):
        super().__init__(viewer, cli, folder)
        self.commands = Counter()

    def invoke(self, data, *args):
        self.commands["viewer" if args[0] == self.viewer else args[1]] += 1
        return super().invoke(data, *args)

    def render(self, data, args, width, theme):
        p = self.invoke(data, self.cli, "render", self.path, *args, "--width", str(width), "--theme", theme)
        assert p.returncode == 0 and not p.stderr, (args, p.stderr[:300])
        assert set(self.folder.iterdir()) == {self.path}
        return p.stdout

    def picture(self, data, args, width, theme, value, inks=INKS):
        return pixels(self.capture(data, *args, width=width, height=1600, theme=theme), width, value, inks)


def languages(run, data, width, theme):
    tiles = []
    count = 0
    for caption, inks in ((EN, INKS), (MS, INKS), (MS, GREY)):
        source = edition(data, caption, inks)
        report = run.inspect(source, *COMPARE)
        traced(report, source, caption, 42, "some")
        comparison(report, 42, "change", [38])
        svg = run.render(source, COMPARE, width, theme)
        count += printed(svg, report, inks, theme, width)
        tiles.append(run.picture(source, QUESTION, width, theme, 42, inks))

    check_captions(run, data, width, theme, *tiles)
    for goal, value in (("all", 38), ("none", 47)):
        args = ("--question", "reach", goal, "--try", str(value))
        run.picture(data, args, width, theme, value)
    # Return to the starting seam in a fresh process after both previews.
    assert run.picture(data, QUESTION, width, theme, 42).rows == tiles[0].rows
    return count


def boundaries(run, data, width, theme):
    shorter = replace(data, b"loom 38 46", b"loom 38 45")
    report = run.inspect(shorter, *COMPARE)
    traced(report, shorter, EN, 42, "some", high=45)
    comparison(report, 42, "change", [38, 46], ["all"] + ["some"] * 7 + ["none", "none"])
    count = printed(run.render(shorter, COMPARE, width, theme), report, INKS, theme, width, tie=True)

    # Hold the seam fixed and change the evidence. The stitch must stay put
    # when the conclusion changes or when an observation is missing.
    for source, args, value, answer, key, low, high in (
        (data, ("--sample", "seam", "46"), 46, "some", "loom", 38, 46),
        (shorter, ("--sample", "seam", "46"), 46, "none", "loom", 38, 45),
        (data, ("--pick", "reading", "faded"), 42, "missing", "faded", None, 46),
    ):
        report = run.inspect(source, *args)
        traced(report, source, EN, value, answer, key, high, low, temporary=value == 46)
        plain(run.render(source, args, width, theme), report, INKS, theme, width)
        run.picture(source, args, width, theme, value)
    return count


def check(run):
    path = EXAMPLES / "indigo.glide"
    data = path.read_bytes()
    check_strip(run)
    check_inputs(run, data)
    reject_changes(run, data)
    rejected = 0
    for width in (320, 960):
        for theme in ("light", "dark"):
            rejected += languages(run, data, width, theme)
        rejected += boundaries(run, data, width, "light" if width == 320 else "dark")

    assert path.read_bytes() == data
    assert rejected == 112, rejected
    assert run.commands == {"inspect": 111, "render": 30, "viewer": 66}, run.commands
    print(f"PASS  {run.calls} commands, two seam drawings, three editions and {rejected} altered prints.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Run python tools/check_indigo.py PATH_TO_VIEWER PATH_TO_GLIDE.")
    with tempfile.TemporaryDirectory(prefix="glide-indigo-") as tmp:
        check(Checks(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(tmp)))
