"""Compare four pairs of literal drawings to the output of a small Blood program."""

from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

from check_art_svg import NS, PALETTE, colour, coords, page

HERE = Path(__file__).resolve().parent / "lesson_trace"
STAGES = (("F", "Fetch"), ("D", "Decode"), ("X", "Execute"), ("M", "Memory"), ("W", "Write"))
PAGE_HEIGHT = {"push": 416, "bytes": 390, "stall": 390, "calls": 442}


@dataclass(frozen=True)
class Reading:
    title: str
    caption: str
    labels: dict
    address: str
    wrong: str
    detail: str = ""


def readings(rows, changed):
    """Check both runs against calculations independent of either drawing."""
    prefix = "changed " if changed else "original "
    new = 42 + changed
    sp = 800 - 8
    assert rows[0] == prefix + f"push before SP=800 [{sp}]=empty [800]=17 after SP={sp} [{sp}]={new} [800]=17"
    push = Reading(
        "Stack push",
        f"Push {new}. The stack pointer (SP) moves from 800 to {sp}, 8 bytes lower in memory and one row up. Address 800 still holds 17.",
        dict(beforeTitle="Before", afterTitle="After", operation="Push", addresses="Address",
             upperAddress=str(sp), lowerAddress="800", beforeSP="SP = 800", afterSP=f"SP = {sp}",
             beforeFree="empty", beforeValue="17", afterValue="17", pushedValue=str(new), stepSize="−8 bytes"),
        "upperAddress", "793",
    )

    word = 0x12345678 + changed
    cells = dict(number=f"0x{word:08X}", heading="Byte order", address="Address",
                 littleLabel="Little endian", bigLabel="Big endian")
    for line, order in zip(rows[1:3], ("little", "big")):
        values = word.to_bytes(4, order).hex(" ").upper()
        assert line == prefix + f"store 0x{word:08X} {order} [640..643]={values}"
        for i, value in enumerate(values.split()):
            cells[f"address{i}"] = str(640 + i)
            cells[f"{order}{i}"] = value
    memory = Reading(
        "Byte order",
        f"At decimal address 640, 0x{word:08X} starts with 0x{cells['little0']} in little endian and 0x12 in big endian.",
        cells, "address0", "641",
        " At addresses 641, 642 and 643, the remaining bytes are 56, 34, 12 in little endian "
        f"and 34, 56, {cells['big3']} in big endian.",
    )

    pc = 120 + 100 * changed
    assert rows[3] == prefix + f"load@{pc} F1 D2 X3 M4 W5"
    assert rows[4] == prefix + f"add@{pc + 4} F2 D3 hold4 X5 M6 W7"
    stages = {instr + stage: stage for instr in ("load", "add") for stage, _ in STAGES}
    stages.update({f"cycle{i}": str(i) for i in range(1, 8)})
    stages.update(loadAddress=str(pc), addAddress=str(pc + 4), loadOp="LOAD", addOp="ADD", addHold="HOLD")
    stages.update(heading="Load-use stall", cycles="Cycle")
    for letter, meaning in STAGES:
        stages["key" + letter] = letter
        stages[meaning.lower() + "Key"] = meaning
    stall = Reading(
        "Load-use stall",
        f"LOAD at byte {pc} supplies ADD at byte {pc + 4}. ADD holds in cycle 4 and executes in cycle 5.",
        stages, "addAddress", "125",
        " The five stages are fetch, decode, execute, memory and write. LOAD advances through them in cycles 1 to 5."
        " ADD fetches in 2, decodes in 3, waits for the load in 4, then completes the last three stages in cycles 5 to 7.",
    )

    seal = 3 + changed
    pack, main = seal + 1, 2 * (seal + 1)
    assert rows[5] == prefix + f"calls main@912 -> pack@896 -> seal@880 returns seal={seal} pack={pack} main={main}"
    calls = Reading(
        "Function frames and return values",
        "main@912 calls pack@896, which calls seal@880. The frames are 16 bytes apart. "
        f"seal returns {seal}. pack adds 1 and returns {pack}. main doubles the result and returns {main}.",
        dict(callOrder="Call order", returnOrder="Return order", sealStep="start", packStep="add 1",
             mainStep="double", mainName="main", packName="pack", sealName="seal", mainAddress="@912", packAddress="@896",
             sealAddress="@880", sealResult=str(seal), packResult=str(pack), mainResult=str(main)),
        "sealAddress", "@881",
    )
    return {"push": push, "bytes": memory, "stall": stall, "calls": calls}


