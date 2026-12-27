"""Compare the compiled trial CLI with a fixed key for a fictional lock report."""

from decimal import Decimal
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

REPORT = Path(__file__).resolve().parents[1] / "examples/composition/lock-report.glide"
TRIAL = "glide-trial/1"
SVG = "{http://www.w3.org/2000/svg}"
CLAUSES = [
    ("canal.wait.time", "<", "canal.go.time"),
    ("canal.wait.level", "==", "canal.go.level"),
    ("canal.wait.gate", "==", '"shut"'),
    ("canal.go.gate", "==", '"open"'),
]
ANSWERS = {
    "yes": "Yes. The level matches and the gate changes from shut to open.",
    "no": "No. The two entries do not show that change.",
    "missing": "Missing evidence for 'held'.",
}
LEFT, RIGHT = "seal(teal) at left.centre", "seal(coral) at right.centre"


def span(data, text, after=0):
    token = text.encode()
    start = data.index(token, after)
    return dict(start=start, end=start + len(token), line=1 + data.count(b"\n", 0, start),
                column=start - data.rfind(b"\n", 0, start))


def use(data, definition, name, result, prefix, yes, no):
    start = span(data, f"{prefix} if {name} then {yes} else {no}")["start"]
    site = span(data, name, start + len(prefix) + 4)
    a = span(data, yes, site["end"])
    b = span(data, no, a["end"])
    return {"name": name, "span": site, "definition": definition, "result": result,
            "then": a, "else": b, "chosen": {"yes": a, "no": b, "missing": None}[result]}


def lock_trace(data, report, key, results):
    """Locate the row tokens independently, even if the same number occurs twice."""
    cells = {}
    for match in re.finditer(rb"(?m)^ +(\w+) +(\S+) +(\S+) +(\S+)\r?$", data):
        row = match[1].decode()
        if row not in ("enter", "wait", "go"):
            continue
        for i, (column, unit) in enumerate((("time", "min"), ("level", "m"), ("gate", "")), 2):
            token = match[i].decode()
            ref = dict(key=row, column=column, span=span(data, token, match.start(i)))
            if token == "_":
                kind, value = "missing", None
            elif unit:
                kind, value = "number", format(Decimal(token).normalize(), "f")
            else:
                kind, value = "text", json.loads(token)
            cells[f"canal.{row}.{column}"] = dict(source="row", cell=ref, unit=unit, kind=kind, value=value)

    statement = span(data, "test held = " + " and ".join(" ".join(c) for c in CLAUSES))
    definition = span(data, "held", statement["start"])
    verdict = "missing" if "missing" in results else "no" if "no" in results else "yes"
    comparisons = []
    pos = definition["end"]
    for (left, op, right), outcome in zip(CLAUSES, results):
        a = span(data, left, pos)
        operator = span(data, op, a["end"])
        b = span(data, right, operator["end"])
        pos = b["end"]
        rhs = (dict(source="literal", unit="", kind="text", value=json.loads(right))
               if right.startswith('"') else cells[right])
        comparisons.append(dict(operator=op, operator_span=operator, result=outcome,
                                left=dict(cells[left], span=a), right=dict(rhs, span=b)))
    assert report["decisions"] == [dict(name="held", span=definition, statement=statement,
                                        result=verdict, comparisons=comparisons)]
    assert report["pick"] == dict(name="visit", key=key, initial="enter")
    values = [cells[f"canal.{key}.{column}"]["value"] for column in ("time", "level", "gate")]
    time, level, gate = values
    level = "not recorded" if level is None else level + " m"
    prefix = (f"Selected visit — {time} min, {level}, gate {gate or 'not recorded'}. "
              "From wait to go, does the gate open later at the same level?")
    assert report["caption"] == prefix + " " + ANSWERS[verdict] == "".join(w["text"] for w in report["words"])
    reading = use(data, definition, "held", verdict, "say", json.dumps(ANSWERS["yes"]), json.dumps(ANSWERS["no"]))
    body = (reading["span"] if verdict == "missing" else
            span(data, ANSWERS[verdict], reading["chosen"]["start"]))
    assert [w for w in report["words"] if "decision" in w] == [
        dict(text=" ", span=reading["span"], decision=reading),
        dict(text=ANSWERS[verdict], span=body, decision=reading)]

    frame, = report["frames"]
    drawn = verdict != "missing"
    decision = use(data, definition, "held", verdict, "answer =", LEFT, RIGHT)
    assert frame["branches"] == [dict(path="answer", span=span(data, "answer"), before=11,
                                      drawn=drawn, decision=decision)]
    assert frame["mark_count"] == len(frame["marks"]) == (20 if drawn else 14)
    assert frame["instance_count"] == len(frame["instances"]) == (5 if drawn else 4)
    assert [a["path"] for a in frame["anchors"]] == ["left.centre", "right.centre"]
    marks = [m for m in frame["marks"] if m["parent"] == "answer"]
    calls = [c for c in frame["instances"] if c["path"] == "answer"]
    if not drawn:
        assert not marks and not calls
        return
    call, = calls
    x, ink, link = (116, "teal", "left.centre") if verdict == "yes" else (304, "coral", "right.centre")
    start = decision["chosen"]["start"]
    assert call["call"] == span(data, "seal", start) and call["origin"] == dict(x=x, y=129)
    assert call["links"] == [dict(path=link, span=span(data, link, start))]
    assert marks == frame["marks"][11:17] and [m["path"] for m in marks] == [
        "answer." + name for name in ("coin", "edge", "inside", "yard", "drop", "hull")]
    assert marks[0]["centre"] == call["origin"] and marks[0]["ink"]["name"] == ink
    assert marks[0]["ink"]["origin"] == span(data, ink, start)


