"""Read the model data through the real CLI and compare an SVG with the same selection."""

from copy import deepcopy
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

sys.dont_write_bytecode = True
from check_art_svg import NS, coords, page
from check_choices import span as source_span
from check_composition import EXAMPLES, SCHEMA, spelling


# Each reference in examples/composition/crank.glide has its own source use.
CRANK_USES = {
    "angle": (), "radius": (), "rod": (),
    "horizontal": ("radius", "angle"), "height": ("radius", "angle"),
    "reach": ("rod", "rod", "height", "height"), "slider": ("horizontal", "reach"),
    "pinX": ("horizontal",), "pinY": ("height",), "shoeX": ("slider",),
}

# A part's call owns the references that position its fixed shapes and anchors.
PIN_TERMS = ("pinX", "pinY")
CRANK_LINKS = {
    "instances": {"block": ("shoeX",), "hub": (), "pin": PIN_TERMS, "guide": ()},
    "anchors": {f"{part}.centre": () for part in ("block", "hub", "pin", "guide")},
    "marks": {
        **dict.fromkeys("upper lower axis west middle east block.outer block.inner first second".split(), ()),
        **{f"{part}.{mark}": () for part in ("hub", "pin", "guide") for mark in ("edge", "rim", "bolt")},
        "driver": PIN_TERMS, "arm": PIN_TERMS,
    },
}


def trace(data, report):
    sample = report["sample"]
    assert spelling(data, sample["span"]) == sample["name"]
    assert float(spelling(data, sample["initial_span"])) == sample["initial"]
    assert float(spelling(data, sample["step_span"])) == sample["step"]
    domain = spelling(data, sample["domain_span"]).split()[0]
    assert list(map(float, domain.split(".."))) == [sample["low"], sample["high"]]
    assert float(sample["input"]) == sample["current"]
    assert 0 < sample["steps"] <= 512 and 0 <= sample["work"] <= 256
    seen = {}

    def check(link, statement):
        span = link["span"]
        assert statement["start"] <= span["start"] < span["end"] <= statement["end"]
        name = spelling(data, span)
        assert link["name"] == name and seen[name]["span"] == link["declaration"]
        return name

    after = 0
    for term in sample["terms"]:
        name = term["name"]
        statement, span = term["statement"], term["span"]
        assert statement["start"] >= after, name
        assert statement["start"] <= span["start"] < span["end"] <= statement["end"], (name, "declaration")
        after = statement["end"]
        assert name == spelling(data, term["span"]) and name not in seen
        definition = spelling(data, term["statement"])
        assert definition.startswith(("drive " if not seen else "let ") + name + " = ")
        end = term["span"]["end"]
        for operand in term["uses"]:
            assert operand["span"]["start"] > end
            check(operand, term["statement"])
            end = operand["span"]["end"]
        seen[name] = term
    assert next(iter(seen)) == sample["name"]
    for word in report["words"]:
        if "term" in word:
            assert "cell" not in word
            key = check(word["term"], word["span"])
            assert spelling(data, word["span"]) == "{" + key + "}"
            assert word["text"] == seen[key]["display"]
    assert "".join(word["text"] for word in report["words"]) == report["caption"]
    for frame in report["frames"]:
        for item in frame["instances"] + frame["anchors"] + frame["marks"]:
            for link in item.get("terms", []):
                check(link, item["statement"])
    return seen


def crank_model(data, report):
    # Focus narrows frame items. It must retain the entire ordered calculation.
    terms = trace(data, report)
    assert list(terms) == list(CRANK_USES)
    for name, expected in CRANK_USES.items():
        actual = tuple(r["name"] for r in terms[name]["uses"])
        assert actual == expected, (name, expected, actual)
    # Each word in this fixture consumes the next bytes of the final say.
    # A table cell earlier in the source contains a literal "{angle}" too.
    at = data.rindex(b'say "') + 5
    for word in report["words"]:
        token = spelling(data, word["span"])
        assert word["span"]["start"] == at, ("caption", token)
        at = word["span"]["end"]
    assert data[at:at + 1] == b'"'
    words = [word["term"]["name"] for word in report["words"] if "term" in word]
    assert words == ["angle", "slider", "radius", "rod"], words
    return terms


