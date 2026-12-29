"""Authoring error control. The old sky borrows Ren's answer from another row."""

from xml.etree import ElementTree as ET

from check_art_svg import NS, PALETTE, page
from check_conditions import span, use


QUESTION = "A blue arc at dusk?"
DENIAL = "No, I didn't see an arc."
YES = "Yes — a blue arc!"
ARGS = "--pick", "plate", "fog", "--sample", "speaker", "1"

# Restore only the old table, rules and reading. Share the actual artwork.
OLD = r'''glide trial 1
rows log(question oneof("A blue arc at dusk?","A gold ring at midnight?"), mira oneof("No, I didn't see an arc.","My note says \"a gold ring\"."), ren oneof("Yes — a blue arc!","No, I didn't see an arc.")?) {
  dusk  "A blue arc at dusk?"      "No, I didn't see an arc." DUSK
  night "A gold ring at midnight?" "My note says \"a gold ring\"." _
  fog   "A blue arc at dusk?"      "No, I didn't see an arc." FOG
}
pick plate from log at dusk
drive speaker = 0 in 0..1 step 1
test mira = speaker == 0
test arc = speaker == 1 and plate.question == log.dusk.question and plate.question == "A blue arc at dusk?" and log.night.question == "A gold ring at midnight?" and log.dusk.ren == "Yes — a blue arc!"
test ring = speaker == 0 and plate.question == log.night.question and plate.question == "A gold ring at midnight?" and plate.mira == "My note says \"a gold ring\"."
test denial = speaker == 0 and plate.question == log.dusk.question and plate.question == "A blue arc at dusk?" and plate.mira == "No, I didn't see an arc."
'''
READING = '''say "{plate.question}"
say if mira then "Mira — {plate.mira}" else "Ren — {plate.ren}"
'''


def _token(reply):
    return "_" if reply is None else f'"{reply}"'


def _references(data, report, key, reply):
    """Find Ren's field after Mira's even when the two denials are identical."""
    row, = [r for r in report["table"]["rows"] if r["key"] == key]
    after = span(data, "  " + key + " ")["end"]
    refs = {}
    for column, value in (("question", QUESTION), ("mira", DENIAL), ("ren", reply)):
        site = span(data, _token(value), after)
        assert not data[after:site["start"]].strip(b" \t")
        cell, = [c for c in row["cells"] if c["column"] == column]
        assert cell == dict(column=column, span=site, spelling=_token(value), value=value,
                            kind="missing" if value is None else "text", unit="")
        refs[column] = dict(key=key, column=column, span=site)
        after = site["end"]
    return refs


def _trace(data, report, fog, dusk):
    assert report["pick"] == dict(name="plate", key="fog", initial="dusk")
    assert (report["sample"]["name"], report["sample"]["input"]) == ("speaker", "1")
    selected = _references(data, report, "fog", fog)
    fixed = _references(data, report, "dusk", dusk)
    question, reply = [w for w in report["words"] if "cell" in w]
    assert question["cell"] == selected["question"] and question["text"] == QUESTION
    assert reply["cell"] == selected["ren"] and reply["span"] == span(data, "{plate.ren}")
    assert reply["decision"] == use(data, span(data, "mira", data.index(b"test mira")), "mira", "no",
                                    "say", '"Mira — {plate.mira}"', '"Ren — {plate.ren}"')
    assert reply["text"] == (fog or "not recorded")
    caption = f"{QUESTION} Ren — {fog or 'not recorded'}"
    assert report["caption"] == caption == "".join(w["text"] for w in report["words"])

    arc, = [d for d in report["decisions"] if d["name"] == "arc"]
    same = arc["comparisons"][1]
    assert same["left"]["cell"] == selected["question"] and same["right"]["cell"] == fixed["question"]
    result = "yes" if dusk == YES else "no"
    last = arc["comparisons"][-1]
    assert last["left"] == dict(source="row", cell=fixed["ren"], span=span(data, "log.dusk.ren"),
                                kind="text", unit="", value=dusk)
    assert last["right"]["value"] == YES and last["result"] == arc["result"] == result
    frame, = report["frames"]
    drawn = [b["path"] for b in frame["branches"] if b["drawn"]]
    assert drawn == (["arch", "arcNote"] if dusk == YES else [])
    for path, call in (("arch", "crescent() at (95,96)"), ("arcNote", "entry() at (251,155)")):
        branch, = [b for b in frame["branches"] if b["path"] == path]
        assert branch["decision"] == use(data, arc["span"], "arc", result, path + " =", call, "omit")


def _printed(svg, report, theme, fog, drawn):
    page(svg, report, 320, theme)
    root = ET.fromstring(svg)
    frame, = root.findall(NS + "g")
    lines = root.findall(NS + "text")
    hidden = {"display", "visibility", "style", "opacity", "stroke-opacity", "fill-opacity"}
    assert all(hidden.isdisjoint(n.attrib) for n in (root, *lines, *frame.iter()))
    text = [n for n in lines if n.get("font-size") in ("20", "15", "18")]
    assert all(n.get("fill") == PALETTE[theme]["ink"] for n in text)
    row = f'question = "{QUESTION}"  ·  mira = "{DENIAL}"  ·  ren = {_token(fog) if fog else "not recorded"}'
    assert "".join(n.text for n in text) == "log · plate = fog" + row + "Model · speaker = 1 · 2 of 2" + report["caption"]
    names = [n.get("data-path") for n in frame.iter() if n.get("data-path", "").startswith(("arch.", "arcNote."))]
    assert names == (["arch.bow", "arch.left", "arch.right", "arcNote.first", "arcNote.second", "arcNote.last"]
                     if drawn else [])
    # The bow crosses (95, 123) inside the lens. The blue tower curve is much thinner.
    bows = [(p.get("data-path"), p.get("d")) for p in frame.iter(NS + "path")
            if p.get("stroke") == "#63CDFF" and float(p.get("stroke-width")) == 12]
    assert bows == ([("arch.bow", "M55 91 Q95 155 135 91")] if drawn else [])


def borrowed(run, original):
    art = original[original.index(b"swatch midnight"):original.index(b'say "{plate.question}')]
    for fog in (None, DENIAL):
        source = OLD.replace("FOG", _token(fog))
        assert source.count("DUSK") == 1
        for dusk in (YES, DENIAL):
            data = source.replace("DUSK", _token(dusk)).encode() + art + READING.encode()
            report = run.inspect(data, *ARGS)
            _trace(data, report, fog, dusk)
            for theme in ("light", "dark"):
                p = run.invoke(data, run.cli, "render", run.path, *ARGS, "--theme", theme, "--width", "320")
                assert p.returncode == 0 and not p.stderr, p.stderr
                _printed(p.stdout, report, theme, fog, dusk == YES)