def trace(work):
    source = work / "pkg" / "lessontrace"
    source.mkdir(parents=True)
    for name in ("main.blood", "package.blood"):
        (source / name).write_bytes((HERE / name).read_bytes())
    (work / "workspace.blood").write_bytes(
        b'Workspace {\n    members: ["pkg/*"]\n    toolchain: "0.0.28"\n}\n'
    )
    target = work / ("trace.exe" if sys.platform == "win32" else "trace")
    env = {**os.environ, "BLOOD_OFFLINE": "1"}
    for command in (["pkg", "lock", "--offline"], ["build", "lessontrace.main", "-o", str(target)]):
        subprocess.run(["blood", *command], env=env, cwd=work, stdin=subprocess.DEVNULL, check=True, timeout=180)
    data = subprocess.check_output([target], cwd=work, stdin=subprocess.DEVNULL, timeout=15)
    assert data == (HERE / "output.txt").read_bytes()
    rows = data.decode("ascii").splitlines()
    assert len(rows) == 12
    return readings(rows[:6], False), readings(rows[6:], True)


def check_manual(root, expected):
    assert root.tag == NS + "svg" and root.get("viewBox") == "0 0 400 236" and root.get("role") == "img"
    for name, aria, text in (("title", "aria-labelledby", expected.title),
                            ("desc", "aria-describedby", expected.caption + expected.detail)):
        element, = root.findall(NS + name)
        assert element.get("id") == root.get(aria) == name and element.text == text, name
    # These four illustrations finish with a layer of text. A late shape can
    # conceal a correct value even when the description is still correct.
    ids, labels = set(), {}
    for node in root.iter():
        kind = node.tag.removeprefix(NS)
        assert node.tag == NS + kind and kind in {"svg", "title", "desc", "rect", "path", "circle", "text", "g"}
        assert set(node.attrib) <= {"id", "width", "height", "viewBox", "role", "aria-labelledby", "aria-describedby",
                                    "font-family", "fill", "stroke-linecap", "d", "stroke", "stroke-width", "x", "y",
                                    "text-anchor", "font-size", "cx", "cy", "r"}
        assert all("url(" not in value.lower() for value in node.attrib.values())
        key = node.get("id")
        if key is not None:
            assert key not in ids, key
            ids.add(key)
        if kind == "text":
            assert key and len(node) == 0
            labels[key] = node
        elif kind in {"rect", "path", "circle"}:
            assert not labels, "paint over labels"
    return labels


