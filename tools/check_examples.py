"""Follow examples/README.md from each question to its answer, with the built programs.

Issue #67. The guide is the only list of questions with their files and settings. This check
runs what the guide says and lets the reports fill in the answers of example_answers.py.
docs/verification.md records why it works this way and what it cannot show.
"""
import ast
from copy import deepcopy
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
from typing import NamedTuple
from xml.etree import ElementTree

sys.dont_write_bytecode = True
from check_questions import reject
from check_view import png_size
from example_answers import ANSWERS, NUMBERS, OPEN, ROW, record, spelled, words
from static_svg import NS, static_svg

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "examples" / "README.md"
KEY = ROOT / "tools" / "example_answers.py"
PICTURES = ROOT / "docs" / "design" / "pictures"
KITE = "composition/kite.glide"
QUESTION = "--compare coverage change"
# More marks than one desktop frame can draw (docs/readme-examples.md, "Choose a view").
OVERSIZED = {"readme/bakery.glide", "readme/supper.glide"}
# The pictures in the guide that the CLI can draw again, with the command from their own page.
# The guide has to show each in the section of its file, or link it in the row of its file.
DRAWN = {
    "lock-wait.svg": ("observations/lock.glide", "--pick now wait", "--width 960"),
    "loom-station-2.svg": ("composition/weave-room.glide", "--sample station 2", "--frame 1 672 428"),
    "readme/bakery-49-light.svg": ("readme/bakery.glide", "--sample depth 49", "--width 1000"),
    "readme/supper-light.svg": ("readme/supper.glide", OPEN, "--width 1000"),
}
# Sentences outside the tables about the two kinds of ink. `inks` checks them on the exports.
INKS = (
    "Named inks such as `paper` and `ink` in the Reed Room change with the theme.",
    "such as those of Moonwell Nursery keep the colour that is written in the file.",
)


# Every other line of a table is a row.
HEADING = ("| Question | Drawing | Try | Answer |", "|---|---|---|---|")


class Row(NamedTuple):
    question: str
    file: str
    setting: str
    answer: str
    header: str


def require(condition, reason, *details):
    """Stop with a fixed reason, which the controls compare. The details say where, as the cause in the traceback."""
    if not condition:
        raise AssertionError(reason) from ValueError(*details)


def rows(text):
    """Read the tables. Each section names the first line that its files begin with."""
    found = []
    start, *sections = re.split(r"^## ", text, flags=re.M)
    require("|" not in start, "a table without a section")
    for section in sections:
        headers = re.findall(r"^These files begin with \[`([^`]+)`\]", section, flags=re.M)
        lines = [line for line in section.splitlines() if "|" in line and line not in HEADING]
        require(len(headers) == bool(lines), "a section without one reader", section.splitlines()[0])
        for line in lines:
            match = re.fullmatch(r"\| ([^|]+) \| \[[^]|]+\]\(([^)|]+\.glide)\) \| (?:`([^`|]+)`|—) \| ([^|]+) \|", line)
            require(match, "a broken row", line)
            question, file, setting, answer = match.groups()
            answer = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", answer)
            found.append(Row(question, file, setting or OPEN, answer, headers[0]))
    return found


def open_values(sentence):
    """A value in the key itself could be wrong in the guide as well. "One" and "no" are also ordinary words, so a reviewer reads those."""
    numbers = "|".join(NUMBERS[1:])
    fixed = rf"\d|`|\b(No|(?i:yes|perhaps|{numbers}))\b"
    require(not re.search(fixed, sentence.replace("`{}`", "")), "a value that no report fills in", sentence)


def read_values(key):
    """A plain constant in a blank would say the same for every report. A reviewer still reads longer ways to write one."""
    for node in ast.walk(ast.parse(key)):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "given":
            values = node.args[1:]
        elif isinstance(node, ast.Lambda) and isinstance(node.body, (ast.List, ast.Tuple)):
            values = node.body.elts
        else:
            continue
        require(not any(isinstance(value, ast.Constant) for value in values), "a value that no report fills in", node.lineno)


