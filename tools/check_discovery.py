"""Route source bytes using the compiled catalog. No filenames or fixture names reach the client."""
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET


def ordered(spec, **values):
    """Reject missing or unexpected arguments before constructing the array."""
    names = spec["args"]
    assert len(names) == len(values) and set(names) == set(values), "unknown argument shape"
    return [values[name] for name in names]


def read(obj, pointer):
    """Resolve the catalog's object pointers. The empty pointer denotes the root."""
    if pointer:
        assert pointer.startswith("/")
        for bit in pointer[1:].split("/"):
            obj = obj[bit.replace("~1", "/").replace("~0", "~")]
    return obj


def available(report, flag):
    try:
        return all(read(report, path) is not None for path in flag["requires_inspect"])
    except KeyError:
        return False


def has_endpoints(report, flag):
    # Zero is evidence. A null endpoint cannot support a comparison.
    low, high = flag["requires_values"]
    return all(read(report, path) is not None for path in (low, high))


def names(report, flags):
    return tuple(read(report, flags[f]["name_from"]) for f in ("--sample", "--compare"))


def check_names(report, inspect, render):
    assert names(report, inspect) == names(report, render)


def select(report, flag, key):
    assert available(report, flag)
    rows = read(report, flag["rows_from"])
    key, = [row[flag["key_field"]] for row in rows if row[flag["key_field"]] == key]
    return ["--pick", *ordered(flag, PICK=read(report, flag["pick_from"]), KEY=key)]


def check_answer(question, sample, goal, answer):
    """Calculate the ordered matches from the operands, independently of the answer table."""
    assert question["operator"] == ">=" and question["inclusive"] is True
    low, high = [Decimal(question[end]["value"]) for end in ("low", "high")]
    assert low <= high and sample["unit"] == question["low"]["unit"] == question["high"]["unit"]
    first, step, current = (Decimal(str(sample[k])) for k in ("low", "step", "input"))
    grid = [first + i * step for i in range(sample["steps"])]
    assert step > 0 and grid[-1] == Decimal(str(sample["high"]))
    at = grid.index(current)
    states = ["all" if x <= low else "some" if x <= high else "none" for x in grid]
    assert states[at] == question["result"] == answer["result"]
    assert answer["unit"] == sample["unit"] and len(answer["rows"]) == len(grid)
    matches = []
    for i, row in enumerate(answer["rows"]):
        hit = states[i] != states[at] if goal == "change" else states[i] == goal
        assert Decimal(row["value"]) == grid[i] and row["result"] == states[i]
        assert type(row["distance"]) is int and row["distance"] == abs(i - at)
        assert row["matches"] is hit
        if hit:
            matches.append((abs(i - at), row["value"]))
    distance = min((d for d, _ in matches), default=None)
    assert answer["distance"] == distance and type(answer["distance"]) is type(distance)
    assert answer["nearest"] == [value for d, value in matches if d == distance]


def check_level(report, key):
    row, = [r for r in report["table"]["rows"] if r["key"] == key]
    level, = [c for c in row["cells"] if c["column"] == "level"]
    water, = [m for m in report["frames"][0]["marks"] if m["name"] == "water"]
    assert water["uses"] == [dict(key=key, column="level", span=level["span"])]
    return water


def must_reject(check, *args):
    try:
        check(*args)
    except AssertionError:
        return
    raise AssertionError(f"{check.__name__} accepted changed evidence")