def positions(stem, points):
    """Check ownership even when the two drawings made the same mistake."""
    if stem == "stall":
        cycles = [points[f"cycle{i}"][0] for i in range(1, 8)]
        assert all(a < b for a, b in zip(cycles, cycles[1:]))
        assert points["loadAddress"][1] < points["addAddress"][1]
        for row, times in (("load", (1, 2, 3, 4, 5)), ("add", (2, 3, 5, 6, 7))):
            left, baseline = points[row + "Address"]
            x, y = points[row + "Op"]
            assert left < x < cycles[0] and y == baseline, row + "Op"
            assert len(times) == len(STAGES)
            for (stage, _), cycle in zip(STAGES, times):
                assert points[row + stage] == (points[f"cycle{cycle}"][0], baseline), row + stage
        assert points["addHold"] == (points["cycle4"][0], points["addAddress"][1])
        for letter, meaning in STAGES:
            key = meaning.lower() + "Key"
            x, y = points["key" + letter]
            assert points[key][0] == x and points[key][1] > y, key
    elif stem == "bytes":
        for i in range(4):
            key = f"address{i}"
            x, y = points[key]
            assert abs(y - points["address"][1]) <= 3 and y < points["littleLabel"][1], key
            for order, centre in (("little", 128), ("big", 194)):
                cell = f"{order}{i}"
                cx, cy = points[cell]
                assert cx == x and abs(cy - points[order + "Label"][1]) <= 3, cell
                assert abs(cx - (156 + 67 * i)) < 27 and abs(cy - centre) < 24, cell
            if i:
                assert x > points[f"address{i - 1}"][0]
    elif stem == "push":
        for name, x, y in (("beforeTitle", 104, 34), ("afterTitle", 296, 34),
                           ("beforeFree", 104, 98), ("pushedValue", 296, 103), ("beforeValue", 104, 164),
                           ("afterValue", 296, 164), ("upperAddress", 200, 99), ("lowerAddress", 200, 160),
                           ("beforeSP", 104, 217), ("afterSP", 296, 217)):
            assert points[name] == (x, y), name
    else:
        assert stem == "calls"
        assert points["mainName"][0] < points["packName"][0] < points["sealName"][0]
        for name in ("main", "pack", "seal"):
            column = [points[name + part] for part in ("Name", "Address", "Step", "Result")]
            assert all(x == column[0][0] for x, _ in column), name
            ys = [points["callOrder"][1], *(y for _, y in column), points["returnOrder"][1]]
            assert all(a < b for a, b in zip(ys, ys[1:])), name + " order"


def check_shapes(stem, art, frame, points):
    """Check the geometry that carries the lesson independently of the words."""
    shapes = [m for m in frame["marks"] if m["kind"] != "text"]
    by_name = {m["path"]: m for m in shapes}
    assert len(by_name) == len(shapes)
    paths = list(art.iter(NS + "path"))

    def stroke(key, ink, width, *coords):
        mark = by_name[key]
        names = ("a", "b") if len(coords) == 4 else ("a", "control", "b")
        assert mark["kind"] == ("line" if len(coords) == 4 else "quad"), key
        assert mark["width"] == width and mark["ink"]["name"] == ink and "hex" not in mark["ink"], key
        assert tuple(mark[name][axis] for name in names for axis in "xy") == coords, ("geometry", key)

    if stem in ("push", "stall"):
        # Each hand path corresponds to one named stroke. The CLI's own
        # rendered paths are compared with the same inspection by page().
        assert len(paths) == len(shapes) == (46 if stem == "push" else 21)
        for path, mark in zip(paths, shapes):
            assert mark["kind"] in ("line", "quad")
            key = mark["path"]
            assert path.get("id") == key and path.get("stroke") == colour(mark["ink"], "light"), key
            assert float(path.get("stroke-width")) == mark["width"], key
            a, b = mark["a"], mark["b"]
            via = "L" if mark["kind"] == "line" else "Q{x:g} {y:g} ".format(**mark["control"])
            assert path.get("d") == f'M{a["x"]:g} {a["y"]:g} {via}{b["x"]:g} {b["y"]:g}', key

    if stem == "push":
        pointer_rows(stroke, points)
    elif stem == "stall":
        load_dependency(stroke, points)
    elif stem == "calls":
        call_arrows(stroke, points, paths)
    else:
        assert stem == "bytes"
        byte_cells(stroke, art, shapes)


def pointer_rows(stroke, points):
    stroke("pushShaft", "coral", 2, 164, 37, 236, 37)
    stroke("pushUpper", "coral", 2, 227, 31, 236.5, 37.5)
    stroke("pushLower", "coral", 2, 227, 43, 236.5, 36.5)
    # The address baselines sit six points below the word centres.
    for prefix, label, ink, sign, x in (("old", "lowerAddress", "teal", 1, 22),
                                         ("new", "upperAddress", "coral", -1, 378)):
        y = points[label][1] - 6
        bend, tip = x + 10 * sign, x + 25 * sign
        stroke(prefix + "Tip", ink, 2.5, bend, y, tip, y)
        stroke(prefix + "Lead", ink, 2.5, x + 24 * sign, 211, bend, 211)
        stroke(prefix + "Elbow", ink, 2.5, bend, 211, x, 211, x, 201)
        stroke(prefix + "Rise", ink, 2.5, x, 201, x, y + 10)
        stroke(prefix + "Turn", ink, 2.5, x, y + 10, x, y, bend, y)
        for side, dy in (("Upper", -6), ("Lower", 6)):
            stroke(prefix + side, ink, 2.5, tip - 8 * sign, y + dy, tip + .5 * sign, y - dy / 12)


