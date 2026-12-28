"""Check the same three fictional CLI exports on each host against one set of bytes."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from check_rows import lock_geometry, spelling, trace
from check_rows_svg import check_samples, transform
from check_svg import NS, page as svg_page

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
PICTURES = ROOT / "docs/design/pictures"


def digest(data):
    return sha256(data).hexdigest()


def require_same(actual, expected):
    if actual != expected:
        offset = next((i for i, pair in enumerate(zip(actual, expected)) if pair[0] != pair[1]),
                      min(len(actual), len(expected)))
        raise ValueError(f"SVG bytes differ at offset {offset}")


def lock(data, report, page, level, boat, dot):
    trace(report, data)
    assert report["pick"] == {"name": "now", "key": "wait", "initial": "wait"}
    row, = [r for r in report["table"]["rows"] if r["key"] == "wait"]
    cell, = [c for c in row["cells"] if c["column"] == "level"]
    assert cell["unit"] == "m" and cell["value"] == spelling(data, cell["span"]) == level
    assert report["caption"] == f"At 4 min the chamber reads {level} m. Gates — Both shut."
    assert report["caption"] in page.findtext(NS + "desc")
    assert lock_geometry(report, boat) == {"enter": (20, 154), "shut": (74, 154), "wait": (236, dot), "go": (290, 46)}
    items = {e.get("id"): e for e in page.iter() if e.get("id")}
    line = items["mark-0-boat"]
    assert line.get("y1") == line.get("y2") == str(boat)
    _, plot = [g for g in page.findall(NS + "g") if g.find(NS + "defs") is not None]
    check_samples(plot, report["frames"][1], 1, items, "light")
    assert [name for name in items if name.startswith("selected-")] == ["selected-1-wait"]
    fixed, cue, _ = plot.findall(NS + "g")
    assert cue is items["selected-1-wait"]
    scale, = transform(fixed.find(NS + "g"), "scale", 1)
    x, y = transform(cue, "translate", 2)
    assert abs(x - 236 * scale) < 1e-6 and abs(y - dot * scale) < 1e-6
    return cell["span"]


def check(program, folder):
    def run(data, verb, *flags):
        p = subprocess.run([program, verb, "-", *flags], cwd=folder, input=data, capture_output=True, timeout=30)
        assert p.returncode == 0 and not p.stderr and p.stdout, (verb, flags, p.returncode, p.stderr[:200])
        assert not list(folder.iterdir()), "Unexpected file from a read-only command"
        return p.stdout

    def export(data, schema, name, theme, width, *pick, changed=False):
        flags = (*pick, "--theme", theme, "--width", str(width))
        summary = json.loads(run(data, "check"))
        report = json.loads(run(data, "inspect", *pick))
        for result in (summary, report):
            assert result["schema"] == schema and result["ok"] is True
        assert summary["bytes"] == len(data)
        if schema == "glide/1":
            assert summary["panels"] == len(report["panels"]) == 1
        else:
            assert summary["command"] == "check" and report["command"] == "inspect"
            assert report["bytes"] == len(data)
        svg = run(data, "render", *flags)
        expected = (PICTURES / name).read_bytes()
        case = "changed" if changed else "original"
        print(f"{case} {schema} {name} {' '.join(flags)} source={digest(data)} bytes={len(svg)} "
              f"svg={digest(svg)} fixture={digest(expected)}")
        return report, svg_page(svg, width, theme), svg, expected

    jobs = (EXAMPLES / "readme/jobs.glide").read_bytes()
    report, _, svg, expected = export(jobs, "glide/1", "readme/jobs-light.svg", "light", 820)
    chain, = report["panels"]
    assert chain["kind"] == "chain"
    assert [(e["from"], e["to"]) for e in chain["edges"]] == [
        ("push", "build"), ("build", "browser"), ("browser", "ready"),
        ("build", "database"), ("database", "ready")]
    require_same(svg, expected)

    wheel = (EXAMPLES / "composition/wheels.glide").read_bytes()
    report, _, svg, expected = export(wheel, "glide-trial/1", "wheels-dark-960.svg", "dark", 960,
                                      "--pick", "exhibit", "dune")
    assert report["pick"] == {"name": "exhibit", "key": "dune", "initial": "kiln"}
    assert report["caption"].startswith("South dune. This wheel has 8 vanes. The recorded reach is 52 cm.")
    frame, = report["frames"]
    assert len(frame["marks"]) == 59 and any(m["path"] == "wheel.sail[7].spar" for m in frame["marks"])
    require_same(svg, expected)

    source = EXAMPLES / "observations/lock.glide"
    data = source.read_bytes()
    args = ("glide-rows/1", "lock-wait.svg", "light", 960, "--pick", "now", "wait")
    report, page, svg, expected = export(data, *args)
    span = lock(data, report, page, "4", 180, 46)
    require_same(svg, expected)
    lower = data[:span["start"]] + b"3.5" + data[span["end"]:]
    report, page, altered, original = export(lower, *args, changed=True)
    assert source.read_bytes() == data and original == expected
    lock(lower, report, page, "3.5", 197, 64)
    try:
        require_same(altered, expected)
    except ValueError:
        print("PASS  Three CLI exports matched and the changed lock was rejected.")
    else:
        raise AssertionError("A changed level matched the original picture")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python tools/check_cli_parity.py PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-exports-") as work:
        check(Path(sys.argv[1]).resolve(), Path(work))
