"""Check selected and unselected observations through the compiled Glide CLI."""

from decimal import Decimal
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

GUIDE = Path(__file__).resolve().parents[1] / "examples/composition/field-guide.glide"
TRIAL = "glide-trial/1"
ROWS = "glide-rows/1"
SVG = "{http://www.w3.org/2000/svg}"

# Expected declarations and spellings are independent of the returned model.
POOL = {"arms": "number", "diameter": "cm?", "ground": 'oneof("Rock","Sand","Kelp")?', "note": "text?"}
STARS = {
    "dawn": ("5", "17.5", '"Rock"', '"Under a ledge"'),
    "noon": ("6", "_", '"Kelp"', "_"),
    "dusk": ("7", "23", "_", '"Near the channel"'),
}
BOLTS = {"note": "text?", "fringe": "cm?", "face": 'oneof("warp","weft")?'}
FABRIC = {
    "plain": ('""', "+0.000", '"warp"'),
    "dyed": ('"_"', "_", '"weft"'),
    "worn": ("_", "8", "_"),
    "silk": ('"絹 <tag> & {bolt.face}"', "2", '"warp"'),
}
CLOTH = """\ufeffglide trial 1
# Échantillons
rows bolts(note text?, fringe cm?, face oneof("warp","weft")?) {
  plain "" +0.000 "warp"
  dyed "_" _ "weft"
  worn _ 8 _
  silk "絹 <tag> & {bolt.face}" 2 "warp"
}
pick bolt from bolts at dyed
drive roll = 0.25 m in 0..1 m step 0.25 m
let edge = 2 + roll/1 m
frame 20 20 fill paper {
  pin = circle (edge,10) radius 1 fill ink
}
say "Fringe {bolt.fringe}. Face {bolt.face}. Note {bolt.note}. Roll {roll}."
""".rstrip().replace("\n", "\r\n").encode()


def span(data, start, token):
    end = start + len(token.encode())
    assert data[start:end] == token.encode()
    return dict(start=start, end=end, line=1 + data.count(b"\n", 0, start),
                column=start - data.rfind(b"\n", 0, start))


def check_table(data, result, table, columns, records, *, trial=True):
    actual = result["table"]
    start = data.index(b"rows " + table.encode() + b"(") + 5
    assert actual["name"] == table and actual["span"] == span(data, start, table)
    assert actual["row_count"] == len(records) == len(actual["rows"])
    expected = []
    for name, declaration in columns.items():
        start = data.index(f"{name} {declaration}".encode())
        pos = start + len(name) + 1
        kind = "text" if declaration.startswith("oneof") else declaration.rstrip("?")
        column = dict(name=name, kind=kind, span=span(data, start, name))
        if trial:
            choices = [dict(text=json.loads(m[0]), span=span(data, pos + m.start(), m[0].decode()))
                       for m in re.finditer(rb'"(?:\\.|[^"\\])*"', declaration.encode())]
            column.update(type_span=span(data, pos, declaration), optional=declaration.endswith("?"), choices=choices)
        expected.append(column)
    assert actual["columns"] == expected, actual["columns"]
    for row, (key, tokens) in zip(actual["rows"], records.items()):
        match = re.search(rb"(?m)^[ \t]*(" + key.encode() + rb")[ \t]+", data)
        key_span = span(data, match.start(1), key)
        pos = key_span["end"]
        cells = []
        for column, spelling in zip(expected, tokens):
            start = data.index(spelling.encode(), pos)
            assert data[pos:start].strip(b" \t") == b""
            location = span(data, start, spelling)
            pos = location["end"]
            unit = column["kind"] if column["kind"] in ("m", "cm", "min") else ""
            if spelling == "_":
                kind, value = "missing", None
            elif spelling.startswith('"'):
                kind, value = "text", json.loads(spelling)
            else:
                kind, value = "number", format(Decimal(spelling).normalize(), "f")
            cells.append(dict(column=column["name"], kind=kind, value=value,
                              unit=unit, spelling=spelling, span=location))
        assert row == dict(key=key, span=key_span, cells=cells), row