def load_dependency(stroke, points):
    x, y = points["loadM"]
    end, baseline = points["addX"]
    bottom = baseline + 10
    assert points["addHold"] == (x, baseline) and x < end
    stroke("forwardOut", "teal", 2, x, y + 10, x, 115, 262, 115)
    stroke("forwardIn", "teal", 2, 262, 115, end, 115, end, baseline - 22)
    stroke("arrowLeft", "teal", 2, end - 5, baseline - 27, end, baseline - 22)
    stroke("arrowRight", "teal", 2, end, baseline - 22, end + 5, baseline - 27)
    stroke("holdTop", "coral", 2, x - 28, bottom - 30, x + 28, bottom - 30)
    stroke("holdBottom", "coral", 2, x - 28, bottom, x + 28, bottom)
    for side, edge in (("Start", x - 27), ("End", x + 27)):
        stroke("hold" + side, "coral", 2, edge, bottom - 30, edge, bottom)


def call_arrows(stroke, points, paths):
    # Two gaps, each with a rightward call above a leftward return.
    arrows = [p for p in paths if p.get("stroke-width") == "2.5"]
    assert len(arrows) == 2 and len(paths) == 6
    for path, key, ink in zip(arrows, ("call", "back"), ("teal", "coral")):
        parts = []
        for gap, caller, callee in (("mainPack", "main", "pack"), ("packSeal", "pack", "seal")):
            left, top = points[caller + "Name"]
            right, other = points[callee + "Name"]
            assert top == other == 70 and right - left == 138, gap
            a, b, y = left + 58, right - 58, top - 6
            if key == "back":
                _, row = points[caller + "Result"]
                assert row == points[callee + "Result"][1] == 177, gap
                a, b, y = b, a, row - 12
            name = gap + "." + key
            stroke(name, ink, 2.5, a, y, b, y)
            parts.append(f"M{a:g} {y:g} H{b:g}")
            tail = b - 7 if a < b else b + 7
            for side, wing in (("Top", y - 6), ("Base", y + 6)):
                stroke(name + side, ink, 2.5, tail, wing, b, y)
                parts.append(f"M{tail:g} {wing:g} L{b:g} {y:g}")
        assert path.get("d") == " ".join(parts) and path.get("stroke") == PALETTE["light"][ink], key


def byte_cells(stroke, art, shapes):
    layers = [f"{row}Box{i}.{part}" for row in ("little", "big") for i in range(4) for part in ("edge", "face")]
    assert [mark["path"] for mark in shapes[4:]] == layers, "box order"
    # A 56 by 50 rectangle with a 2-point border has a 58 by 52
    # exterior and a 54 by 48 opening, centred on the same byte.
    border, = [g for g in art.findall(NS + "g") if g.findall(NS + "rect")]
    assert border.get("stroke-width") == "2" and border.get("fill") == "none"
    boxes = {r.get("id"): r for r in border.findall(NS + "rect")}
    assert len(border) == len(boxes) == 8
    for order, row in (("little", 128), ("big", 194)):
        for i in range(4):
            key = f"{order}Box{i}"
            x = 156 + i * 67
            ink = ("coral", "ink", "ink", "teal")[i if order == "little" else 3 - i]
            box = boxes[key]
            assert set(box.attrib) == {"id", "x", "y", "width", "height", "stroke"}, key
            assert box.get("stroke") == PALETTE["light"][ink], key
            assert coords(box, "x", "y", "width", "height") == [x - 28, row - 25, 56, 50], key
            stroke(key + ".edge", ink, 52, x - 29, row, x + 29, row)
            stroke(key + ".face", "paper", 48, x - 27, row, x + 27, row)


