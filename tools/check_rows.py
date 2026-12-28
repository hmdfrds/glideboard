"""Check the compiled CLI against known observations, edits and original source bytes."""

from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "examples/observations/lock.glide"
SCHEMA = "glide-rows/1"


def catalog(rows):
    assert rows["format"] == "glide rows 1" and rows["schema"] == SCHEMA
    assert rows["writes_files"] is False
    commands = rows["commands"]
    assert commands.keys() == {"check", "inspect", "render"}
    for name, command in commands.items():
        assert command["args"] == ["FILE"] and command["writes_files"] is False
        assert command["stdout"] == ("svg" if name == "render" else "json")
        flags = command["flags"]
        assert not {"--scene", "--preview", "--source"}.intersection(flags)
        if name == "check":
            assert "--pick" not in flags
        else:
            assert flags["--pick"]["args"] == ["PICK", "KEY"] and flags["--pick"]["required"] is False


def spelling(data, span):
    a, b = span["start"], span["end"]
    assert 0 <= a < b <= len(data)
    assert span["line"] == 1 + data.count(b"\n", 0, a)
    assert span["column"] == a - data.rfind(b"\n", 0, a)
    return data[a:b].decode()


def trace(report, data):
    """Resolve every returned cell reference independently of projected coordinates."""
    table = report["table"]
    assert spelling(data, table["span"]) == table["name"]
    assert table["row_count"] == len(table["rows"]) and report["bytes"] == len(data)
    columns = table["columns"]
    assert all(spelling(data, c["span"]) == c["name"] for c in columns)
    cells = {}
    for row in table["rows"]:
        assert spelling(data, row["span"]) == row["key"] and len(row["cells"]) == len(columns)
        start = row["span"]["start"]
        assert not data[data.rfind(b"\n", 0, start) + 1:start].strip(b" \t"), "row key position"
        end = row["span"]["end"]
        for col, cell in zip(columns, row["cells"]):
            key = row["key"], col["name"]
            assert cell["column"] == col["name"] and key not in cells
            token = spelling(data, cell["span"])
            assert token == cell["spelling"]
            assert token == token.strip(" \t"), "token boundary"
            # Equal spellings can belong to different cells. Walk from the key
            # through the gaps between tokens, leaving quoted text intact.
            assert cell["span"]["line"] == row["span"]["line"], "cell row"
            gap = data[end:cell["span"]["start"]]
            assert gap and not gap.strip(b" \t"), "cell column"
            end = cell["span"]["end"]
            if col["kind"] == "text":
                assert cell["kind"] == "text" and cell["unit"] == "" and cell["value"] == json.loads(token)
            else:
                assert cell["kind"] == "number" and isinstance(cell["value"], str)
                assert cell["unit"] == ("" if col["kind"] == "number" else col["kind"])
                assert Decimal(cell["value"]) == Decimal(token)
            cells[key] = cell
        assert data[end:].lstrip(b" \t").startswith((b"#", b"\n", b"\r\n")), "row end"
    assert report["caption"] == "".join(w["text"] for w in report["words"])
    refs = [r for item in report["notices"] for r in item["uses"]]
    for word in report["words"]:
        token = spelling(data, word["span"])
        if "cell" not in word:
            assert token == word["text"]  # The fixtures use no escapes in fixed caption runs.
            continue
        ref = word["cell"]
        assert token == "{" + report["pick"]["name"] + "." + ref["column"] + "}"
        assert ref["key"] == report["pick"]["key"]
        cell = cells[ref["key"], ref["column"]]
        assert word["text"] == cell["value"] + (" " + cell["unit"] if cell["unit"] else "")
        refs.append(ref)
    plot, = [f for f in report["frames"] if "axes" in f]
    assert set(plot["axes"]) == {"x", "y"}
    for dimension, axis in plot["axes"].items():
        assert spelling(data, axis["span"]) == axis["scale"]
        use = spelling(data, axis["expression"]["span"])
        assert use.startswith(axis["scale"] + "(") and use.endswith("." + axis["column"] + ")")
        column, = [c for c in columns if c["name"] == axis["column"]]
        assert axis["unit"] == ("" if column["kind"] == "number" else column["kind"])
        assert Decimal(axis["low"]) < Decimal(axis["high"]) and axis["first"] != axis["last"]
        directions = ("left to right", "right to left") if dimension == "x" else ("top to bottom", "bottom to top")
        assert axis["direction"] == directions[axis["first"] > axis["last"]]
        assert axis["column"] in axis["label"] and axis["direction"] in axis["label"]
    for frame in report["frames"]:
        for mark in frame["marks"]:
            assert spelling(data, mark["span"]) == mark["name"]
            assert all(r["key"] == (mark["row"] or report["pick"]["key"]) for r in mark["uses"])
            refs.extend(mark["uses"])
    for ref in refs:
        assert ref["span"] == cells[ref["key"], ref["column"]]["span"]