def check_words(data, result, pick, key, initial, expected):
    assert result["pick"] == dict(name=pick, key=key, initial=initial)
    assert result["caption"] == expected == "".join(w["text"] for w in result["words"])
    row, = [r for r in result["table"]["rows"] if r["key"] == key]
    cells = {c["column"]: c for c in row["cells"]}
    pos = data.index(b'say "') + 5
    seen = []
    for word in result["words"]:
        token = word["text"]
        if "cell" in word:
            assert "term" not in word
            column = word["cell"]["column"]
            c = cells[column]
            assert word["cell"] == dict(key=key, column=column, span=c["span"])
            suffix = " " + c["unit"] if c["unit"] else ""
            assert token == ("not recorded" if c["value"] is None else c["value"] + suffix)
            token = "{" + pick + "." + column + "}"
            seen.append(column)
        elif "term" in word:
            assert word["term"]["name"] == "roll" and word["term"]["declaration"] == result["sample"]["span"]
            token = "{roll}"
        assert word["span"] == span(data, pos, token)
        pos = word["span"]["end"]
    assert data[pos:pos + 1] == b'"' and sorted(seen) == sorted(cells)
    return cells


def check_display(run, args, data, result, details, count=None):
    binding = result["pick"]["name"] + " = " + result["pick"]["key"]
    title = result["table"]["name"] + " · " + binding
    caption = result["caption"]
    text = run("inspect", *args, "--text", data=data)
    assert details in text and caption in text and binding in text
    for width in (320, 960):
        for theme in ("light", "dark"):
            raw = run("render", *args, "--theme", theme, "--width", str(width), data=data)
            root = ET.fromstring(raw)
            assert root.tag == SVG + "svg" and root.get("role") == "img" and int(root.get("width")) == width
            for name, attr in (("title", "aria-labelledby"), ("desc", "aria-describedby")):
                assert root.get(attr) == root.find(SVG + name).get("id") == name
            assert root.findtext(SVG + "title").startswith(title)
            desc = root.findtext(SVG + "desc")
            visible = "".join(e.text or "" for e in root.findall(SVG + "text"))
            assert theme.title() in visible and binding in visible and title in desc
            assert root.find(SVG + "rect").get("fill") == ("#FAF9F4" if theme == "light" else "#102630")
            for reading in (details, caption):
                assert reading in desc and reading in visible, (width, theme, reading)
            assert not any(e.tag.endswith("}tag") for e in root.iter())
            if count is not None:
                tips = [e.get("data-path") for e in root.iter(SVG + "circle")
                        if e.get("data-path", "").endswith(".point")]
                assert tips == [f"animal.arm[{i}].point" for i in range(count)]


def field_guide(run, source, path):
    summary = run("check", path)
    assert summary["pick"] == dict(name="star", key="noon", initial="noon")
    assert summary["table"]["row_count"] == 3 and "rows" not in summary["table"]
    assert summary["frames"][0]["mark_count"] == 71
    for key, (arms, diameter, ground, note) in STARS.items():
        args = (path,) if key == "noon" else (path, "--pick", "star", key)
        result = run("inspect", *args)
        check_table(source, result, "pool", POOL, STARS)
        size = "not recorded" if diameter == "_" else diameter + " cm"
        place, memo = ["not recorded" if s == "_" else json.loads(s) for s in (ground, note)]
        caption = f"Sea star with {arms} arms. Diameter — {size}. Ground — {place}. Note — {memo}."
        cells = check_words(source, result, "star", key, "noon", caption)
        frame, = result["frames"]
        n = int(arms)
        assert frame["mark_count"] == len(frame["marks"]) == 17 + 9 * n
        assert frame["instance_count"] == len(frame["instances"]) == 3 + n
        animal, = [i for i in frame["instances"] if i["path"] == "animal"]
        ref = dict(key=key, column="arms", span=cells["arms"]["span"])
        arg, = animal["arguments"]
        assert arg["kind"] == "count" and arg["value"] == n and arg["cell"] == ref
        assert animal["uses"] == [ref] and arg["origin"] == ref["span"]
        for i, arm in enumerate(frame["instances"][3:]):
            assert arm["path"] == f"animal.arm[{i}]" and arm["index"] == i and arm["count"] == n
            assert arm["uses"] == [ref]
        details = (f"arms = {n}  ·  diameter = {size}  ·  ground = {ground if ground != '_' else place}"
                   f"  ·  note = {note if note != '_' else memo}")
        check_display(run, args, b"", result, details, n)