def wrong_pointer(request, source, manual, points):
    """Move just the last bend and tip down one word in both originals."""
    data = source.decode("utf-8")
    svg = manual.decode("utf-8")
    for x, y, count in ((378, 103, 2), (378, 93, 1), (368, 93, 2), (353, 93, 1),
                        (361, 87, 1), (352.5, 93.5, 1), (361, 99, 1), (352.5, 92.5, 1)):
        assert data.count(f"({x},{y})") == svg.count(f"{x} {y}") == count
        data = data.replace(f"({x},{y})", f"({x},{y + 61})")
        svg = svg.replace(f"{x} {y}", f"{x} {y + 61}")
    frame, = request("inspect", data.encode("utf-8"))["frames"]
    try:
        check_shapes("push", ET.fromstring(svg), frame, points)
    except AssertionError as error:
        assert error.args == (("geometry", "newTip"),), error
    else:
        raise AssertionError("The new pointer aims at 800 instead of 792")


def challenge_cells(art, frame, points):
    # The edge still has the right size and colour when it hides the opening.
    marks = frame["marks"].copy()
    first = next(i for i, m in enumerate(marks) if m["path"] == "littleBox0.edge")
    marks[first], marks[first + 1] = marks[first + 1], marks[first]
    try:
        check_shapes("bytes", art, {**frame, "marks": marks}, points)
    except AssertionError as error:
        assert error.args == ("box order",), error
    else:
        raise AssertionError("Accepted an edge painted over its opening")

    # An opaque fill can also conceal the matching byte in the hand drawing.
    hidden = ET.fromstring(ET.tostring(art))
    hidden.find(".//*[@id='littleBox1']").set("fill", PALETTE["light"]["ink"])
    try:
        check_shapes("bytes", hidden, frame, points)
    except AssertionError as error:
        assert error.args == ("littleBox1",), error
    else:
        raise AssertionError("Accepted a hidden byte")


def challenge_positions(stem, points):
    """Move labels in the common layout. Matching the other picture alone would accept each edit."""
    swaps = {
        "push": [("beforeTitle", "afterTitle", "beforeTitle")],
        "bytes": [("address0", "little0", "address0")],
        "stall": [("loadOp", "addOp", "loadOp"), ("executeKey", "memoryKey", "executeKey")],
        "calls": [("callOrder", "returnOrder", "main order")],
    }
    for first, second, reason in swaps[stem]:
        try:
            positions(stem, {**points, first: points[second], second: points[first]})
        except AssertionError as error:
            assert error.args == (reason,), error
        else:
            raise AssertionError(("accepted exchanged positions", first, second))


def disagreements(actual, answer):
    return {key for key, value in answer.labels.items() if actual.get(key) != value}


def edit(source, root, original, expected, wrong):
    labels = check_manual(root, original)
    changes = {expected.address: expected.wrong} if wrong else expected.labels
    for key, value in changes.items():
        if value == original.labels[key]:
            continue
        old = f'{key} = text "{original.labels[key]}"'
        assert source.count(old) == 1 and labels[key].text == original.labels[key]
        source = source.replace(old, f'{key} = text "{value}"')
        labels[key].text = value
    old = f'say "{original.caption}"'
    assert source.count(old) == 1
    root.find(NS + "desc").text = expected.caption + expected.detail
    return source.replace(old, f'say "{expected.caption}"').encode("utf-8")