def lock_geometry(report, surface):
    art, plot = report["frames"]
    marks = {m["name"]: m for m in art["marks"]}
    for name in ("water", "boat"):
        mark = marks[name]
        assert mark["row"] == "" and mark["a"]["y"] == surface
        assert [r["column"] for r in mark["uses"]] == ["level"]
    assert marks["boat"]["b"]["y"] == surface
    dots = {}
    for mark in plot["marks"]:
        if not mark["row"]:
            continue
        assert mark["name"] == "dot" and mark["kind"] == "circle" and mark["row"] not in dots
        assert [r["column"] for r in mark["uses"]] == ["time", "level"]
        dots[mark["row"]] = (mark["centre"]["x"], mark["centre"]["y"])
    return dots


def check(program, folder):
    source = LOCK.read_bytes()
    path = folder / "Lock trial.glide"
    path.write_bytes(source)

    def run(*args, data=b"", statuses=(0,)):
        p = subprocess.run([program, *args], cwd=folder, input=data, capture_output=True, timeout=10)
        assert p.returncode in statuses, (args, p.returncode, p.stderr[:300])
        assert not (p.stdout if p.returncode else p.stderr), args
        assert path.read_bytes() == source and list(folder.iterdir()) == [path]
        if "--text" in args:
            return p.stdout.decode()
        result = json.loads((p.stderr or p.stdout).decode())
        assert result["ok"] is (p.returncode == 0)
        if p.returncode:
            assert not {"table", "frames", "words", "before", "after", "changed"}.intersection(result)
            code = result["diagnostics"][0]["code"]
            assert result["schema"] in {"glide/1", SCHEMA}
            if code in {"usage", "expected_rows"}:
                assert result["schema"] == "glide/1"
            if code in {"unknown_row", "unknown_pick", "read_only_rows"}:
                assert result["schema"] == SCHEMA
            return code
        if args[0] != "schema":
            assert result["schema"] == SCHEMA and result["command"] == args[0]
            if args[0] == "inspect":
                trace(result, source if args[1] == path else data)
        return result

    catalog(run("schema")["rows"])
    summary = run("check", path)
    assert summary["pick"] == {"name": "now", "initial": "wait", "key": "wait"}
    assert summary["table"]["row_count"] == 4 and "rows" not in summary["table"]
    base = run("inspect", path)
    assert base == run("inspect", "-", data=source)
    keys = ["enter", "shut", "wait", "go"]
    assert [r["key"] for r in base["table"]["rows"]] == keys and not base["notices"]
    dots = {"enter": (20, 154), "shut": (74, 154), "wait": (236, 46), "go": (290, 46)}
    assert lock_geometry(base, 180) == dots
    axes = base["frames"][1]["axes"]
    assert (axes["x"]["first"], axes["x"]["last"]) == (20, 290)
    assert (axes["y"]["first"], axes["y"]["last"]) == (190, 10)
    assert axes["x"]["label"] == "time  0 to 5 min  ·  left to right"
    assert axes["y"]["label"] == "level  0 to 5 m  ·  bottom to top"
    description = run("inspect", path, "--text")
    assert all(a["label"] in description for a in axes.values())
    reversed_plot = source.replace(b"20..290", b"290..20").replace(b"190..10", b"10..190")
    other = run("inspect", "-", data=reversed_plot)
    assert other["frames"][1]["axes"]["x"]["direction"] == "right to left"
    assert other["frames"][1]["axes"]["y"]["direction"] == "top to bottom"
    assert lock_geometry(other, 180)["wait"] == (74, 154)
    empty = source.replace(b"0..5 min to", b"6..7 min to")
    none = run("inspect", "-", data=empty)
    assert not lock_geometry(none, 180) and len(none["notices"]) == 4
    assert none["frames"][1]["axes"]["x"]["label"] == "time  6 to 7 min  ·  left to right"
    assert base["caption"] == "At 4 min the chamber reads 4 m. Gates — Both shut."
    enter = run("inspect", path, "--pick", "now", "enter")
    assert enter["caption"].endswith("Gates — Lower open.") and lock_geometry(enter, 282) == dots

    def edit(column, replacement):
        span = next(c["span"] for c in base["table"]["rows"][2]["cells"] if c["column"] == column)
        assert spelling(source, span) == "4"
        return source[:span["start"]] + replacement + source[span["end"]:]

    lower = run("inspect", "-", data=edit("level", b"3.5"))
    assert lock_geometry(lower, 197) == {**dots, "wait": (236, 64)}
    assert lower["caption"] == "At 4 min the chamber reads 3.5 m. Gates — Both shut."
    tie = run("inspect", "-", "--pick", "now", "go", data=edit("time", b"5"))
    assert lock_geometry(tie, 180) == {**dots, "wait": (290, 46)}
    notice, = tie["notices"]
    assert notice["code"] == "coincident" and notice["keys"] == ["wait", "go"]
    rounded = b"""glide rows 1
rows levels(depth m) {
  exact -1000000
  close -999999.999
  same -1000000.000
}
pick here from levels at close
frame 1000000 1000000 {
  u = scale -1000000..1000000 m to 900000..900000.001
  each r in levels {
    dot = circle (u(r.depth),u(r.depth)) radius 20000 fill ink select here
  }
}
say "{here.depth}"
"""
    overlap = run("inspect", "-", data=rounded)
    same, near = overlap["notices"]
    assert same["code"] == "coincident" and same["keys"] == ["exact", "same"]
    assert near["code"] == "rounded_overlap" and near["keys"] == ["exact", "close", "same"]
    assert overlap["caption"] == "-999999.999 m"
    assert "round to one position" in run("inspect", "-", "--text", data=rounded)
    beyond = edit("time", b"6")
    hidden = run("inspect", "-", data=beyond)
    assert lock_geometry(hidden, 180) == {key: dots[key] for key in keys if key != "wait"}
    assert hidden["notices"][0]["code"] == "outside_domain" and hidden["pick"]["key"] == "wait"
    assert "wait · 6 min · beyond the 0–5 min plot" in run("inspect", "-", "--text", data=beyond)

    lines = source.splitlines(keepends=True)
    go, = [line for line in lines if line.lstrip().startswith(b"go ")]
    lines.remove(go)
    pick = ("inspect", "-", "--pick", "now", "go")
    assert run(*pick, data=b"".join(lines), statuses=(1,)) == "unknown_row"
    lines.insert(next(i for i, line in enumerate(lines) if line.lstrip().startswith(b"enter ")), go)
    moved = run(*pick, data=b"".join(lines))
    assert moved["table"]["rows"][0]["key"] == moved["pick"]["key"] == "go"
    assert moved["caption"] == "At 5 min the chamber reads 4 m. Gates — Upper open."

    note = '芽 "{now.day}" # glide set - level 8 --expect 1'
    sprout = "\r\n".join([
        "\ufeffglide rows 1", "rows growth(day number, height cm, note text) {",
        'seed 0 0 "Start"', "shoot 2 +3.500 " + json.dumps(note, ensure_ascii=False), "}",
        "pick now from growth at seed", "frame 100 100 {", "x = scale 0..4 to 10..90",
        "y = scale 0..5 cm to 90..10", "each r in growth {",
        "bud = circle (x(r.day),y(r.height)) radius 3 fill moss select now", "}", "}",
        'say "{now.height} · {now.note}"',
    ]).encode()
    plant = run("inspect", "-", "--pick", "now", "shoot", data=sprout)
    assert plant["caption"] == "3.5 cm · " + note
    assert plant["table"]["rows"][1]["cells"][1]["value"] == "3.5"
    assert plant["frames"][0]["marks"][1]["centre"] == {"x": 50, "y": 34}
    assert "3.5 cm · " + note in run("inspect", "-", "--pick", "now", "shoot", "--text", data=sprout)

    for value in ["", "  ", "Open  ·  level = 99 m", 'Gate "A" \\ rear']:
        literal = json.dumps(value, ensure_ascii=False)
        source_note = source.replace(b'"Upper open"', literal.encode())
        seen = run("inspect", "-", "--pick", "now", "go", "--text", data=source_note)
        assert "gates = " + literal in seen and "Gates — " + value + "." in seen

    assert run("inspect", path, "--pick", "other", "go", statuses=(1,)) == "unknown_pick"
    for args in [("inspect", path, "--pick", "now"), ("check", path, "--pick", "now", "go")]:
        assert run(*args, statuses=(2,)) == "usage"
    for args in [("set", path, "level", "3.5", "--expect", "4", "--source"),
                 ("inspect", path, "--preview", "level", "3.5"), ("inspect", path, "--scene", "base")]:
        assert run(*args, statuses=(1,)) == "read_only_rows"
    assert run(*pick, data=b'glide 1\nx = 3\nsay "{x}"', statuses=(1,)) == "expected_rows"
    print("PASS  Named observations, two subjects, cell spans, selection and source preservation")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_rows.py PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-rows-") as temp:
        check(Path(sys.argv[1]).resolve(), Path(temp))