def crank_trace(data, report):
    terms = crank_model(data, report)
    frame, = report["frames"]
    lines = data.splitlines()
    # These two parts have identical anchors. Resolve each parent against
    # the fixture's part body so a borrowed statement cannot pass by spelling.
    owners = {"block": "shoe", "hub": "bearing", "pin": "bearing", "guide": "bearing"}
    bounds = {}
    for part in set(owners.values()):
        first = data.index(f"part {part}(".encode())
        bounds[part] = (first, data.index(b"\n}", first))
    for kind, expected in CRANK_LINKS.items():
        items = frame[kind]
        paths = [item["path"] for item in items]
        assert len(paths) == len(expected) and set(paths) == expected.keys(), (kind, paths)
        for item in items:
            path, statement = item["path"], item["statement"]
            name = path.rsplit(".", 1)[-1]
            prefix = "anchor " if kind == "anchors" else ""
            line = spelling(data, statement)
            assert line == lines[statement["line"] - 1].strip().decode()
            assert line.startswith(f"{prefix}{name} = "), path
            assert spelling(data, item["span"]) == name and item["span"]["line"] == statement["line"], path
            if kind == "instances":
                part = owners[path]
                assert item["part"] == spelling(data, item["call"]) == spelling(data, item["definition"]) == part
                assert item["definition"]["start"] == bounds[part][0] + len(b"part ")
                assert statement["start"] <= item["call"]["start"] < item["call"]["end"] <= statement["end"], (path, "call")
            elif "." in path:
                part = owners[path.split(".", 1)[0]]
                start, end = bounds[part]
                assert start < statement["start"] < statement["end"] <= end, (path, part)
            anchors = [link["path"] for link in item["links"]]
            assert anchors == (["block.centre"] if path in {"arm", "guide"} else []), (path, anchors)
            for anchor in item["links"]:
                assert spelling(data, anchor["span"]) == anchor["path"]
                assert anchor["span"]["line"] == statement["line"], path
            if not expected[path]:
                assert "terms" not in item, path
            links = item.get("terms", [])
            actual = tuple(link["name"] for link in links)
            assert actual == expected[path], (path, expected[path], actual)
            # Each occurrence needs its own bytes, even for a repeated name.
            end = statement["start"]
            for link in links:
                assert link["span"]["start"] >= end, path
                end = link["span"]["end"]
    return terms


def joined_trace(data, report):
    crank_trace(data, report)
    assert report["pick"]["key"] == "dawn" and report["sample"]["current"] == 180
    assert report["caption"].startswith("{angle} # --sample. At 180 deg")
    row, = [r for r in report["table"]["rows"] if r["key"] == "dawn"]
    cell, = row["cells"]
    assert cell["column"] == "note" and spelling(data, cell["span"]) == '"{angle} # --sample"'
    word, = [w for w in report["words"] if spelling(data, w["span"]) == "{seen.note}"]
    assert word.get("cell") == dict(key="dawn", column="note", span=cell["span"]), ("dawn", "note")
    assert word["text"] == cell["value"] == "{angle} # --sample"


def require_mismatch(check, data, altered, expected):
    try:
        check(data, altered)
    except AssertionError as error:
        assert error.args == (expected,), error
        return
    raise AssertionError(f"accepted incorrect source links: {expected}")