def check(program, stem, original, changed):
    source = (HERE / (stem + ".glide")).read_bytes()
    manual = (HERE / (stem + ".svg")).read_bytes()

    def request(verb, data, *args, error=None):
        run = subprocess.run([program, verb, "-", *args], input=data, capture_output=True, timeout=30)
        if error:
            assert run.returncode == 1 and not run.stdout, (args, run.returncode)
            report = json.loads(run.stderr)
            assert report["ok"] is False and report["schema"] == "glide-trial/1"
            assert report["diagnostics"][0]["code"] == error, report
            return
        run.check_returncode()
        assert not run.stderr
        if verb == "render":
            return run.stdout
        result = json.loads(run.stdout)
        assert result["ok"] is True and result["schema"] == "glide-trial/1"
        return result

    for variant, expected in (("original", original), ("changed", changed), ("wrong", original)):
        art = ET.fromstring(manual)
        wrong = variant == "wrong"
        data = edit(source.decode("utf-8"), art, original, expected, wrong)
        assert (data == source) == (variant == "original")
        hand = check_manual(art, expected)
        request("check", data)
        report = request("inspect", data)
        assert report["caption"] == "".join(w["text"] for w in report["words"]) == expected.caption
        frame, = report["frames"]
        marks = [m for m in frame["marks"] if m["kind"] == "text"]
        labels = {m["path"]: m["text"] for m in marks}
        assert len(marks) == len(labels) and hand.keys() == labels.keys() == expected.labels.keys()
        want = {expected.address} if wrong else set()
        assert disagreements(labels, expected) == want
        assert disagreements({k: item.text for k, item in hand.items()}, expected) == want
        points = {}
        for mark in marks:
            key = mark["path"]
            node = hand[key]
            assert node.text == mark["text"] and node.get("fill").upper() == colour(mark["ink"], "light").upper()
            assert float(node.get("font-size")) == mark["size"] >= 13
            points[key] = (float(node.get("x")), float(node.get("y")))
            assert points[key] == (mark["at"]["x"], mark["at"]["y"]), key
            assert mark["offset"] == {"x": 0, "y": 0}
        positions(stem, points)
        check_shapes(stem, art, frame, points)
        if variant == "original":
            challenge_positions(stem, points)
            if stem == "push":
                wrong_pointer(request, source, manual, points)
            elif stem == "bytes":
                challenge_cells(art, frame, points)

        key = expected.address
        focus = request("inspect", data, "--at", "1", key)
        match, = focus["frames"][0]["marks"]
        assert match["path"] == key and match["text"] == (expected.wrong if wrong else expected.labels[key])
        for theme in ("light", "dark"):
            widths = (448,)
            if stem == "stall" and variant == "original":
                request("render", data, "--width", "386", "--theme", theme, error="render_limit")
                widths = (387, 448)
            for width in widths:
                svg = request("render", data, "--width", str(width), "--theme", theme)
                page(svg, report, width, theme)
                root = ET.fromstring(svg)
                words = root.findall(NS + "text")
                assert "".join(w.text for w in words if w.get("font-size") == "18") == expected.caption
                if width == 448:
                    assert int(root.get("height")) == PAGE_HEIGHT[stem]
        print(stem, variant, key, match["text"], "contradicts the reading" if wrong else "agrees")

    # Equal pictures can share a mistake, and a late rectangle can hide valid text.
    if stem == "bytes":
        assert disagreements({**original.labels, "little1": "65"}, original) == {"little1"}
        swapped = {**original.labels, "littleLabel": "Big endian", "bigLabel": "Little endian"}
        assert disagreements(swapped, original) == {"littleLabel", "bigLabel"}
    if stem == "stall":
        ET.SubElement(art, NS + "rect", x="222", y="132", width="38", height="17", fill="#FAF9F4")
        try:
            check_manual(art, original)
        except AssertionError as error:
            assert error.args == ("paint over labels",)
        else:
            raise AssertionError("Accepted a rectangle covering HOLD")
    assert (HERE / (stem + ".glide")).read_bytes() == source
    assert (HERE / (stem + ".svg")).read_bytes() == manual


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Use python tools/check_lessons.py PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory() as tmp:
        first, second = trace(Path(tmp))
    cli = Path(sys.argv[1]).resolve(strict=True)
    for name in first:
        check(cli, name, first[name], second[name])
    print("PASS  Four correct pairs, four changes and eight deliberately inconsistent addresses.")