class Client:
    def __init__(self, cli, folder):
        self.cli, self.folder, self.calls = cli, folder, 0
        self.spec = self.invoke("schema")
        self.readers = [read(self.spec, path) for path in self.spec["reader_pointers"]]
        assert len(self.readers) == len({r["schema"] for r in self.readers}) == 3

    def exchange(self, verb, *args, source=None):
        """Use one transport for JSON, human readings and the original SVG bytes."""
        cmd = [self.cli, verb]
        if source is not None:
            cmd.extend([self.spec["stdin"], *args])
        p = subprocess.run(cmd, input=source or b"", cwd=self.folder, capture_output=True, timeout=30)
        self.calls += 1
        assert not list(self.folder.iterdir()), "unexpected file"
        return p

    def invoke(self, verb, *args, source=None, error=None):
        p = self.exchange(verb, *args, source=source)
        if error:
            assert not p.stdout and p.returncode == 1, (args, p.stderr[:240])
            out = json.loads(p.stderr)
            assert out["ok"] is False and out["diagnostics"]
            assert out["diagnostics"][0]["code"] == error, out
            assert not {"nearest", "frames", "comparison", "sample", "classification", "pick", "rows",
                        "paint_scope"}.intersection(out)
            return out
        assert p.returncode == 0 and not p.stderr, (args, p.stderr[:240])
        if "--text" in args:
            return p.stdout.decode("utf8")
        if verb == "render":
            return ET.fromstring(p.stdout)
        result = json.loads(p.stdout)
        assert result["ok"] is True
        return result

    def open(self, source):
        ok = self.invoke("check", source=source)
        assert ok["bytes"] == len(source)
        reader, = [entry for entry in self.readers if entry["schema"] == ok["schema"]]
        for verb in ("check", "inspect"):
            cmd = reader["commands"][verb]
            assert cmd["args"] == ["FILE"] and cmd["stdout"] == "json" and not cmd["writes_files"]
        details = self.invoke("inspect", source=source)
        assert reader["schema"] == details["schema"]
        picture = reader["commands"]["render"]["flags"]
        assert picture["--frame"]["args"] == ["NUMBER", "WIDTH", "HEIGHT"]
        assert "--frame" in picture["--width"]["excludes"] and "--width" in picture["--frame"]["excludes"]
        if reader.get("read_only"):
            assert details["bytes"] == len(source)
            for verb in ("inspect", "render"):
                if "--pick" in reader["commands"][verb]["flags"]:
                    flag = reader["commands"][verb]["flags"]["--pick"]
                    assert not available(ok, flag)
                    assert available(details, flag) == ("pick" in details)
        return reader, details

    def compare(self, source, goal, key=None):
        reader, initial = self.open(source)
        flags = reader["commands"]["inspect"]["flags"]
        pick, sample, compare = (flags[k] for k in ("--pick", "--sample", "--compare"))
        row = [] if key is None else select(initial, pick, key)
        selected = self.invoke("inspect", *row, source=source) if row else initial
        assert goal in compare["goals"] and available(selected, sample) and available(selected, compare)
        if row:
            for verb in ("inspect", "render"):
                flag = reader["commands"][verb]["flags"]["--pick"]
                assert read(selected, flag["selected_from"]) == key
                assert read(selected, flag["initial_from"]) == read(initial, flag["selected_from"])
            assert selected["schema"] == reader["schema"]
        name, question = names(selected, flags)
        assert name != question and available(selected, flags["--at"])
        draw = reader["commands"]["render"]["flags"]
        check_names(selected, flags, draw)
        assert "--frame" in draw["--compare"]["excludes"] and "--compare" in draw["--frame"]["excludes"]
        current = read(selected, sample["value_from"])
        # Repair one bad argument without selecting a different record.
        bad = self.invoke("inspect", *row, "--compare", *ordered(compare, NAME=name, GOAL=goal),
                          source=source, error="unknown_classification")
        assert bad["schema"] == reader["schema"]
        request = [*row, "--compare", *ordered(compare, NAME=question, GOAL=goal)]
        if not has_endpoints(selected, compare):
            assert selected["classification"]["result"] == "missing"
            self.invoke("inspect", *request, source=source, error="missing_evidence")
            assert self.invoke("inspect", source=source) == initial
            return None

        steps = selected["sample"]["steps"]
        row_count = selected.get("table", {}).get("row_count", 0)
        assert steps <= reader["max_candidates"]
        assert steps * max(1, row_count) <= reader["max_comparison_rows"]
        assert steps * len(source) <= reader["max_comparison_bytes"]
        result = self.invoke("inspect", *request, source=source)
        assert result["schema"] == reader["schema"] and result["bytes"] == len(source)
        assert result.get("pick") == selected.get("pick")
        answer = result["comparison"]
        assert answer["complete"] is True and answer["current"] == current
        assert answer["checked"] == steps == len(answer["rows"])
        assert (answer["name"], answer["drive"], answer["goal"]) == (question, name, goal)
        check_answer(selected["classification"], selected["sample"], goal, answer)
        if len(answer["nearest"]) == 2:
            damaged = deepcopy(answer)
            damaged["nearest"].pop()
            must_reject(check_answer, selected["classification"], selected["sample"], goal, damaged)
        if not answer["nearest"]:
            damaged = dict(answer, nearest=[current], distance=0)
            must_reject(check_answer, selected["classification"], selected["sample"], goal, damaged)
        low, high, step = (Decimal(str(read(selected, path))) for path in sample["grid_from"])
        # Stay inside the command's decimal range even on a grid touching its limit.
        decimal = self.spec["decimal"]
        increment = Decimal(1).scaleb(-decimal["max_fraction_digits"])
        probe = high + increment if high < Decimal(decimal["maximum"]) else low - increment
        if probe < Decimal(decimal["minimum"]):
            probe = low + increment
        assert probe < low or probe > high or (probe - low) % step != 0
        self.invoke("inspect", *row, "--sample", *ordered(sample, NAME=name, VALUE=str(probe)),
                    source=source, error="off_grid")
        for value in answer["nearest"]:
            assert low <= Decimal(value) <= high and (Decimal(value) - low) % step == 0
            pose = [*row, "--sample", *ordered(sample, NAME=name, VALUE=value)]
            preview = self.invoke("inspect", *pose, source=source)
            assert preview["schema"] == reader["schema"] and preview["bytes"] == len(source)
            assert preview["sample"]["input"] == value
            assert preview.get("pick") == selected.get("pick")
            reported = preview["classification"]["result"]
            if goal == "change":
                assert reported != answer["result"] and reported != "missing"
            else:
                assert reported == goal
            at = flags["--at"]
            frame = read(preview, at["frames_from"])[0]
            assert "marks" in at["path_collections"]
            mark = frame["marks"][-1]
            index = str(frame[at["frame_field"]])
            args = ordered(at, FRAME=index, PATH=mark[at["path_field"]])
            focused = self.invoke("inspect", *pose, "--at", *args, source=source)
            assert focused["schema"] == reader["schema"] and focused["bytes"] == len(source)
            only, = read(focused, at["frames_from"])
            assert str(only[at["frame_field"]]) == index
            assert only["mark_count"] == len(frame["marks"]) and only["marks"] == [mark]
            assert focused.get("pick") == preview.get("pick") and focused["sample"] == preview["sample"]
            assert focused["classification"] == preview["classification"]
            render = reader["commands"]["render"]
            assert render["stdout"] == "svg" and not render["writes_files"]
            draw = render["flags"]
            start = [] if key is None else select(initial, draw["--pick"], key)
            driver = read(selected, draw["--sample"]["name_from"])
            values = ordered(draw["--sample"], NAME=driver, VALUE=value)
            page = self.invoke("render", *start, "--sample", *values, source=source)
            assert page.tag == "{http://www.w3.org/2000/svg}svg" and preview["caption"] in "".join(page.itertext())
        assert self.invoke("inspect", source=source) == initial
        return name, question, current, answer["nearest"], answer["distance"]


