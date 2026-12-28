"""Compare four pairs of literal drawings to the output of a small Blood program."""

from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

from check_art_svg import NS, colour, page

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
        b'Workspace {\n    members: ["pkg/*"]\n    toolchain: "0.0.25"\n}\n'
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
        if variant == "original":
            challenge_positions(stem, points)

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
