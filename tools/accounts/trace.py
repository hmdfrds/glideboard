"""Trace the two accounts from the supplied bytes and the requested selection."""

from copy import deepcopy
from functools import partial
import json
import re

from check_choices import check_table, span as at
from check_conditions import span, use
from check_sampling import require_mismatch


def _records(data, report, table, columns, pick, key, initial):
    """Resolve named and picked operands separately even when they share a cell."""
    assert f"pick {pick} from {table} at {initial}".encode() in data.splitlines()
    assert report["pick"] == dict(name=pick, key=key, initial=initial)
    token = rb'[ \t]+(_|"(?:\\.|[^"\\])*")'
    records, refs, values = {}, {}, {}
    for row in re.finditer(rb"(?m)^[ \t]*(\w+)" + token * 3 + rb"[ \t]*\r?$", data):
        name = row[1].decode()
        assert name not in records
        records[name] = [raw.decode() for raw in row.groups()[1:]]
        for i, field in enumerate(columns, 2):
            raw = row[i].decode()
            value = None if raw == "_" else json.loads(raw)
            cell = dict(key=name, column=field, span=at(data, row.start(i), raw))
            item = dict(cell=cell, value=value, kind="missing" if value is None else "text", unit="")
            refs[f"{table}.{name}.{field}"] = dict(item, source="row")
            if name == key:
                refs[f"{pick}.{field}"] = dict(item, source="pick")
                values[field] = value
    assert key in records
    check_table(data, report, table, columns, records)
    return values, refs


def _speaker(data, report, speaker):
    current = ("Lina", "Omar").index(speaker)
    statement = span(data, "drive speaker = 0 in 0..1 step 1")
    name = span(data, "speaker", statement["start"])
    domain = span(data, "0..1", name["end"])
    term = dict(name="speaker", span=name, statement=statement, unit="", uses=[],
                value=current, display=str(current))
    sample = report["sample"]
    assert sample["temporary"] is True and type(sample["current"]) in (int, float)
    assert sample == dict(name="speaker", span=name, unit="", initial=0, current=current,
                          input=str(current), low=0, high=1, step=1, steps=2, temporary=True, work=0,
                          reading=f"Model · speaker = {current} · {current + 1} of 2", terms=[term],
                          initial_span=span(data, "0", name["end"]), domain_span=domain,
                          step_span=span(data, "1", domain["end"])), "speaker"
    return dict(source="drive", kind="number", unit="", value=str(current),
                drive=dict(name="speaker", declaration=name))


def _decisions(data, report, refs, rules):
    def operand(token, site):
        if token == "0" or token.startswith('"'):
            return dict(source="literal", span=site, unit="", kind="number" if token == "0" else "text",
                        value=token if token == "0" else json.loads(token))
        result = dict(refs[token], span=site)
        if token == "speaker":
            result["drive"] = dict(result["drive"], span=site)
        return result

    decisions = {}
    for name, pairs in rules.items():
        text = f"test {name} = " + " and ".join(f"{a} == {b}" for a, b in pairs)
        assert text.encode() in data.splitlines()
        statement = span(data, text)
        definition = span(data, name, statement["start"] + len("test "))
        pos, comparisons = definition["end"], []
        for a, b in pairs:
            left = operand(a, span(data, a, pos))
            op = span(data, "==", left["span"]["end"])
            right = operand(b, span(data, b, op["end"]))
            pos = right["span"]["end"]
            x, y = left["value"], right["value"]
            result = "missing" if None in (x, y) else "yes" if x == y else "no"
            comparisons.append(dict(left=left, operator="==", operator_span=op, right=right, result=result))
        outcomes = {c["result"] for c in comparisons}
        result = "missing" if "missing" in outcomes else "no" if "no" in outcomes else "yes"
        decisions[name] = dict(name=name, span=definition, statement=statement,
                               comparisons=comparisons, result=result)
    assert report["decisions"] == list(decisions.values()), "decisions"
    return decisions