def gauge_change(client, gauge):
    source = (b"glide 1\neast = input 2.000 m in 0..5 m step 1 m\nwest = 1 m\n"
              b'scene later { east = 2 m }\nscene dusk { west = 3 m }\nsay "{east}"')
    revised = source.replace(b"later { east", b"later { west")
    assert revised != source and len(revised) == len(source)
    reader, initial = client.open(source)
    assert reader == gauge
    for verb in ("inspect", "render"):
        flags = reader["commands"][verb]["flags"]
        scene, preview = flags["--scene"], flags["--preview"]
        assert read(initial, scene["names_from"]) == ["base", "later", "dusk"]
        assert available(initial, preview)
        candidate, = [b for b in read(initial, preview["bindings_from"]) if b[preview["eligible_field"]]]
        assert candidate[preview["name_field"]] == "east"
        assert candidate[preview["grid_field"]] == {"low": "0", "high": "5", "step": "1"}
    flags = reader["commands"]["inspect"]["flags"]
    scene, preview = flags["--scene"], flags["--preview"]
    option = ordered(scene, NAME=read(initial, scene["names_from"])[-1])
    proposal = ordered(preview, NAME=candidate[preview["name_field"]], NUMBER="3")
    report = client.invoke("inspect", "--scene", *option, "--preview", *proposal, source=source)
    assert report["scene"] == "dusk"
    east, = [b for b in read(report, preview["bindings_from"]) if b[preview["name_field"]] == "east"]
    command = gauge["commands"]["set"]
    assert command["writes_files"] is False and command["stdout"] == "json"
    flags = command["flags"]
    expect = flags["--expect"]
    assert expect["required"] is True and expect["revision_check"] is False
    for flag in (expect, flags["--scene"]):
        assert east in read(report, flag["bindings_from"])
        assert east[flag["owner_from_binding"]] == "base"
    old, owner = east[expect["old_from_binding"]], east[expect["owner_from_binding"]]
    assert east["inherited"] and (old, owner, east["value"]) == ("2", "base", "3")
    options = ["--expect", *ordered(expect, OLD=old), "--scene", *ordered(flags["--scene"], OWNER=owner)]

    # The same request still succeeds after another scene starts reading the base.
    for data, scope in [(source, ["base", "dusk"]), (revised, ["base", "later", "dusk"])]:
        span = east["span"]
        assert data[span["start"]:span["end"]] == b"2.000"
        for number, changed, after in [("3", True, "3"), (old, False, "2.000")]:
            path, *args = ordered(command, FILE=client.spec["stdin"], NAME=east["name"], NUMBER=number)
            assert path == client.spec["stdin"]
            result = client.invoke("set", *args, *options, source=data)
            assert result["schema"] == gauge["schema"] and result["owner"] == owner
            assert result["span"] == span and result["before"] == east["spelling"] == "2.000"
            assert result[expect["scope"]] == scope and result["changed"] is changed
            assert result["after"] == after


