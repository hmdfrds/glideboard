"""Compare the five editable sources with the command, then try a change to each."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

sys.dont_write_bytecode = True
import check_agent
import check_art_svg
import check_composition
import check_svg
from atlas_observations import check_observations
from atlas_progress import check_progress
from atlas_relations import check_relations
from atlas_steps import check_steps

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "atlas"
CASES = ("steps", "classes", "messages", "observations", "progress")


def files():
    return {p.stem: p.read_bytes() for p in EXAMPLES.glob("*.glide")}


class Trial:
    def __init__(self, atlas, glide, folder):
        self.atlas = atlas
        self.glide = glide
        self.folder = folder
        self.calls = 0
        self.pages_read = 0

    def call(self, program, args, data=b"", status=0):
        self.calls += 1
        proc = subprocess.run([program, *args], input=data, capture_output=True, cwd=self.folder, timeout=15)
        assert proc.returncode == status, (args, proc.returncode, proc.stderr[:400])
        assert not (proc.stdout if status else proc.stderr), args
        assert not any(self.folder.iterdir()), args
        return proc.stderr if status else proc.stdout

    def document(self, case, *args):
        data = self.call(self.atlas, (case, *args))
        header = b"glide 1\n" if case == "progress" else b"glide trial 1\n"
        assert data.startswith(header) and data.endswith(b"\n")
        return data

    def bad(self, case, reason, *args):
        message = self.call(self.atlas, (case, *args), status=2).decode()
        assert message.startswith(f"[{reason}] "), (case, args, message)

    def json(self, data, verb, *args, error=None):
        raw = self.call(self.glide, (verb, "-", *args), data, int(error is not None))
        result = json.loads(raw)
        trial = data.startswith(b"glide trial 1\n")
        assert result["schema"] == ("glide-trial/1" if trial else "glide/1")
        assert result["ok"] is (error is None)
        if error:
            assert result["diagnostics"][0]["code"] == error, (verb, args, result)
            assert not {"frames", "words", "panels", "before", "after", "changed"}.intersection(result)
        elif trial:
            assert result["bytes"] == len(data) and result["command"] == verb
        return result

    def inspect(self, data, *flags):
        return self.json(data, "inspect", *flags)

    def failure(self, data, code, verb, *args):
        self.json(data, verb, *args, error=code)

    @staticmethod
    def broken(fn, reason, *args):
        try:
            fn(*args)
        except AssertionError as exc:
            assert str(exc) == reason, (fn.__name__, exc, reason)
        else:
            raise AssertionError(f"{fn.__name__} missed {reason}")

    def pages(self, data, report, *flags):
        pages = []
        trial = report["schema"] == "glide-trial/1"
        if trial:
            caption = report["caption"]
        else:
            panel, = [p for p in report["panels"] if p["kind"] == "caption"]
            caption = panel["text"]
        for width in (320, 960):
            for theme in ("light", "dark"):
                args = ("render", "-", *flags, "--width", str(width), "--theme", theme)
                svg = self.call(self.glide, args, data)
                if trial:
                    check_art_svg.page(svg, report, width, theme)
                    root = ET.fromstring(svg)
                else:
                    root = check_svg.page(svg, width, theme)
                # Match the reading on the page itself. Its duplicate in the
                # description or the cells above a chart cannot substitute.
                lines = [t for t in root.findall(check_svg.NS + "text") if t.get("font-size") == "18"]
                assert "".join(t.text or "" for t in lines) == caption, (width, theme, caption, lines)
                assert caption in root.findtext(check_svg.NS + "desc")
                pages.append((width, theme, root))
                self.pages_read += 1
        return pages


def defaults(run, prepared):
    help_text = run.call(run.atlas, ["--help"])
    assert help_text == run.call(run.atlas, []) and all(c.encode() in help_text for c in CASES)
    run.bad("unlisted", "usage")
    run.bad("steps", "usage", *(("--append", "A") * 32))
    schema = json.loads(run.call(run.glide, ["schema"]))
    check_agent.catalog(schema)
    check_composition.catalog(schema)
    paths = {"steps": "title4", "classes": "listCount", "messages": "reply", "observations": "bars.garden"}

    def focus(verb, stdin, *flags, data):
        assert stdin == "-"
        return run.json(data, verb, *flags)

    assert set(prepared) == set(CASES)
    assert prepared["classes"] == run.document("classes", "--lists-per-task", "1")
    assert prepared["messages"] == run.document("messages", "--lanes", "Desk", "Store", "Bay",
                                                "--order", "call", "reply", "signal")
    assert prepared["progress"] == run.document("progress", "--delivered", "7")
    for case in CASES:
        data = prepared[case]
        assert run.document(case) == data, case
        run.json(data, "check")
        if case == "progress":
            run.failure(data, "unknown_fact", "inspect", "--preview", "missing", "8")
            continue
        pick = ("--pick", "day", "today") if case == "observations" else ()
        report = run.inspect(data, *pick)
        if pick:
            run.failure(data, "unknown_row", "inspect", "--pick", "day", "lost")
        else:
            check_composition.trace(report, data)
            run.failure(data, "unknown_occurrence", "inspect", "--at", "1", "lost")
        check_composition.focus(focus, data, report, 1, paths[case], *pick)


def check(atlas, glide, folder):
    prepared = files()
    run = Trial(atlas, glide, folder)
    defaults(run, prepared)
    check_steps(run)
    check_relations(run)
    check_observations(run)
    check_progress(run)
    assert files() == prepared
    print(f"Atlas checked {run.calls} commands including {run.pages_read} themed SVG exports.")
    print("PASS  Five atlas edits, both themes, source traces and wrong answers.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Run python tools/check_atlas.py PATH_TO_GLIDEATLAS PATH_TO_GLIDE with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="glide-atlas-") as work:
        check(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(work))
