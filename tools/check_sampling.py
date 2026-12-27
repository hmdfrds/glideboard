"""Read the model data through the real CLI and compare an SVG with the same selection."""

import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

sys.dont_write_bytecode = True
from check_art_svg import NS, coords, page
from check_composition import EXAMPLES, SCHEMA, spelling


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

    for term in sample["terms"]:
        name = term["name"]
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

    crank = source("crank")
    summary = run(crank, "check")
    assert summary["sample"]["current"] == 90 and "terms" not in summary["sample"]
    base = run(crank, "inspect")
    terms = trace(crank, base)
    assert [r["name"] for r in terms["reach"]["uses"]] == ["rod", "rod", "height", "height"]
    still = run(crank, "inspect", "--sample", "angle", "90.000")
    assert still["sample"]["temporary"] and still["frames"] == base["frames"]
    assert not base["sample"]["temporary"] and still["words"] == base["words"]
    for name, value, data in (("angle", "135", crank), ("cue", "60", source("turntable"))):
        pick = ("--sample", name, value)
        report = run(data, "inspect", *pick)
        info = report["sample"]
        assert info["input"] == value and info["name"] == name and info["temporary"]
        seen = trace(data, report)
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
    trace(crank, focus)
    frame, = focus["frames"]
    call, = frame["instances"]
    anchor, = frame["anchors"]
    assert call["path"] == "block" and anchor["path"] == "block.centre"
    assert not frame["marks"] and [link["name"] for link in call["terms"]] == ["shoeX"]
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
        trace(data, got)
        assert got["pick"]["key"] == "dawn" and got["sample"]["current"] == 180
        assert got["caption"].startswith("{angle} # --sample. At 180 deg")
    print(f"PASS  {calls} model commands, direct links, exact bytes, eight printed poses and typed failures")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_sampling.py PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-sampling-") as tmp:
        verify(Path(sys.argv[1]).resolve(), Path(tmp))