def presentation(run, data, report, verdict):
    text = run("inspect", "-", "--text", data=data)
    action = "unavailable" if verdict == "missing" else "drawn"
    assert report["caption"] in text and f"Test held — {verdict}" in text
    assert f"answer — {action} · test held" in text
    for width, theme in (("320", "dark"), ("960", "light")):
        svg = run("render", "-", "--theme", theme, "--width", width, data=data)
        root = ET.fromstring(svg)
        visible = "".join(e.text or "" for e in root.findall(SVG + "text"))
        assert root.get("role") == "img" and root.get("aria-describedby") == "desc"
        desc = root.find(SVG + "desc")
        assert desc.get("id") == "desc" and report["caption"] in desc.text and report["caption"] in visible
        for outcome, sentence in ANSWERS.items():
            assert all((sentence in view) == (outcome == verdict) for view in (visible, desc.text, text))
        drawn = [e for e in root.iter() if e.get("data-path", "").startswith("answer.")]
        if verdict == "missing":
            assert not drawn
        else:
            assert len(drawn) == 6 and drawn[0].get("data-path") == "answer.coin"
            yes = verdict == "yes"
            colours = ("#72DED3", "#FFAC91") if theme == "dark" else ("#006967", "#A13F31")
            assert float(drawn[0].get("cx")) == (116 if yes else 304)
            assert drawn[0].get("fill") == colours[0 if yes else 1]


def omissions(run):
    """A picked cell and a temporary gauge setting can independently change the same test."""
    data = b'''glide trial 1
rows strips(width cm?) {
  slim 3
  broad 5
  unseen _
}
pick piece from strips at slim
drive gauge = 3 cm in 3..5 cm step 1 cm
test fits = piece.width <= gauge
part pin() {
  anchor tip = (0,-5)
  stem = line (0,0) (0,-5) stroke teal width 2
}
frame 40 20 fill paper {
  base = line (2,15) (38,15) stroke ink width 1
  badge = if fits then pin() at (20,15) else omit
}
say "Width {piece.width}. Gauge {gauge}."
say if fits then "Fits." else "Too wide."'''
    for key, value, setting, result in (("slim", "3", "3", "yes"), ("broad", "5", "3", "no"),
                                         ("broad", "5", "5", "yes"), ("unseen", None, "5", "missing")):
        args = ("-", "--pick", "piece", key, "--sample", "gauge", setting)
        report = run("inspect", *args, data=data)
        decision, = report["decisions"]
        assert decision["name"] == "fits" and decision["result"] == result
        comp, = decision["comparisons"]
        assert comp["operator"] == "<=" and comp["result"] == result
        cell = span(data, value or "_", span(data, "  " + key + " ")["end"])
        assert comp["left"] == dict(source="pick", unit="cm", kind="number" if value else "missing",
                                    value=value, span=span(data, "piece.width"),
                                    cell=dict(key=key, column="width", span=cell))
        operand = span(data, "gauge", comp["operator_span"]["end"])
        assert comp["right"] == dict(source="drive", unit="cm", kind="number", value=setting, span=operand,
                                     drive=dict(name="gauge", span=operand, declaration=span(data, "gauge")))
        branch, = report["frames"][0]["branches"]
        assert branch["drawn"] is (result == "yes")
        assert branch["decision"] == use(data, span(data, "fits"), "fits", result, "badge =", "pin() at (20,15)", "omit")
        if result == "yes":
            focus = run("inspect", *args, "--at", "1", "badge.tip", data=data)["frames"][0]
            assert focus["anchors"][0]["position"] == {"x": 20, "y": 10}
        else:
            # The branch itself remains addressable, even without a call or its children.
            focus = run("inspect", *args, "--at", "1", "badge", data=data)["frames"][0]
            assert focus["branches"] == [branch] and not any(focus[k] for k in ("marks", "instances", "anchors"))
            for path in ("badge.stem", "badge.tip"):
                run("inspect", *args, "--at", "1", path, data=data, error="unknown_occurrence")
            action = "omitted" if result == "no" else "unavailable"
            assert f"badge — {action} · test fits" in run("inspect", *args, "--text", data=data)
    invalid = data.replace(b"else omit\n", b"else omit\n  dot = circle badge.tip radius 1 fill ink\n")
    problem = run("inspect", "-", "--pick", "piece", "broad", data=invalid, error="conditional_anchor")
    assert problem["span"] == span(invalid, "badge.tip")


