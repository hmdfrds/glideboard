"""Follow an exact reply through inspection, print and the native viewer."""

from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
from accounts import pixels, trace
from accounts.borrowed import borrowed
from accounts.print import printed, reject_print_changes
from accounts.readings import (ARC, DENIAL, DUSK, FERRY, JOURNEY, LOG, MISSING, REFUSAL, WALK,
                               caption_proof, guide, text_reading)
from check_conditions import span
from check_print_view import EXAMPLES, Run
from check_questions import reject


VIEWS = [(w, t) for w in (320, 960) for t in ("light", "dark")]
NARROW, WIDE = (320, "dark"), (960, "light")


class Checks(Run):
    def __init__(self, viewer, cli, folder):
        super().__init__(viewer, cli, folder)
        self.commands = Counter()
        self.rejections = Counter()

    def invoke(self, data, *args):
        kind = "png" if args[0] == self.viewer else "text" if "--text" in args else args[1]
        self.commands[kind] += 1
        return super().invoke(data, *args)

    def inspect(self, data, *args):
        report = super().inspect(data, *args)
        assert report["command"] == "inspect" and report["bytes"] == len(data)
        return report

    def render(self, data, args, report, fields, view, *, challenge=False, erased=False):
        width, theme = view
        p = self.invoke(data, self.cli, "render", self.path, *args, "--width", str(width), "--theme", theme)
        assert p.returncode == 0 and not p.stderr, p.stderr[:300]
        printed(p.stdout, report, width, theme, fields, erased=erased)
        if challenge:
            self.rejections.update(reject_print_changes(p.stdout, report, width, theme, fields))

    def still(self, data, args, view):
        width, theme = view
        return self.capture(data, *args, width=width, height=1500, theme=theme)


def replace(data, before, after):
    assert data.count(before) == 1, before
    return data.replace(before, after)


def rows(data, keys, reverse, swap=None):
    """Edit only the named rows. Leave allowed choices and drawing rules alone."""
    lines = data.splitlines(keepends=True)
    ids = []
    for key in keys:
        i, = [i for i, line in enumerate(lines) if line.lstrip().startswith((key + " ").encode())]
        ids.append(i)
    if swap:
        a, b = (json.dumps(word, ensure_ascii=False).encode() for word in swap)
        i, j = ids
        lines[i] = replace(lines[i], a, b)
        lines[j] = replace(lines[j], b, a)
    if reverse:
        # A comment between two rows stays on its own line in either order.
        ids.sort()
        for i, row in zip(ids, [lines[j] for j in reversed(ids)]):
            lines[i] = row
    return b"".join(lines)


def routes(run, original):
    # Read each altered answer against the original key as well as its new source.
    matching = {}
    for swap, expected in [(None, (0, 0)), ((FERRY, WALK), (4, 4)), ((REFUSAL, WALK), (0, 4))]:
        wrong_answer = wrong_quote = 0
        for reverse in (False, True):
            data = rows(original, JOURNEY, reverse, swap)
            for key, (question, lina, omar) in JOURNEY.items():
                for index, (name, truth) in enumerate([("Lina", lina), ("Omar", omar)]):
                    args = "--pick", "leg", key, "--sample", "speaker", str(index)
                    report = run.inspect(data, *args)
                    fields = trace.journey(data, report, key, name)
                    quote = fields[name.lower()]
                    substitutions = dict(zip(swap, reversed(swap))) if swap else {}
                    assert fields == dict(question=question, lina=substitutions.get(lina, lina),
                                          omar=substitutions.get(omar, omar))
                    wrong_answer += (quote == FERRY) != (truth == FERRY)
                    wrong_quote += quote != truth
                    route = {FERRY: "crossing", WALK: "footpath"}.get(truth) if quote == truth else None
                    branches = report["frames"][0]["branches"]
                    assert [b["path"] for b in branches if b["drawn"]] == ([route] if route else [])
                    assert report["caption"] == (f"{question} The lines show the type of travel only. "
                                                  f"{name} — {quote if quote is not None else MISSING}")
                    if swap and truth == quote:
                        continue
                    text_reading(run, data, args, report, fields)
                    standard = not swap and not reverse
                    if standard and key == "out" and index == 0:
                        trace.reject_borrowed_journey(data, report)
                    for view in VIEWS if standard else [NARROW if reverse else WIDE]:
                        width, theme = view
                        run.render(data, args, report, fields, view, challenge=standard)
                        png = run.still(data, args, view)
                        tile = pixels.journey(png, width, route)
                        if standard and key == "out":
                            if index == 0:
                                matching[view] = png
                            else:
                                pixels.reject_stale_route(matching.pop(view), png, width)
                        if standard:
                            caption_proof(run, data, args, width, theme, png, tile, report, name, quote)
        assert (wrong_answer, wrong_quote) == expected
    assert not matching