def inventory(found, sources):
    """One row for each drawing, and facts for each sentence of its answer."""
    files = [row.file for row in found]
    require(len(set(files)) == len(files), "a drawing with two rows", sorted({f for f in files if files.count(f) > 1}))
    require(set(sources) <= set(files), "a drawing without a row", sorted(set(sources) - set(files)))
    require(set(files) <= set(sources), "a row without a drawing", sorted(set(files) - set(sources)))
    questions = [row.question for row in found]
    require(sorted(questions) == sorted(ANSWERS), "a question without facts", sorted(set(questions) ^ set(ANSWERS)))
    for sentences in ANSWERS.values():
        for sentence, *_ in sentences:
            open_values(sentence)
    for row in found:
        shape = " ".join(sentence for sentence, *_ in ANSWERS[row.question])
        require(re.fullmatch(".+".join(map(re.escape, shape.split("{}"))), row.answer), "an answer without facts", row.question, shape)
        require(sources[row.file].decode("utf-8-sig").splitlines()[0] == row.header, "the wrong reader", row.file, row.header)


def in_place(text):
    """Each picture and each pair of commands belongs to a drawing of its own section, a linked picture to its row."""
    shown = []
    for section in re.split(r"^## ", text, flags=re.M)[1:]:
        files = re.findall(r"\]\(([^)#]+\.glide)\)", section)
        for file in re.findall(r"^glide(?:view| inspect) examples/(\S+)", section, flags=re.M):
            require(file in files, "commands for a drawing of another section", file)
        for line in section.splitlines():
            for name in re.findall(r"\]\(\.\./docs/design/pictures/([^)]+\.svg)\)", line):
                require(name in DRAWN, "a picture that is not drawn again", name)
                file, setting, _ = DRAWN[name]
                if line.startswith("|"):
                    require(f"]({file}) | " + (f"`{setting}`" if setting else "—") + " |" in line, "a picture of another drawing", name, line)
                else:
                    require(file in files, "a picture of another drawing", name, file)
                shown.append(name)
    require(sorted(shown) == sorted(DRAWN), "a picture that the guide does not show")


def local_links(text):
    """Follow each link as GitHub does, where the case of a name counts, also on Windows."""
    urls = re.findall(r"\]\(([^)]+)\)", text)
    for url in urls:
        name, _, anchor = url.partition("#")
        target = GUIDE.parent
        for part in name.split("/"):
            if part == "..":
                target = target.parent
            else:
                require(target.is_dir() and part in {p.name for p in target.iterdir()}, "a broken link", url)
                target = target / part
        require(target.is_file() and ROOT in target.parents, "a broken link", url)
        if anchor:
            titles = re.findall(r"^#+ (.+)$", target.read_text(encoding="utf-8"), flags=re.M)
            require(anchor in {re.sub(r"[^\w -]", "", t.lower()).replace(" ", "-") for t in titles}, "a broken section link", url)
    return urls


def unechoed(report):
    """Without the key, the input and the preview that repeat the request. They are no evidence of what was read."""
    report = {k: v for k, v in report.items() if k not in ("pick", "sample")}
    if "bindings" in report:
        report["bindings"] = [{k: v for k, v in b.items() if k != "value" or not b["temporary"]} for b in report["bindings"]]
    return report


def drawn(report):
    """What a reader sees of a report. It is equal for a setting that the file has already."""
    return report["panels"] if "panels" in report else (report["frames"], report["caption"])