def reject_bad_crank_links(data, report):
    # Each remaining link still spells a real operand and has its original
    # declaration. Only the ordered list for this path has changed.
    rejected = set()
    for kind, path, corrupted in (("instances", "pin", ("pinX",)),
                                  ("marks", "driver", ("pinY",)),
                                  ("marks", "driver", ("pinY", "pinX"))):
        bad = deepcopy(report)
        item = next(obj for obj in bad["frames"][0][kind] if obj["path"] == path)
        if len(corrupted) == 1:
            item["terms"].pop(1 if path == "pin" else 0)
        else:
            item["terms"].reverse()
        problem = (path, PIN_TERMS, corrupted)
        require_mismatch(crank_trace, data, bad, problem)
        rejected.add((path, corrupted))

    # Equal spellings in two parts must retain distinct owners.
    bad = deepcopy(report)
    anchors = {a["path"]: a for a in bad["frames"][0]["anchors"]}
    for field in ("statement", "span"):
        anchors["block.centre"][field] = anchors["pin.centre"][field]
    problem = ("block.centre", "shoe")
    require_mismatch(crank_trace, data, bad, problem)
    rejected.add(problem)

    calls = {i["path"]: i for i in report["frames"][0]["instances"]}
    bad = deepcopy(report)
    pin = next(i for i in bad["frames"][0]["instances"] if i["path"] == "pin")
    pin["call"] = calls["hub"]["call"]
    problem = ("pin", "call")
    require_mismatch(crank_trace, data, bad, problem)
    rejected.add(problem)

    # Make every rod link agree with the same wrong declaration. A spelling
    # check alone cannot distinguish the first use from the definition.
    bad = deepcopy(report)
    terms = {t["name"]: t for t in bad["sample"]["terms"]}
    wrong = terms["reach"]["uses"][0]["span"]
    terms["rod"]["span"] = wrong
    links = [ref for term in terms.values() for ref in term["uses"]]
    links.extend(w["term"] for w in bad["words"] if "term" in w)
    for ref in links:
        if ref["name"] == "rod":
            ref["declaration"] = wrong
    problem = ("rod", "declaration")
    require_mismatch(crank_trace, data, bad, problem)
    rejected.add(problem)
    return rejected