def lock_selection(client, source):
    reader, report = client.open(source)
    assert reader["read_only"] is True and set(reader["commands"]) == {"check", "inspect", "render"}
    expected = {"check": {"--text"}, "inspect": {"--text", "--pick"},
                "render": {"--pick", "--theme", "--width", "--frame"}}
    for verb, allowed in expected.items():
        assert set(reader["commands"][verb]["flags"]) == allowed
    pick = reader["commands"]["inspect"]["flags"]["--pick"]
    assert read(report, pick["selected_from"]) == "wait"
    picked = client.invoke("inspect", *select(report, pick, "go"), source=source)
    assert picked["pick"] == dict(name="now", initial="wait", key="go")
    assert read(picked, pick["selected_from"]) == "go"
    for verb in ("inspect", "render"):
        flag = reader["commands"][verb]["flags"]["--pick"]
        assert read(picked, flag["initial_from"]) == "wait"
        assert read(picked, flag["selected_from"]) == "go"
    row, = [r for r in read(picked, pick["rows_from"]) if r["key"] == "go"]
    assert [c["spelling"] for c in row["cells"]] == ["5", "4", '"Upper open"']
    for cell in row["cells"]:
        span = cell["span"]
        assert source[span["start"]:span["end"]].decode() == cell["spelling"]
        assert span["line"] == row["span"]["line"]
    # Two equal levels can have different owners.
    initial, chosen = check_level(report, "wait"), check_level(picked, "go")
    assert initial["a"] == chosen["a"] and initial["uses"] != chosen["uses"]
    stale = deepcopy(picked)
    check_level(stale, "go")["uses"] = initial["uses"]
    must_reject(check_level, stale, "go")
    # A table and its picker are distinct declarations.
    wrong = dict(pick, pick_from="/table/name")
    bad = client.invoke("inspect", *select(report, wrong, "go"), source=source, error="unknown_pick")
    assert bad["schema"] == reader["schema"]
    assert client.invoke("inspect", source=source) == report
    return reader