def false_crossing(run, original):
    # Extend only the amber trim. Omar still denies the ferry and neither
    # route is drawn, but now a line joins the landings just above their centres.
    data = replace(original, b"(32,2) stroke amber", b"(250,2) stroke amber")
    args = "--pick", "leg", "out", "--sample", "speaker", "1"
    report = run.inspect(data, *args)
    fields = trace.journey(data, report, "out", "Omar")
    assert fields["omar"] == REFUSAL and report["caption"].endswith(f"Omar — {REFUSAL}")
    assert not any(b["drawn"] for b in report["frames"][0]["branches"])
    for view in VIEWS:
        reject("jetty crosses bank", run.render, data, args, report, fields, view)
        png = run.still(data, args, view)
        reject("obstructed water", pixels.journey, png, view[0], None)


def journey_controls(run, original):
    marked = replace(original, b"\n  back ", b"\n  # Keep this comment.\n  back ")
    reversed_once = rows(marked, JOURNEY, True)
    assert reversed_once != marked and rows(reversed_once, JOURNEY, True) == marked

    # No quotation can support travel when attached to the opposite question.
    for reverse in (False, True):
        questions = [row[0] for row in JOURNEY.values()]
        data = rows(original, JOURNEY, reverse, questions)
        for key, other in (("out", "back"), ("back", "out")):
            report = run.inspect(data, "--pick", "leg", key, "--sample", "speaker", "0")
            fields = trace.journey(data, report, key, "Lina")
            assert fields["question"] == JOURNEY[other][0] and fields["lina"] == JOURNEY[key][1]
            assert not any(b["drawn"] for b in report["frames"][0]["branches"])

    replies = []
    for value in (None, MISSING):
        anchor = b'"No ferry back. We walked." '
        token = b"_" if value is None else json.dumps(value).encode()
        data = replace(original, anchor + b"_", anchor + token)
        args = "--pick", "leg", "back", "--sample", "speaker", "1"
        report = run.inspect(data, *args)
        fields = trace.journey(data, report, "back", "Omar")
        assert fields["omar"] == value
        text_reading(run, data, args, report, fields)
        run.render(data, args, report, fields, NARROW)
        pixels.journey(run.still(data, args, NARROW), 320, None)
        replies.append(report["caption"])
    assert replies[0] == replies[1] and replies[0].endswith("Omar — not recorded")

    line, = [line for line in original.splitlines() if line.strip().startswith(b"out ")]
    equal = replace(original, line, replace(line, FERRY.encode(), REFUSAL.encode()))
    answers = []
    for index, speaker in enumerate(("Lina", "Omar")):
        args = "--pick", "leg", "out", "--sample", "speaker", str(index)
        report = run.inspect(equal, *args)
        fields = trace.journey(equal, report, "out", speaker)
        assert fields["lina"] == fields["omar"] == REFUSAL
        assert report["caption"].endswith(f"{speaker} — {REFUSAL}")
        assert not any(b["drawn"] for b in report["frames"][0]["branches"])
        text_reading(run, equal, args, report, fields)
        run.render(equal, args, report, fields, NARROW)
        pixels.journey(run.still(equal, args, NARROW), 320, None)
        answers.append(report)
    trace.reject_equal_denial(equal, *answers)

    invalid = replace(original, line, replace(line, b'ferry out."', b'ferry out"'))
    p = run.invoke(invalid, run.cli, "check", run.path)
    assert p.returncode == 1 and not p.stdout
    error = json.loads(p.stderr)
    assert error["schema"] == "glide-trial/1" and error["ok"] is False
    assert not {"frames", "words", "table", "caption"}.intersection(error)
    problem = error["diagnostics"][0]
    assert problem["code"] == "unknown_choice" and problem["message"]
    assert problem["span"] == span(invalid, '"We took the ferry out"')