def verify(cli, folder):
    calls = 0
    path = folder / "Fictional model.glide"

    def run(data, verb, *args, error=None, status=1):
        nonlocal calls
        calls += 1
        path.write_bytes(data)
        result = subprocess.run([cli, verb, path, *args], cwd=folder, capture_output=True,
                                stdin=subprocess.DEVNULL, timeout=20)
        assert path.read_bytes() == data and set(folder.iterdir()) == {path}
        assert result.returncode == (status if error else 0), (args, result.stderr[:300])
        if error:
            out = json.loads(result.stderr)
            assert out["ok"] is False and out["diagnostics"][0]["code"] == error
            assert not result.stdout and "frames" not in out and "sample" not in out
            return
        assert result.stdout and not result.stderr
        if verb == "render":
            return result.stdout
        if "--text" in args:
            return result.stdout.decode()
        out = json.loads(result.stdout)
        assert out["ok"] is True and out["schema"] == SCHEMA and out["bytes"] == len(data)
        return out

    schema = json.loads(subprocess.check_output([cli, "schema"], cwd=folder, timeout=20))
    trial = schema["trial"]
    assert trial["drive_units"] == ["", "m", "cm", "min", "deg"]
    assert (trial["max_samples"], trial["max_calculations"]) == (512, 64)
    assert (trial["max_expression_depth"], trial["max_expression_nodes"]) == (16, 256)
    for verb in ("inspect", "render"):
        assert trial["commands"][verb]["flags"]["--sample"]["args"] == ["NAME", "VALUE"]
        for earlier in (schema, schema["rows"]):
            assert "--sample" not in earlier["commands"][verb]["flags"]
    assert "--sample" not in trial["commands"]["check"]["flags"]

    def source(name):
        data = (EXAMPLES / (name + ".glide")).read_text(encoding="utf-8")
        return ("\ufeff" + data.rstrip("\n").replace("\n", "\r\n")).encode()

    # Use the exact article a reader can copy, including the negative endpoint.
    article = (EXAMPLES.parents[1] / "docs/models.md").read_text(encoding="utf-8")
    exercise = article.split("```text\n", 1)[1].split("```", 1)[0].encode()
    for angle, x in ((-30, 45), (0, 72), (30, 99)):
        doc = run(exercise, "inspect", "--sample", "angle", str(angle))
        trace(exercise, doc)
        assert doc["caption"] == f"The cable is at {angle} deg from vertical."
        line, pivot, bob = doc["frames"][0]["marks"]
        assert line["a"] == pivot["centre"] and line["b"] == bob["centre"]
        point = bob["centre"]
        assert abs(point["x"] - x) < .001
        assert abs(point["y"] - (22 + (54**2 - (x - 72)**2)**.5)) < .001

    # Exercise the shipped drawing as well as the small library fixture.
    kite = (EXAMPLES / "kite.glide").read_bytes()
    assert run(kite, "check")["sample"]["current"] == 42
    for value, x in ((38, 25), (42, 145), (46, 265)):
        args = ("--pick", "view", "park", "--sample", "ribbon", str(value))
        picture = run(kite, "inspect", *args)
        assert list(trace(kite, picture)) == ["ribbon", "ribbonX"]
        assert picture["pick"]["key"] == "park" and picture["sample"]["current"] == value
        dot, = [m for m in picture["frames"][0]["marks"] if m["path"] == "marker.dot"]
        assert dot["centre"] == {"x": x, "y": 218}
        assert picture["caption"] == f"Kite height · lower bound 38 m · upper bound 45 m. Ribbon at {value} m."
    assert kite.count(b"yard 38 46") == 1
    run(kite.replace(b"yard 38 46", b"yard 47 46"), "check", error="reversed_interval")

    # One input moves the water, its label and the reading. The typed count stays.
    rain = source("rain")
    for value, y in ((4, 72), (7, 42)):
        pick = ("--sample", "depth", str(value))
        picture = run(rain, "inspect", *pick)
        marks = {m["path"]: m for m in picture["frames"][0]["marks"]}
        assert marks["water"]["a"]["y"] == marks["water"]["b"]["y"] == y
        assert picture["caption"] == f"The gauge holds {value} cm of rain."
        assert marks["marks"]["text"] == "4 marks" and "words" not in marks["marks"]
        assert marks["rain"]["text"] == f"Rain {value} cm"
        text, use = marks["rain"]["words"]
        assert text["text"] == "Rain " and "term" not in text and use["term"]["name"] == "depth"
        assert rain[use["span"]["start"]:use["span"]["end"]] == b"{depth}"
        # One mark on its own has the same words. The water names its teal in another place.
        focus = run(rain, "inspect", *pick, "--at", "1", "rain")
        assert [m["words"] for m in focus["frames"][0]["marks"]] == [marks["rain"]["words"]]
        site, = focus["paint_scope"]["sites"]
        assert site["spelling"] == "teal" and site["readers"] == [{"frame": 1, "path": "rain"}]
        page_text = run(rain, "render", *pick, "--width", "448")
        assert f">Rain {value} cm</text>".encode() in page_text and b">4 marks</text>" in page_text

    crank = source("crank")
    summary = run(crank, "check")
    assert summary["sample"]["current"] == 90 and "terms" not in summary["sample"]
    base = run(crank, "inspect")
    crank_trace(crank, base)
    rejected = reject_bad_crank_links(crank, base)
    still = run(crank, "inspect", "--sample", "angle", "90.000")
    crank_trace(crank, still)
    assert still["sample"]["temporary"] and still["frames"] == base["frames"]
    assert not base["sample"]["temporary"] and still["words"] == base["words"]
    for name, value, data in (("angle", "135", crank), ("cue", "60", source("turntable"))):
        pick = ("--sample", name, value)
        report = run(data, "inspect", *pick)
        info = report["sample"]
        assert info["input"] == value and info["name"] == name and info["temporary"]
        seen = crank_trace(data, report) if name == "angle" else trace(data, report)
        text = run(data, "inspect", "--text", *pick)
        assert info["reading"] in text and report["caption"] in text
        assert "≈" in report["caption"] and seen["reach"]["display"].startswith("≈")
        for width in (320, 960):
            for theme in ("light", "dark"):
                svg = run(data, "render", *pick, "--theme", theme, "--width", str(width))
                page(svg, report, width, theme)
                root = ET.fromstring(svg)
                assert info["reading"] in root[1].text
                if name == "angle":
                    # A fixed backing must clear the pin throughout the turn,
                    # including between cardinal headings. The pin has radius 12.
                    group, = root.findall(NS + "g")
                    scale = float(group[1].get("width")) / 350
                    _, backing, title, *_ = group[2]
                    assert title.text == "CRANK"
                    x, y, w, h = coords(backing, "x", "y", "width", "height")
                    dx = 100 * scale - x - w
                    dy = 110 * scale - y - h
                    assert min(dx, dy) > 0 and math.hypot(dx, dy) > (75 + 12) * scale

    focus = run(crank, "inspect", "--sample", "angle", "12", "--at", "1", "block.centre")
    crank_model(crank, focus)
    altered = deepcopy(focus)
    reach = next(t for t in altered["sample"]["terms"] if t["name"] == "reach")
    reach["uses"].pop(1)
    missing = ("rod", "height", "height")
    require_mismatch(crank_model, crank, altered, ("reach", CRANK_USES["reach"], missing))
    rejected.add(("reach", missing))
    frame, = focus["frames"]
    call, = frame["instances"]
    anchor, = frame["anchors"]
    assert call["path"] == "block" and anchor["path"] == "block.centre"
    # Changing the angle and focusing a part can change geometry and selection,
    # but neither operation can move its declaration to a different part.
    for kind, item in (("instances", call), ("anchors", anchor)):
        same, = [m for m in base["frames"][0][kind] if m["path"] == item["path"]]
        for field in ("statement", "span", "call", "definition", "terms"):
            assert item.get(field) == same.get(field), (item["path"], field)
    assert call["links"] == anchor["links"] == []
    assert not frame["marks"] and "terms" not in anchor
    assert [link["name"] for link in call["terms"]] == ["shoeX"]
    run(crank, "render", "--sample", "angle", "20.5", error="off_grid")
    run(crank, "inspect", "--sample", "unknown", "90", error="unknown_drive")
    run(crank, "inspect", "--sample", "angle", "2.1111", error="usage", status=2)
    run(crank, "inspect", "--sample", "angle", "90", "--sample", "angle", "0", error="usage", status=2)
    run(crank, "set", "angle", "0", "--expect", "90", error="read_only_trial")
    run(crank.replace(b"let rod = 5", b"let rod = 1"), "render", error="sqrt_domain")
    run(source("garden"), "inspect", "--sample", "angle", "0", error="unknown_drive")
    run(b"glide 1\n", "inspect", "--sample", "angle", "0", error="expected_trial")
    run(b"glide rows 1\n", "render", "--sample", "angle", "0", error="expected_trial")
    run(crank.replace(b"sin(angle)", b"sin(angle / 1 deg)"), "check", error="formula_unit")
    run(crank.replace(b"let rod = 5", b"let rod = reach"), "check", error="unknown_term")

    # A literal cell may contain placeholder-looking words, including a model name.
    labels = b'  dawn "{angle} # --sample"\n  dusk "Second visit"\n'
    table = b"rows visits(note text) {\n" + labels + b"}\npick seen from visits at dusk\n"
    joined = crank.replace(b"drive angle", table + b"drive angle").replace(b'say "At', b'say "{seen.note}. At')
    for data in (joined, joined.replace(labels, b"".join(reversed(labels.splitlines(keepends=True))))):
        got = run(data, "inspect", "--sample", "angle", "180", "--pick", "seen", "dawn")
        joined_trace(data, got)
        bad = deepcopy(got)
        cell_word, = [w for w in bad["words"] if "cell" in w]
        del cell_word["cell"]
        require_mismatch(joined_trace, data, bad, ("dawn", "note"))
        rejected.add(("dawn", "note"))

        bad = deepcopy(got)
        word, = [w for w in bad["words"] if w.get("term", {}).get("name") == "angle"]
        wrong = data.index(b"{angle}")
        assert wrong < data.index(b'say "')
        word["span"] = source_span(data, wrong, "{angle}")
        word["term"]["span"] = source_span(data, wrong + 1, "angle")
        require_mismatch(joined_trace, data, bad, ("caption", "{angle}"))
        rejected.add(("caption", "{angle}"))
    assert rejected == {("pin", ("pinX",)), ("driver", ("pinY",)), ("driver", ("pinY", "pinX")),
                        ("reach", ("rod", "height", "height")), ("rod", "declaration"),
                        ("block.centre", "shoe"), ("dawn", "note"), ("pin", "call"), ("caption", "{angle}")}
    print(f"PASS  {calls} model commands, ordered links and {len(rejected)} corruptions, "
          "pin, driver, operand order, repeated operand, declaration, anchor, cell, call and caption, three kite positions and eight printed poses")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_sampling.py PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-sampling-") as tmp:
        verify(Path(sys.argv[1]).resolve(), Path(tmp))