def no_question(client, example, reader):
    assert reader["swatch_source"].encode() in example
    assert reader["drive_units"] == ["", "m", "cm", "min", "deg"]
    assert set(reader["paint_roles"]) == {"ink", "paper", "teal", "gold", "coral", "moss"}
    assert reader["declaration_order"] == [
        "rows", "pick", "drive", "let", "classify", "test", "swatch", "part", "frame", "say", "say if"]
    assert reader["required_declarations"] == ["frame", "say"]
    assert [reader[k] for k in ("max_candidates", "max_comparison_rows", "max_comparison_bytes")] == [
        64, 128, 2 * 1024 * 1024]
    _, art = client.open(example)
    assert art["swatches"][0]["hex"] == "#145F8C"
    flags = reader["commands"]["inspect"]["flags"]
    name = read(art, flags["--sample"]["name_from"])
    client.invoke("inspect", "--compare", name, "none", source=example, error="unknown_classification")
    for value, x in (("0", 60), ("45", 81.213), ("90", 90)):
        args = ordered(flags["--sample"], NAME=name, VALUE=value)
        pose = client.invoke("inspect", "--sample", *args, source=example)
        assert pose["sample"]["input"] == value and pose["sample"]["unit"] == "deg"
        assert abs(pose["frames"][0]["marks"][0]["centre"]["x"] - x) < 0.001
    assert client.invoke("inspect", source=example) == art