class Programs:
    """The two programs, started with the words of the guide. Sources must keep their bytes."""

    def __init__(self, viewer, cli, folder):
        self.viewer, self.cli, self.folder = viewer, cli, folder
        self.sources = {p.relative_to(GUIDE.parent).as_posix(): p.read_bytes() for p in GUIDE.parent.rglob("*.glide")}
        self.reports, self.calls = {}, dict(cli=0, viewer=0)

    def start(self, kind, program, arguments):
        self.calls[kind] += 1
        return subprocess.run([program, *arguments], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, timeout=60)

    def ask(self, file, setting, verb="inspect"):
        """One report. A refusal is a report as well, with its code."""
        key = (file, setting, verb)
        if key not in self.reports:
            run = self.start("cli", self.cli, [verb, "examples/" + file, *shlex.split(setting)])
            require(run.returncode in (0, 1) and not (run.stderr if run.returncode == 0 else run.stdout), "no single report", key, run)
            report = json.loads(run.stderr if run.returncode else run.stdout)
            require(report["ok"] is (run.returncode == 0), "a report against its exit code", key, run)
            self.reports[key] = report
        return self.reports[key]

    def inspect(self, file, setting):
        report = self.ask(file, setting)
        require(report["ok"], "a refused setting", file, setting, report)
        return report

    def svg(self, file, setting, size, theme="light"):
        run = self.start("cli", self.cli, ["render", "examples/" + file, *shlex.split(setting), "--theme", theme, *size.split()])
        require(run.returncode == 0 and not run.stderr, "a refused export", file, setting, run.stderr)
        return run.stdout

    def still(self, file, setting, code=0):
        """One picture without a window. A refusal must explain itself and leave no file."""
        target = self.folder / "still.png"
        run = self.start("viewer", self.viewer, ["examples/" + file, *shlex.split(setting), "--theme", "light", "--width", "960",
                                                "--height", "1200", "--headless-render", str(target), "--frames", "2"])
        require(run.returncode == code, "the wrong exit of the viewer", file, setting, run)
        if code:
            require(run.stderr.strip() and not any(self.folder.iterdir()), "a file after a refusal", file, setting, run)
            return run.stderr.decode("utf-8")
        raw = target.read_bytes()
        target.unlink()
        require(png_size(raw) == (960, 1200), "the wrong picture size", file, setting)
        return raw


def supported(row, inspect):
    """Let the reports of the linked file fill in the answer, and hold the guide against it."""
    said = []
    for sentence, *readings in ANSWERS[row.question]:
        filled = []
        for setting, read in readings:
            report = unechoed(inspect(row.file, row.setting if setting == ROW else setting))
            try:
                values = read(report)
            except (LookupError, ValueError, TypeError, ZeroDivisionError) as error:
                # The reading needs a mark or record that this drawing does not have.
                raise AssertionError("an unsupported answer") from ValueError(row.file, setting, sentence, repr(error))
            require(values is not False, "an unsupported answer", row.file, setting, sentence)
            filled += [] if values is True else values
        require(len(filled) == sentence.count("{}"), "an unsupported answer", row.file, sentence, filled)
        said.append(sentence.format(*filled))
    require(" ".join(said) == row.answer, "an unsupported answer", row.file, " ".join(said), row.answer)


def tell_apart(found, inspect):
    """The answer of a row must fail on each other drawing for the same reader, and on the file without the setting."""
    others = unselected = same = 0
    for row in found:
        for other in found:
            if other.file == row.file or other.header != row.header:
                continue

            def elsewhere(_file, setting):
                return inspect(other.file, OPEN if setting == OPEN else other.setting)

            reject("an unsupported answer", supported, row, elsewhere)
            others += 1
        if row.setting == OPEN:
            continue
        if drawn(inspect(row.file, row.setting)) == drawn(inspect(row.file, OPEN)):
            same += 1  # The row spells out what the file selects by itself.
            continue

        def ignored(file, setting):
            return inspect(file, OPEN if setting == row.setting else setting)

        reject("an unsupported answer", supported, row, ignored)
        unselected += 1
    return others, unselected, same


def changed(still, original):
    require(still != original, "a setting without effect")