def cloth(run):
    for key, (note, length, face) in FABRIC.items():
        args = ("-", "--pick", "bolt", key)
        result = run("inspect", *args, data=CLOTH)
        check_table(CLOTH, result, "bolts", BOLTS, FABRIC)
        assert result["sample"]["current"] == 0.25 and not result["sample"]["temporary"]
        fringe = {"_": "not recorded", "+0.000": "0 cm", "8": "8 cm", "2": "2 cm"}[length]
        name, memo = ["not recorded" if s == "_" else json.loads(s) for s in (face, note)]
        prefix = f"Fringe {fringe}. Face {name}. Note {memo}. Roll "
        check_words(CLOTH, result, "bolt", key, "dyed", prefix + "0.25 m.")
        assert result["frames"][0]["marks"][0]["centre"] == {"x": 2.25, "y": 10}
        if key == "silk":
            args += ("--sample", "roll", "0.75")
            changed = run("inspect", *args, data=CLOTH)
            assert changed["pick"] == result["pick"] and changed["table"] == result["table"]
            assert changed["sample"]["current"] == 0.75 and changed["sample"]["temporary"]
            assert changed["frames"][0]["marks"][0]["centre"] == {"x": 2.75, "y": 10}
            check_words(CLOTH, changed, "bolt", key, "dyed", prefix + "0.75 m.")
            result = changed
        details = (f"note = {note if note != '_' else memo}  ·  fringe = {fringe}"
                   f"  ·  face = {face if face != '_' else name}")
        check_display(run, args, CLOTH, result, details)


def refusals(run, source):
    def reject(data, old, new, code, token, verb="check"):
        assert data.count(old.encode()) == 1, old
        start = data.index(old.encode()) + new.encode().rindex(token.encode())
        edited = data.replace(old.encode(), new.encode())
        problem = run(verb, "-", data=edited, error=code)
        assert problem["span"] == span(edited, start, token), problem

    # Every invalid record below is outside the default selection.
    reject(source, "dawn  5", "dawn  _", "required_cell", "_")
    optional = source.replace(b"arms number", b"arms number?")
    reject(optional, "dawn  5", "dawn  _", "missing_count", "_", "render")
    reject(optional, "dawn  5", "dawn  0", "count_range", "0")
    reject(CLOTH, "worn _ 8 _", "worn _ 8", "missing_cell", "")
    for word in ('"wrpa"', '"Warp"', '"_"'):
        reject(CLOTH, "worn _ 8 _", "worn _ 8 " + word, "unknown_choice", word, "inspect")
    pair = 'oneof("warp","weft")'
    reject(CLOTH, pair, 'oneof("warp")', "choice_count", "oneof")
    reject(CLOTH, pair, 'oneof("warp","warp")', "choice_value", '"warp"')
    reject(CLOTH, pair, 'oneof("warp"," ")', "choice_value", '" "')
    for gap in ("\u00a0", " \u3000", "\u2009\u202f"):
        reject(CLOTH, pair, f'oneof("warp","{gap}")', "choice_value", f'"{gap}"')
    reject(CLOTH, pair, 'oneof("warp",)', "choice_text", ")")
    limit = "é" * 128
    eight = 'oneof("warp","weft","_","b","c","d","e","' + limit + '")'
    valid = CLOTH.replace(pair.encode(), eight.encode()).replace(b"worn _ 8 _", b'worn _ 8 "_"')
    report = run("inspect", "-", "--pick", "bolt", "worn", data=valid)
    columns = {**BOLTS, "face": eight + "?"}
    records = {**FABRIC, "worn": ("_", "8", '"_"')}
    check_table(valid, report, "bolts", columns, records)
    assert report["caption"] == "Fringe 8 cm. Face _. Note not recorded. Roll 0.25 m."
    reject(CLOTH, pair, eight[:-1] + ',"f")', "limit_choices", '"f"')
    reject(CLOTH, pair, eight.replace(limit, limit + "x"), "limit_cell_text", '"' + limit + 'x"')