def observation(run, data, key, expected, views, *, standard=False, erased=False):
    question, speaker, reply, sky = expected
    args = "--pick", "plate", key
    report = run.inspect(data, *args)
    fields = trace.observation(data, report, key)
    assert fields == dict(question=question, observer=speaker, reply=reply)
    if standard and key == "duskRen":
        trace.reject_borrowed_observation(data, report)
    drawn = [b["path"] for b in report["frames"][0]["branches"] if b["drawn"]]
    assert drawn == {ARC: ["arch", "arcNote"], DENIAL: ["denialNote"], None: [],
                     LOG["nightMira"][2]: ["band", "ringNote"]}[reply]
    notices = "" if reply is not None else "".join(f" Missing evidence for '{r}'." for r in ("arc", "ring", "denial"))
    assert report["caption"] == f"{question} {speaker} — {reply or MISSING}{notices}"
    text_reading(run, data, args, report, fields)
    for view in views:
        width, theme = view
        run.render(data, args, report, fields, view, challenge=standard, erased=erased)
        png = run.still(data, args, view)
        tile = pixels.observatory(png, width, sky, reply is not None, erased=erased)
        if standard and sky == "band":
            pixels.reject_filled_ring(png, width)
        if standard:
            caption_proof(run, data, args, width, theme, png, tile, report, speaker, reply)


def observatory(run, original):
    for reverse in (False, True):
        data = rows(original, LOG, reverse)
        for key, entry in LOG.items():
            observation(run, data, key, entry, [NARROW] if reverse else VIEWS, standard=not reverse)

    borrowed(run, original)
    # Repeat the earlier trap with all answers now owned by their observation.
    for reply in (None, DENIAL):
        token = "_" if reply is None else json.dumps(reply)
        entry = f'  fog "{DUSK}" "Ren" {token}\n'.encode()
        anchor = b"}\npick plate"
        fog = replace(original, anchor, entry + anchor)
        row, = [s for s in fog.splitlines() if s.strip().startswith(b"duskRen ")]
        denied = replace(fog, row, replace(row, ARC.encode(), DENIAL.encode()))
        for data in (fog, denied):
            observation(run, data, "fog", (DUSK, "Ren", reply, None), [(320, "light"), NARROW])
            current = LOG["duskRen"] if data == fog else (DUSK, "Ren", DENIAL, None)
            observation(run, data, "duskRen", current, [WIDE])

    last = b"last = line (-21,10) (6,10) stroke midnight width 3"
    erased = replace(original, last, last.replace(b"midnight", b"ivory"))
    observation(run, erased, "duskMira", LOG["duskMira"], [WIDE], erased=True)


def check(run):
    guide()
    quay, hill = EXAMPLES / "quay.glide", EXAMPLES / "observatory.glide"
    trip, log = quay.read_bytes(), hill.read_bytes()
    routes(run, trip)
    journey_controls(run, trip)
    false_crossing(run, trip)
    observatory(run, log)
    # Each of eight readings has two widths and two themes. The crowded first
    # line applies at 320 in both themes, and the ring occurs in one reading.
    assert run.rejections == {
        "visible account": 32, "described account": 32, "visible line": 32, "overlay": 32,
        "clipped words": 16, "obstructed glass": 16, "obstructed water": 8,
        "visible mark": 12, "band.centre": 4,
    }, run.rejections
    assert run.commands == {"inspect": 54, "text": 37, "render": 77, "png": 171, "check": 1}, run.commands
    assert trip == quay.read_bytes() and log == hill.read_bytes()
    rejected = sum(run.rejections.values())
    print(f"PASS  {run.calls} commands, two accounts, {rejected} altered prints and the borrowed sky.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Run python tools/check_accounts.py PATH_TO_VIEWER PATH_TO_GLIDE.")
    with tempfile.TemporaryDirectory(prefix="glide-accounts-") as tmp:
        check(Checks(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(tmp)))