def check(program, folder):
    source = REPORT.read_bytes()
    path = folder / "River log.glide"
    path.write_bytes(source)

    def run(*args, data=b"", error=None):
        p = subprocess.run([program, *args], input=data, cwd=folder, capture_output=True, timeout=10)
        assert p.returncode == int(error is not None), (args, p.returncode, p.stderr[:300])
        assert not (p.stdout if error else p.stderr)
        assert path.read_bytes() == source and list(folder.iterdir()) == [path]
        if "--text" in args:
            return p.stdout.decode()
        if args[0] == "render" and not error:
            return p.stdout
        report = json.loads(p.stderr if error else p.stdout)
        assert report["schema"] == ("glide/1" if args[0] == "schema" else TRIAL)
        assert report["ok"] is (error is None)
        if error:
            assert not {"decisions", "frames", "table", "words", "caption"}.intersection(report)
            issue = report["diagnostics"][0]
            assert issue["code"] == error and issue["message"], issue
            return issue
        if args[0] != "schema":
            assert report["command"] == args[0] and report["bytes"] == len(data if args[1] == "-" else source)
        return report

    schema = run("schema")
    trial = schema["trial"]
    assert trial["read_only"] and trial["schema"] == TRIAL and not trial["writes_files"]
    assert (trial["max_tests"], trial["max_comparisons_per_test"]) == (32, 8)
    assert "missing" in trial["test"].lower() and "chosen" in trial["decisions"] and "drawn" in trial["branches"]
    assert trial["commands"]["inspect"]["flags"]["--at"]["args"] == ["FRAME", "PATH"]
    assert not {"test", "decisions", "branches"}.intersection(schema["rows"])

    original = run("inspect", path.name)
    lock_trace(source, original, "enter", ["yes"] * 4)
    presentation(run, source, original, "yes")
    assert run("check", path.name)["frames"][0]["mark_count"] == 20
    focused = run("inspect", path.name, "--at", "1", "answer.coin")
    assert focused["decisions"] == original["decisions"]
    assert focused["frames"][0]["branches"] == original["frames"][0]["branches"]
    assert focused["frames"][0]["marks"] == [original["frames"][0]["marks"][11]]

    def verify(data, expected, key="enter"):
        result = run("inspect", "-", "--pick", "visit", key, data=data)
        lock_trace(data, result, key, expected.split())
        return result

    lower = source.replace(b'4 4 "shut"', b'4 3.5 "shut"')
    negative = verify(lower, "yes no yes yes")
    presentation(run, lower, negative, "no")
    verify(lower.replace(b'5 4 "open"', b'5 3.500 "open"'), "yes yes yes yes", "go")
    verify(source.replace(b'5 4 "open"', b'3 4 "open"'), "no yes yes yes")
    verify(source.replace(b'5 4 "open"', b'4 4 "open"'), "no yes yes yes")
    verify(source.replace(b'4 4 "shut"', b'4 4 "open"'), "yes yes no yes")
    verify(source.replace(b'5 4 "open"', b'5 4 "shut"'), "yes yes yes no")
    verify(source.replace(b'5 4 "open"', b'5 _ "open"'), "yes missing yes yes", "go")
    missing = source.replace(b'5 4 "open"', b'3 _ "open"')
    unknown = verify(missing, "no missing yes yes")
    presentation(run, missing, unknown, "missing")
    both = source.replace(b'4 4 "shut"', b'4 4 _').replace(b'5 4 "open"', b'5 4 "shut"')
    verify(both, "yes yes missing no", "wait")

    lines = source.splitlines(keepends=True)
    go, = [line for line in lines if line.strip().startswith(b"go ")]
    lines.remove(go)
    removed = b"".join(lines)
    problem = run("inspect", "-", data=removed, error="test_row")
    assert problem["span"] == span(removed, "go", span(removed, "canal.go.time")["start"])
    lines.insert(next(i for i, line in enumerate(lines) if line.strip().startswith(b"enter ")), go)
    moved = b"\xef\xbb\xbf" + b"".join(lines).replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    changed = verify(moved, "yes yes yes yes", "go")
    assert [r["key"] for r in changed["table"]["rows"]] == ["go", "enter", "wait"]
    assert run("inspect", path.name) == original and REPORT.read_bytes() == source
    omissions(run)
    print("PASS  Condition evidence, branch choices, omissions, restored inputs and accessible SVG readings.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_conditions.py PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-conditions-") as temp:
        check(Path(sys.argv[1]).resolve(), Path(temp))