def commands(text):
    """The guide prints pairs: the viewer, then the CLI with the same file and setting."""
    blocks = re.findall(r"^```sh\n(.*?)^```$", text, flags=re.S | re.M)
    pairs = []
    for block in blocks:
        match = re.fullmatch(r"glideview examples/(\S+) (.+)\nglide inspect examples/(\S+) (.+)\n", block)
        require(match, "a broken command pair", block)
        file, viewer, same_file, cli = match.groups()
        require(file == same_file and viewer.replace("--question", "--compare") == cli, "a pair of two readings", block)
        pairs.append((file, viewer, cli))
    require(len(pairs) == text.count("```") // 2, "a command outside a pair")
    return pairs


def painted(data):
    """Each mark of an export with its paint. The page and the title follow the theme in every file."""
    return {e.get("data-path"): ElementTree.tostring(e) for e in static_svg(data).iter() if e.get("data-path")}


def inks(light, dark, fixed):
    """Either every mark keeps its paint in the other theme, or every mark changes it."""
    require(light and list(light) == list(dark), "the wrong marks")
    require({light[path] == dark[path] for path in light} == {fixed}, "the wrong kind of ink")


def prose(text, programs):
    """The sentences around the tables: one refusal, the two nearest answers and the two kinds of ink."""
    unknown = "--pick now noon"
    refused = programs.ask("observations/lock.glide", unknown)
    require(not refused["ok"], "the wrong refusal")

    reports = programs.inspect(KITE, QUESTION), programs.inspect(KITE, "--pick view yard " + QUESTION)
    here, there = map(record, reports)
    park, yard = (report["comparison"] for report in reports)
    table = {r["value"]: r["result"] for r in park["rows"]}
    low, high = park["nearest"]
    require(park["complete"] and (table[low], table[high]) == ("all", "none"), "the wrong nearest settings")
    left, = yard["nearest"]
    require(yard["checked"] == park["checked"] and {r["value"]: r["result"] for r in yard["rows"]}[high] != "none", "the wrong nearest settings")
    for sentence, *values in (
        ("The lock has no key `{}`, so `{}` is refused with `{}`.", unknown.split()[-1], unknown, refused["diagnostics"][0]["code"]),
        ("Both check all {} settings.", spelled(park["checked"])),
        ("At the {} the ribbon starts at {} m.", here, park["current"]),
        ("The [nearest changes](../docs/compare-settings.md) are **{} m**, where every height reaches it, "
         "and **{} m**, where none does. Both are {} steps away.", low, high, spelled(park["distance"])),
        ("Choose `{}` and ask again: only {} m is left, because that kite can fly at {} m.", there, left, high),
    ):
        open_values(sentence)
        require(text.count(sentence.format(*values)) == 1, "changed prose without a check", sentence, values)
    for sentence in INKS:
        require(text.count(sentence) == 1, "changed prose without a check", sentence)
    # The viewer offers the same answers. It refuses any other --try (docs/preview-question.md).
    asked = "--question coverage change"
    tries = [programs.still(KITE, f"{asked} --try {value}") for value in park["nearest"]]
    changed(*tries)
    programs.still(KITE, f"--pick view yard {asked} --try {left}")
    refusal = programs.still(KITE, f"--pick view yard {asked} --try {high}", code=1)
    require(f"Nearest {left} m" in refusal, "the wrong refusal")

    for file, setting, fixed in (("composition/weave-room.glide", "--sample station 2", False),
                                 ("composition/rain-collector.glide", OPEN, True)):
        inks(*(painted(programs.svg(file, setting, "--frame 1 672 540", theme)) for theme in ("light", "dark")), fixed)


def exports(found, programs):
    """Each setting as SVG with its words, and the pictures of the guide byte for byte."""
    for row in found:
        root = static_svg(programs.svg(row.file, row.setting, "--width 1000"))
        report = programs.inspect(row.file, row.setting)
        said = root.findtext(NS + "desc")
        names = words(report) or [n["path"][-1] for n in report["panels"][0]["nodes"]]
        for name in [names] if isinstance(names, str) else names:
            require(name in said, "an export without its words", row.file, name)
    for name, (file, setting, size) in DRAWN.items():
        require(programs.svg(file, setting, size) == (PICTURES / name).read_bytes(), "a stale picture", name)


def oversized(refusal):
    require(re.fullmatch(r"Prints unavailable\. Frame \d+ has too many marks for the desktop viewer\. "
                         r"Export this setting with 'glide render' to see all of it\.\s*", refusal), "the wrong refusal", refusal)


def stills(found, programs):
    """Each setting in the viewer. This shows that it opens and responds, not that it draws correctly."""
    for row in found:
        if row.file in OVERSIZED:
            oversized(programs.still(row.file, row.setting, code=1))
            continue
        still = programs.still(row.file, row.setting)
        if row.setting != OPEN and drawn(programs.inspect(row.file, row.setting)) != drawn(programs.inspect(row.file, OPEN)):
            changed(still, programs.still(row.file, OPEN))


def controls(text, found, programs):
    """Change one thing in the guide or in a report. Each must stop at its own check."""
    def edit(old, new):
        require(text.count(old) >= 1, "a control without its target")
        return text.replace(old, new, 1)

    def swap(first, second):
        a, b = f"]({first})", f"]({second})"
        require(text.count(a) == text.count(b) == 1, "a control without its target")
        return text.replace(a, "](here)").replace(b, a).replace("](here)", b)

    def index(changed_text):
        inventory(rows(changed_text), programs.sources)

    def follow(changed_text):
        index(changed_text)
        for row in rows(changed_text):
            supported(row, programs.inspect)

    line = next(line for line in text.splitlines() if "](tree.glide)" in line)
    lock, loom = (next(line for line in text.splitlines(True) if line.startswith("![") and name in line)
                  for name in ("lock-wait.svg", "loom-station-2.svg"))
    lock_report, crank = (next(row for row in found if row.file == f"composition/{name}.glide") for name in ("lock-report", "crank"))

    def wrong_record(file, setting):
        """A CLI that repeats the requested key but reads another record."""
        report = deepcopy(programs.inspect(file, setting))
        if setting == lock_report.setting:
            other = programs.inspect(file, "--pick visit wait")
            report.update(caption=other["caption"], frames=other["frames"])
        return report

    def first_drawing(file, setting):
        """A CLI that repeats the requested input and says it in the caption, but draws the file as written."""
        report = deepcopy(programs.inspect(file, setting))
        report["frames"] = programs.inspect(file, OPEN)["frames"]
        return report

    cases = [
        ("a drawing without a row", index, text.replace(line + "\n", "")),
        ("a drawing with two rows", index, text.replace(line, line + "\n" + line)),
        ("a question without facts", index, edit("What comes between seed and tree?", "What follows the seed?")),
        ("an answer without facts", index, edit("| The sprout. |", "| It is the sprout. |")),
        ("an unsupported answer", follow, edit("At minute 14, when", "At minute 15, when")),
        ("an unsupported answer", follow, edit("| No. Each task", "| Yes. Each task")),
        ("an unsupported answer", follow, edit("| The sprout. |", "| The root. |")),
        ("an unsupported answer", follow, edit("of six tables", "of seven tables")),
        *(("a value that no report fills in", open_values, sentence)
          for sentence in ("At minute 5.", "The way `back`.", "No.", "At {} cm, yes.", "Six arms are recorded.")),
        ("a value that no report fills in", read_values, 'lambda r: given(cells(r, "back")["omar"] is None, "back")'),
        ("a value that no report fills in", read_values, 'lambda r: ["back"]'),
        ("a broken row", index, text.replace(line, line + "\n " + line.replace("tree.glide", "tree.glide#x"))),
        ("a broken row", index, text.replace(line, line + "\n" + line.strip("| "))),
        ("a table without a section", index, line + "\n" + text),
        ("a row without a drawing", inventory, found, {k: v for k, v in programs.sources.items() if k != "tree.glide"}),
        ("a broken row", index, edit("[Growth](tree.glide)", "Growth (tree.glide)")),
        ("a broken link", local_links, edit("](tree.glide)", "](trees.glide)")),
        ("a broken link", local_links, edit("](../docs/board.md)", "](../docs/Board.md)")),
        ("a broken section link", local_links, edit("#which-scenes-change", "#which-scene-changes")),
        # Every path is still there in these swaps.
        ("the wrong reader", follow, swap("loom.glide", "composition/garden.glide")),
        ("an unsupported answer", follow, swap("loom.glide", "tree.glide")),
        ("an unsupported answer", follow, swap("readme/jobs.glide", "readme/jobs-lint.glide")),
        ("an unsupported answer", follow, swap("composition/garden.glide", "composition/weave.glide")),
        ("an unsupported answer", follow, edit("| `--pick now go` |", "| `--pick now wait` |")),
        ("a refused setting", follow, edit("| `--pick now go` |", "| `--pick now noon` |")),
        ("a refused setting", follow, edit("| `--preview height 7` |", "| `--pick now go` |")),
        ("an unsupported answer", supported, lock_report, wrong_record),
        ("an unsupported answer", supported, crank, first_drawing),
        ("a picture of another drawing", in_place, swap("../docs/design/pictures/lock-wait.svg", "../docs/design/pictures/loom-station-2.svg")),
        ("a picture of another drawing", in_place, swap("../docs/design/pictures/readme/bakery-49-light.svg",
                                                        "../docs/design/pictures/readme/supper-light.svg")),
        ("a picture that the guide does not show", in_place, "".join(
            {lock: 2 * lock, loom: ""}.get(line, line) for line in text.splitlines(True))),
        ("commands for a drawing of another section", in_place, text.replace("examples/observations/lock.glide", "examples/tree.glide")),
        ("a pair of two readings", commands, edit("--question coverage change", "--question coverage all")),
        ("changed prose without a check", prose, edit("**46 m**", "**47 m**"), programs),
        ("the wrong refusal", oversized, "Prints unavailable. Cannot show the complete drawing here."),
        # One mark of two behaves differently from the sentence.
        ("the wrong kind of ink", inks, {"a": b"1", "b": b"2"}, {"a": b"1", "b": b"3"}, True),
        ("the wrong kind of ink", inks, {"a": b"1", "b": b"2"}, {"a": b"1", "b": b"3"}, False),
    ]
    for reason, check, *args in cases:
        reject(reason, check, *args)
    still = programs.still("harbour.glide", OPEN)
    reject("a setting without effect", changed, still, programs.still("harbour.glide", OPEN))
    return len(cases) + 1


def check(viewer, cli, folder):
    text = GUIDE.read_text(encoding="utf-8")
    programs = Programs(viewer, cli, folder)
    found = rows(text)
    inventory(found, programs.sources)
    read_values(KEY.read_text(encoding="utf-8"))
    urls = local_links(text)
    in_place(text)
    for row in found:
        checked = programs.ask(row.file, OPEN, "check")
        require(checked["ok"] and checked["bytes"] == len(programs.sources[row.file]), "the wrong source", row.file)
        supported(row, programs.inspect)
    others, unselected, same = tell_apart(found, programs.inspect)
    pairs = commands(text)
    for file, viewer_words, cli_words in pairs:
        programs.inspect(file, cli_words)
        programs.still(file, viewer_words)
    prose(text, programs)
    exports(found, programs)
    stills(found, programs)
    refused = controls(text, found, programs)
    for name, data in programs.sources.items():
        require((GUIDE.parent / name).read_bytes() == data, "a changed source", name)
    print(f"PASS  {len(found)} questions, {len(urls)} links, {len(pairs)} command pairs, "
          f"{others} other drawings and {unselected} unselected readings told apart, {same} default settings, "
          f"{programs.calls['cli']} CLI and {programs.calls['viewer']} viewer calls, {refused} controls.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Run python tools/check_examples.py VIEWER CLI with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-guide-") as directory:
        check(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(directory))