def _branches(data, report, decisions, sites):
    """Count fixed marks between calls and retain the first use of each missing test."""
    frame, = report["frames"]
    before, branches, notices = 0, [], {}
    assert frame["anchor_count"] == len(frame["anchors"]) == 0
    assert frame["mark_count"] == len(frame["marks"])
    assert frame["instance_count"] == len(frame["instances"])
    # Only the decisions use the table and the drive in these two drawings.
    assert all(i["uses"] == i["links"] == [] and "terms" not in i for i in frame["instances"])
    for fixed, path, rule, call, count in sites:
        before += fixed
        d = decisions[rule]
        choice = use(data, d["span"], rule, d["result"], path + " =", call, "omit")
        statement = span(data, f"{path} = if {rule} then {call} else omit")
        site = at(data, statement["start"], path)
        drawn = d["result"] == "yes"
        branches.append(dict(path=path, span=site, before=before, drawn=drawn, decision=choice))
        if d["result"] == "missing":
            notices.setdefault(rule, dict(text=f" Missing evidence for '{rule}'.",
                                          span=choice["span"], decision=choice))
        calls = [i for i in frame["instances"] if i["path"] == path]
        marks = [m for m in frame["marks"] if m["path"].startswith(path + ".")]
        if not drawn:
            assert not calls and not marks, path
            continue
        instance, = calls
        part = call.split("(")[0]
        assert instance["part"] == part and instance["span"] == site and instance["statement"] == statement
        assert instance["call"] == at(data, choice["chosen"]["start"], part)
        assert instance["definition"] == span(data, part, data.index(f"part {part}(".encode()) + 5)
        assert instance["parent"] == ""
        assert len(marks) == count and marks == frame["marks"][before:before + count]
        assert all(m["parent"] == path for m in marks)
        before += count
    assert frame["branches"] == branches, "branches"
    return list(notices.values())


def _sentence(data, refs, parts, choice=None):
    pos = choice["chosen"]["start"] + 1 if choice else data.index(b'say "') + 5
    words = []
    for token in parts:
        word = dict(text=token, span=at(data, pos, token))
        pos = word["span"]["end"]
        if token.startswith("{"):
            ref = refs[token[1:-1]]
            word.update(cell=ref["cell"], text="not recorded" if ref["value"] is None else ref["value"])
        if choice:
            word["decision"] = choice
        words.append(word)
    assert data[pos:pos + 1] == b'"'
    return words


def _caption(report, words):
    assert report["words"] == words, "words"
    assert report["caption"] == "".join(w["text"] for w in words)


def journey(data, report, key, speaker):
    out, back = '"Ferry on the way out?"', '"Ferry on the way back?"'
    ferry, walk = '"We took the ferry out."', '"No ferry back. We walked."'
    columns = dict(question=f"oneof({out},{back})", lina=f'oneof({ferry},{walk},"No ferry on the way out.")',
                   omar="text?")
    fields, refs = _records(data, report, "trip", columns, "leg", key, "back")
    refs["speaker"] = _speaker(data, report, speaker)
    lina = ("speaker", "0")
    decisions = _decisions(data, report, refs, {
        "lina": [lina],
        "ferry": [lina, ("leg.question", "trip.out.question"), ("leg.question", out), ("leg.lina", ferry)],
        "walk": [lina, ("leg.question", "trip.back.question"), ("leg.question", back), ("leg.lina", walk)],
    })
    # Bay and shore precede both routes.
    notices = _branches(data, report, decisions, [
        (42, "crossing", "ferry", "sail(brick) at (180,118)", 11),
        (0, "footpath", "walk", "trail(brick) at (180,118)", 25),
    ])
    d = decisions["lina"]
    choice = use(data, d["span"], "lina", d["result"], "say", '"Lina — {leg.lina}"', '"Omar — {leg.omar}"')
    words = _sentence(data, refs, ["{leg.question}", " The lines show the type of travel only."])
    words.append(dict(text=" ", span=choice["span"], decision=choice))
    words.extend(_sentence(data, refs, [speaker + " — ", "{leg." + speaker.lower() + "}"], choice))
    _caption(report, words + notices)
    return fields