def compare_limits(client, reader):
    """One compiled search touches the candidate, byte and row budgets at once."""
    def padded(count, third=b""):
        src = (b"\xef\xbb\xbfglide trial 1\r\nrows ledger(lo number?) {\r\n"
               b" full 0\r\n gap _\r\n" + third + b"}\r\npick cell from ledger at full\r\n"
               b"drive height = 0 in 0.." + str(count - 1).encode() + b" step 1\r\n"
               b"classify clears = cell.lo .. 0 >= height\r\n"
               b"frame 80 80 fill paper {\r\n dot = circle (40,40) radius 4 fill ink\r\n}\r\n"
               b'say "Height {height}."\r\n# ' + "桐".encode())
        return src.ljust(reader["max_comparison_bytes"] // count, b"x")

    steps = reader["max_candidates"]
    exact = padded(steps)
    assert len(exact) * steps == reader["max_comparison_bytes"]
    spec, report = client.open(exact)
    assert steps * report["table"]["row_count"] == reader["max_comparison_rows"]
    assert spec == reader and client.compare(exact, "none") == ("height", "clears", "0", ["1"], 1)
    flags = reader["commands"]["inspect"]["flags"]
    choice, comparison = flags["--pick"], flags["--compare"]
    request = ["--compare", *ordered(comparison, NAME=read(report, comparison["name_from"]), GOAL="none")]
    for data in (exact + b"x", padded(steps, b" also 0\r\n"), padded(steps + 1)):
        _, current = client.open(data)
        client.invoke("inspect", *request, source=data, error="comparison_limit")
        # The selected missing endpoint is decisive even at an excessive budget.
        client.invoke("inspect", *select(current, choice, "gap"), *request,
                      source=data, error="missing_evidence")
        assert client.invoke("inspect", source=data) == current


def candidate_limit(client, trial, unitless):
    """Without a table, both inputs are well inside the byte and row budgets."""
    cap = trial["max_candidates"]
    for size in (cap, cap + 1):
        source = unitless.replace(b"0..1 step", f"0..{size - 1} step".encode())
        reader, report = client.open(source)
        assert reader == trial and report["sample"]["steps"] == size and "table" not in report
        assert len(source) * size < trial["max_comparison_bytes"] and size < trial["max_comparison_rows"]
        flag = reader["commands"]["inspect"]["flags"]["--compare"]
        args = ordered(flag, NAME=read(report, flag["name_from"]), GOAL="none")
        result = client.invoke("inspect", "--compare", *args, source=source,
                               error="comparison_limit" if size > cap else None)
        assert result["schema"] == reader["schema"]
        if size == cap:
            answer = result["comparison"]
            assert answer["complete"] is True and answer["checked"] == cap
            assert answer["nearest"] == ["1"] and answer["distance"] == 1
        assert client.invoke("inspect", source=source) == report


def caption_control(client, trial, unitless):
    """An author can write the same line as the reader. Use the declaration in JSON."""
    claim = "q · 0 to 0 · >= 0. All values qualify."
    term = "  x = 1  •  line 3"
    readings = []
    for declaration, caption, present in [("let x = 1", claim, False),
                                          ("classify q = 0 .. 0 >= h", term, True)]:
        source = unitless.replace(b"classify high = 0 .. 0 >= h", declaration.encode())
        source = source.replace(b"Reading {h}.", caption.encode())
        reader, report = client.open(source)
        assert reader == trial and report["caption"] == caption
        words = client.invoke("inspect", "--text", source=source)
        assert claim in words and term in words
        readings.append(words)
        flag = reader["commands"]["inspect"]["flags"]["--compare"]
        assert available(report, flag) is present
        if present:
            assert read(report, flag["name_from"]) == "q"
        result = client.invoke("inspect", "--compare", "q", "none", source=source,
                               error=None if present else "unknown_classification")
        if present:
            assert result["comparison"]["nearest"] == ["1"]
    assert readings[0] == readings[1]


def check(client):
    root = Path(__file__).resolve().parents[1] / "examples"
    fixtures = root / "composition"
    gauge, _ = client.open((root / "gauges.glide").read_bytes())
    rows = lock_selection(client, (root / "observations/lock.glide").read_bytes())
    assert [gauge, rows] == client.readers[:2] and "set" in gauge["commands"]
    bad = client.invoke("inspect", "--pick", "now", "go", source=b"glide 1\nx=1\n", error="expected_rows")
    assert bad["schema"] == gauge["schema"]
    gauge_change(client, gauge)
    for reader in (gauge, rows):
        for verb in ("check", "inspect", "render"):
            assert not {"--sample", "--compare", "--at"}.intersection(reader["commands"][verb]["flags"])
    trial = client.readers[2]
    assert trial["read_only"] is True and set(trial["commands"]) == {"check", "inspect", "render"}
    example = trial["source_example"].encode()
    no_question(client, example, trial)
    for data in (example, (fixtures / "crank.glide").read_bytes(), (fixtures / "quay.glide").read_bytes()):
        reader, report = client.open(data)
        assert reader == trial and report["sample"]["unit"] in reader["drive_units"]
        for verb in ("inspect", "render"):
            flags = reader["commands"][verb]["flags"]
            assert available(report, flags["--sample"]) and not available(report, flags["--compare"])
            assert flags["--compare"]["goals"] == ["change", "all", "none"]
    plate = (fixtures / "observatory.glide").read_bytes()
    reader, report = client.open(plate)
    assert reader == trial and "pick" in report and "sample" not in report
    for verb in ("inspect", "render"):
        flags = reader["commands"][verb]["flags"]
        assert available(report, flags["--pick"])
        assert not available(report, flags["--sample"]) and not available(report, flags["--compare"])
        client.invoke(verb, "--sample", "speaker", "0", source=plate, error="unknown_drive")
    for wrong in (b"# first\n" + example, example.replace(b"trial 1", b"trial 2", 1)):
        error = client.invoke("check", source=wrong, error="syntax_header")
        assert error["schema"] == gauge["schema"]
        diagnostic, = error["diagnostics"]
        assert diagnostic["span"]["line"] == 1
        assert all(header in diagnostic["message"] for header in ("glide 1", "glide rows 1", "glide trial 1"))
    client.invoke("check", source=b"glide 1\nlet x = 60 + 30 * sin(angle)\n", error="number")
    client.invoke("check", source=b"glide trial 2\n\xff", error="invalid_utf8")

    cloth = (fixtures / "indigo.glide").read_bytes()
    full = ("seam", "reach", "42", ["47"], 5)
    assert client.compare(cloth, "none") == full
    assert client.compare(cloth, "none", "faded") is None
    faded = cloth.replace(b"at loom", b"at faded")
    assert faded != cloth and client.compare(faded, "none") is None
    assert client.compare(faded, "none", "loom") == full
    kite = (fixtures / "kite.glide").read_bytes()
    assert client.compare(kite, "none") == ("ribbon", "coverage", "42", ["46"], 4)
    assert client.compare(kite, "change") == ("ribbon", "coverage", "42", ["38", "46"], 4)
    assert client.compare(kite, "none", "fog") is None
    one_end = kite.replace(b"fog _ 45", b"fog 38 _")
    assert one_end != kite and client.compare(one_end, "none", "fog") is None
    assert client.compare(kite, "none", "yard") == ("ribbon", "coverage", "42", ["47"], 5)
    renamed = kite.replace(b"ribbon", b"thread").replace(b"coverage", b"clearance")
    for nl in (b"\r\n", b"\n"):
        park, yard = b"  park 38 45", b"  yard 38 46"
        if park + nl + yard in renamed:
            renamed = renamed.replace(park + nl + yard, yard + nl + park)
            break
    assert renamed.index(yard) < renamed.index(park)
    assert client.compare(renamed, "change", "park") == ("thread", "clearance", "42", ["38", "46"], 4)
    # A literal pair can include zero and needs no table or pick.
    literal = example.replace(b"swatch lake", b"classify arc = 0 deg .. 45 deg >= angle\nswatch lake")
    assert client.compare(literal, "none") == ("angle", "arc", "0", ["90"], 2)
    unitless = (b"glide trial 1\ndrive h = 0 in 0..1 step 1\nclassify high = 0 .. 0 >= h\n"
                b"frame 40 40 fill paper {\n dot = circle (20,20) radius 2 fill ink\n}\nsay \"Reading {h}.\"\n")
    assert client.compare(unitless, "none") == ("h", "high", "0", ["1"], 1)
    empty = unitless.replace(b"0 .. 0 >=", b"0 .. 1 >=")
    assert empty != unitless and client.compare(empty, "none") == ("h", "high", "0", [], None)
    upper = unitless.replace(b"0 in 0..1", b"999999 in 999999..1000000").replace(
        b"0 .. 0 >=", b"999999 .. 999999 >=")
    assert client.compare(upper, "none") == ("h", "high", "999999", ["1000000"], 1)
    candidate_limit(client, trial, unitless)
    caption_control(client, trial, unitless)
    compare_limits(client, trial)
    # Change only the catalog pointers. No hard-coded path may rescue the lookup.
    spec, report = client.open(cloth)
    changed = deepcopy(spec)
    changed["commands"]["render"]["flags"]["--compare"]["name_from"] = "/sample/name"
    must_reject(check_names, report, spec["commands"]["inspect"]["flags"], changed["commands"]["render"]["flags"])
    flags = deepcopy(spec["commands"]["inspect"]["flags"])
    drive, question = flags["--sample"], flags["--compare"]
    assert names(report, flags) == ("seam", "reach")
    drive["name_from"], question["name_from"] = question["name_from"], drive["name_from"]
    assert names(report, flags) == ("reach", "seam")
    drive["args"].reverse()
    assert ordered(drive, NAME="probe", VALUE="41") == ["41", "probe"]
    drive["args"][0] = "UNKNOWN"
    try:
        ordered(drive, NAME="probe", VALUE="41")
    except AssertionError as failure:
        assert failure.args == ("unknown argument shape",)
    else:
        raise AssertionError("undiscovered argument accepted")
    print(f"PASS  {client.calls} calls, three readers, literal and observed comparisons, repair and missing evidence.")


if __name__ == "__main__":
    if len(sys.argv) != 2 or not __debug__:
        raise SystemExit("Run python tools/check_discovery.py PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-discovery-") as tmp:
        check(Client(Path(sys.argv[1]).resolve(), Path(tmp)))
