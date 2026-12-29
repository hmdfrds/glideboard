"""Compare two authors' seam drawings with the same interval in centimetres."""

from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
from check_print_view import EXAMPLES, Run
from check_questions import reject
from indigo.captions import check_captions, check_endpoint
from indigo.pixels import pixels, reject_changes
from indigo.print import fixed_inks, plain, printed
from indigo.readings import EN, INKS, MS, GREY, edition, replace
from indigo.strip import check_strip
from indigo.trace import check_inputs, comparison, traced


QUESTION = ("--question", "reach", "change")
COMPARE = ("--compare", "reach", "change")


def diagnostic(result, code):
    assert result["schema"] == "glide-trial/1" and result["ok"] is False
    assert set(result) == {"schema", "ok", "diagnostics"}, "partial answer on refusal"
    first = result["diagnostics"][0]
    assert first["code"] == code, first
    return first


class Checks(Run):
    def __init__(self, viewer, cli, folder):
        super().__init__(viewer, cli, folder)
        self.commands = Counter()

    def invoke(self, data, *args):
        self.commands["viewer" if args[0] == self.viewer else args[1]] += 1
        return super().invoke(data, *args)

    def refusal(self, data, verb, code, *args):
        p = self.invoke(data, self.cli, verb, self.path, *args)
        assert p.returncode == 1 and not p.stdout and set(self.folder.iterdir()) == {self.path}
        result = json.loads(p.stderr)
        first = diagnostic(result, code)
        reject("partial answer on refusal", diagnostic, dict(result, nearest=["38"]), code)
        return first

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
    restored = replace(data, b"faded _ 46", b"faded 38 45")
    args = ("--pick", "reading", "faded", *COMPARE)
    report = run.inspect(restored, *args)
    traced(report, restored, EN, 42, "some", "faded", high=45)
    comparison(report, 42, "change", [38, 46], ["all"] + ["some"] * 7 + ["none", "none"])
    count = printed(run.render(restored, args, width, theme), report, INKS, theme, width, tie=True)

    # The nearest seam is unchanged but 47 is no longer a matching row.
    grey = edition(data, MS, GREY)
    args = ("--compare", "reach", "all")
    report = run.inspect(grey, *args)
    traced(report, grey, MS, 42, "some")
    comparison(report, 42, "all", [38])
    count += printed(run.render(grey, args, width, theme), report, GREY, theme, width, guarantee=True)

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
        tile = run.picture(source, args, width, theme, value)
        if value == 46:
            check_endpoint(run, source, width, theme, high, tile)
    return count


def check(run):
    path = EXAMPLES / "indigo.glide"
    data = path.read_bytes()
    check_strip(run)
    check_inputs(run, data)
    reject_changes(run, data)
    # A theme colour in the flowers escapes even if all six swatches are grey.
    tint = replace(edition(data, MS, GREY), b"stroke midnight width 57", b"stroke teal width 57")
    reject("unexpected cloth ink", fixed_inks, run.inspect(tint), GREY)
    rejected = 0
    for width in (320, 960):
        for theme in ("light", "dark"):
            rejected += languages(run, data, width, theme)
        rejected += boundaries(run, data, width, "dark" if width == 320 else "light")

    assert path.read_bytes() == data
    assert rejected == 336, rejected
    assert run.commands == {"inspect": 115, "render": 32, "viewer": 73}, run.commands
    print(f"PASS  {run.calls} commands, two seam drawings, three editions and {rejected} altered prints.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Run python tools/check_indigo.py PATH_TO_VIEWER PATH_TO_GLIDE.")
    with tempfile.TemporaryDirectory(prefix="glide-indigo-") as tmp:
        check(Checks(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(tmp)))