def old_rows(run):
    source = b'''glide rows 1
rows pond(level m, note text) {
  low +0.000 "_"
}
pick now from pond at low
frame 100 100 {
  u = scale 0..5 m to 10..90
  each r in pond {
    dot = circle (u(r.level),u(r.level)) radius 2 fill ink select now
  }
}
say "{now.level} {now.note}"'''
    result = run("inspect", "-", data=source, schema=ROWS)
    assert result["caption"] == "0 m _" and result["notices"] == []
    check_table(source, result, "pond", {"level": "m", "note": "text"},
                {"low": ("+0.000", '"_"')}, trial=False)
    for old, new, code in [(b"level m", b"level m?", "character"), (b"+0.000", b"_", "character"),
                           (b"note text", b'note oneof("_","x")', "column_type")]:
        run("check", "-", data=source.replace(old, new), schema=ROWS, error=code)


def check(program, folder):
    source = GUIDE.read_bytes()
    path = folder / "Tide pool.glide"
    path.write_bytes(source)

    def run(*args, data=b"", schema=TRIAL, error=None):
        p = subprocess.run([program, *args], cwd=folder, input=data, capture_output=True, timeout=10)
        assert p.returncode == int(error is not None), (args, p.returncode, p.stderr[:300])
        assert not (p.stdout if error else p.stderr), args
        assert list(folder.iterdir()) == [path] and path.read_bytes() == source
        if args[0] == "render" and not error:
            return p.stdout
        if "--text" in args:
            return p.stdout.decode()
        result = json.loads(p.stderr if error else p.stdout)
        assert result["schema"] == schema and result["ok"] is (error is None)
        if error:
            assert not {"table", "frames", "words", "caption", "sample", "pick"}.intersection(result)
            problem = result["diagnostics"][0]
            assert problem["code"] == error and problem["message"], (error, problem)
            return problem
        if args[0] != "schema":
            assert result["command"] == args[0] and result["bytes"] == len(data if args[1] == "-" else source)
        return result

    schema = run("schema", schema="glide/1")
    trial = schema["trial"]
    assert trial["schema"] == TRIAL and trial["read_only"] and not trial["writes_files"]
    assert trial["max_choices"] == 8 and "?" in trial["table"] and "oneof" in trial["table"]
    assert trial["choice_example"] == 'face oneof("warp","weft")?'
    assert trial["min_choices"] == 2 and "case" in trial["table"]
    assert "rows" in trial["table"] and "max_cell_text_bytes" in trial["table"]
    assert "_" in trial["missing"] and "null" in trial["missing"]
    assert schema["rows"]["column_types"] == ["number", "m", "cm", "min", "text"]
    assert not {"missing", "max_choices"}.intersection(schema["rows"])
    field_guide(run, source, path.name)
    cloth(run)
    refusals(run, source)
    old_rows(run)
    assert GUIDE.read_bytes() == source
    print("PASS  Optional cells, closed choices, exact source spans, model independence and legacy rows.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_choices.py PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-choices-") as temp:
        check(Path(sys.argv[1]).resolve(), Path(temp))