def observation(data, report, key):
    dusk, night = '"A blue arc at dusk?"', '"A gold ring at midnight?"'
    denial, arc = '"No, I didn\'t see an arc."', '"Yes — a blue arc!"'
    ring = r'"My note says \"a gold ring\"."'
    columns = dict(question=f"oneof({dusk},{night})", observer='oneof("Mira","Ren")',
                   reply=f"oneof({denial},{ring},{arc})?")
    fields, refs = _records(data, report, "log", columns, "plate", key, "duskMira")
    assert "sample" not in report
    decisions = _decisions(data, report, refs, {
        "arc": [("plate.observer", '"Ren"'), ("plate.question", dusk), ("plate.reply", arc)],
        "ring": [("plate.observer", '"Mira"'), ("plate.question", night), ("plate.reply", ring)],
        "denial": [("plate.question", dusk), ("plate.reply", denial)],
    })
    # Four circles and 24 ticks, then two stars, two glints, the tower and the book.
    notices = _branches(data, report, decisions, [
        (28, "arch", "arc", "crescent() at (95,96)", 3),
        (0, "band", "ring", "halo() at (95,96)", 2),
        (24, "arcNote", "arc", "entry() at (251,155)", 3),
        (0, "ringNote", "ring", "entry() at (251,155)", 3),
        (0, "denialNote", "denial", "entry() at (251,155)", 3),
    ])
    words = _sentence(data, refs, ["{plate.question}", " ", "{plate.observer}", " — ", "{plate.reply}"])
    _caption(report, words + notices)
    return fields


def reject_borrowed_journey(data, report):
    """Keep Lina's outbound quotation and every visible mark unchanged."""
    check = partial(journey, key="out", speaker="Lina")
    bad = deepcopy(report)
    choice = bad["words"][-1]["decision"]
    choice["chosen"] = choice["else"]
    require_mismatch(check, data, bad, "words")

    bad = deepcopy(report)
    cell = bad["words"][-1]["cell"]
    wrong = span(data, '"We took the ferry out."')  # Same spelling in the choice declaration.
    assert wrong["end"] < cell["span"]["start"]
    cell["span"] = wrong
    require_mismatch(check, data, bad, "words")

    bad = deepcopy(report)
    bad["sample"]["current"] = 1
    require_mismatch(check, data, bad, "speaker")

    bad = deepcopy(report)
    drive = bad["decisions"][0]["comparisons"][0]["left"]["drive"]
    drive["declaration"] = drive["span"]
    require_mismatch(check, data, bad, "decisions")

    bad = deepcopy(report)
    bad["decisions"][1]["comparisons"][1]["right"]["source"] = "pick"
    require_mismatch(check, data, bad, "decisions")

    bad = deepcopy(report)
    hidden = bad["frames"][0]["branches"][1]["decision"]
    hidden["chosen"] = hidden["then"]
    require_mismatch(check, data, bad, "branches")


def reject_equal_denial(data, lina, omar):
    """Two identical quotes still have distinct owners and byte spans."""
    left, right = (r["words"][-1] for r in (lina, omar))
    assert left["text"] == right["text"] and left["cell"]["span"] != right["cell"]["span"]
    check = partial(journey, key="out", speaker="Omar")
    for field in ("column", "span"):
        bad = deepcopy(omar)
        bad["words"][-1]["cell"][field] = left["cell"][field]
        require_mismatch(check, data, bad, "words")


def reject_borrowed_observation(data, report):
    """Borrow only Mira's identical question while keeping Ren's reply and arc."""
    bad = deepcopy(report)
    cell = bad["decisions"][0]["comparisons"][1]["left"]["cell"]
    other = span(data, '"A blue arc at dusk?"', span(data, "  duskMira ")["end"])
    assert cell["key"] == "duskRen" and cell["span"] != other
    cell["span"] = other
    require_mismatch(partial(observation, key="duskRen"), data, bad, "decisions")
