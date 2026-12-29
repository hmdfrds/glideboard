"""A plain answer key shared by the guide, CLI and two authored drawings."""

import json
from pathlib import Path

from check_print_view import rgb_rows
from check_questions import reject

from . import pixels


FERRY = "We took the ferry out."
WALK = "No ferry back. We walked."
REFUSAL = "No ferry on the way out."
JOURNEY = {
    "out": ("Ferry on the way out?", FERRY, REFUSAL),
    "back": ("Ferry on the way back?", WALK, None),
}
DUSK = "A blue arc at dusk?"
NIGHT = "A gold ring at midnight?"
DENIAL = "No, I didn't see an arc."
ARC = "Yes — a blue arc!"
LOG = {
    "duskMira": (DUSK, "Mira", DENIAL, None),
    "duskRen": (DUSK, "Ren", ARC, "arch"),
    "nightMira": (NIGHT, "Mira", 'My note says "a gold ring".', "band"),
    "nightRen": (NIGHT, "Ren", None, None),
}
MISSING = "not recorded"


def _match(lines, expected, reason):
    assert lines == expected, reason


def guide():
    """Swapping just the column names must fail even with both answers intact."""
    path = Path(__file__).resolve().parents[2] / "docs/accounts.md"
    lines = path.read_text(encoding="utf-8").splitlines()
    def table(rows):
        return ["| " + " | ".join("**No account recorded**" if item is None else item for item in row)
                + " |" for row in rows]

    observed = {(q, who): answer for q, who, answer, _ in LOG.values()}
    for names, answers in [
        (("Lina", "Omar"), list(JOURNEY.values())),
        (("Mira", "Ren"), [(q, observed[q, "Mira"], observed[q, "Ren"]) for q in (DUSK, NIGHT)]),
    ]:
        header, = table([("Question", *names)])
        assert lines.count(header) == 1
        start = lines.index(header)
        expected = [header, "|---|---|---|", *table(answers)]
        actual = lines[start:start + 4]
        _match(actual, expected, "guide key")
        swapped, = table([("Question", *reversed(names))])
        reject("guide key", _match, [swapped, *actual[1:]], expected, "guide key")


def quoted(value):
    return MISSING if value is None else json.dumps(value, ensure_ascii=False)


def text_reading(run, data, args, report, fields):
    proc = run.invoke(data, run.cli, "inspect", run.path, *args, "--text")
    assert proc.returncode == 0 and not proc.stderr, proc.stderr[:300]
    lines = proc.stdout.decode().splitlines()
    prefix = f"Selected  {args[1]} = {args[2]}  •  "
    details = "  ·  ".join(f"{name} = {quoted(value)}" for name, value in fields.items())
    expected = ["Composition  •  1 frames", prefix + details]
    if "speaker" in args:
        n = int(args[-1])
        expected.append(f"Model · speaker = {n} · {n + 1} of 2")
    expected.append(report["caption"])
    actual = lines[:len(expected)]
    _match(actual, expected, "text account")
    actions = []
    for branch in report["frames"][0]["branches"]:
        choice = branch["decision"]
        action = "drawn" if branch["drawn"] else "unavailable" if choice["chosen"] is None else "omitted"
        actions.append(f"  {branch['path']} — {action} · test {choice['name']}")
    shown = [line for line in lines if " · test " in line]
    _match(shown, actions, "text routes")
    if args[2] == "back" and args[-1] == "1":
        reject("text routes", _match, [*shown, "  crossing — drawn · test ferry"], actions, "text routes")
    if args[1:3] == ("leg", "out"):
        swapped = lines[1].replace("lina =", "L =").replace("omar =", "lina =").replace("L =", "omar =")
        assert all(quoted(fields[k]) in swapped for k in ("lina", "omar"))
        reject("text account", _match, [actual[0], swapped, *actual[2:]], expected, "text account")


def caption_proof(run, data, args, width, theme, png, tile, report, speaker, reply):
    """Render the independently checked reading literally, then challenge each end."""
    before = data[:data.index(b'say "')]
    caption = report["caption"]
    missing = args[1] == "plate" and reply is None
    if missing:
        # Notices are supplied by missing art rules. They are part of the literal
        # in this control, so omit the five already absent calls in the copy.
        branches = report["frames"][0]["branches"]
        assert len(branches) == 5 and not any(b["drawn"] for b in branches)
        assert before.count(b" = if ") == 5
        before = b"".join(line for line in before.splitlines(True) if b" = if " not in line)

    def render(words):
        source = before + b"say " + quoted(words).encode() + b"\n"
        return run.capture(source, *args, width=width, height=1500, theme=theme)

    fixed = render(caption)
    assert fixed == png or list(rgb_rows(fixed)) == tile.rows, (args, width, theme, "literal reading")

    wrong = {"Lina": "Omar", "Omar": "Lina", "Mira": "Miro", "Ren": "Rex"}[speaker]
    words = reply if reply is not None else MISSING
    # Match the advances in these strings so a line break cannot stand in for visible ink.
    altered = words[:-1] + {".": ",", "!": "?", "d": "x"}[words[-1]]
    changes = [caption.replace(speaker + " — ", wrong + " — "), caption.replace(words, altered)]
    if missing:
        changes.append(caption[:-1] + ",")
        if width == 320:
            # At 18 points the last line grows from 260.64 to 273.78 in a
            # 268-point column. Locate the drawing anew after the extra line.
            moved = pixels.observatory(render(caption[:-1] + "!"), width, None, False)
            assert moved.top > tile.top, "longer notice did not move the page"
    for changed in changes:
        assert changed != caption
        rows = list(rgb_rows(render(changed)))
        # Typography can move within a line. A change to the actual drawing
        # or a shifted page would be a useless witness for a visible caption.
        top = int(tile.top)
        assert rows[:top] != tile.rows[:top] and rows[top:] == tile.rows[top:], (args, width, theme, changed)
