"""Check actual print text boxes with a local Chromium headless shell.

This optional probe takes the CLI and the browser as explicit arguments.
It uses only the bundled examples and a fresh temporary browser profile.
"""

import base64
import html
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "composition"

# Exercise both image decoding and inline layout. A title can look fine
# against a flat page while its line box extends beyond the backing.
PROBE = """
async function measure() {
  const results = [];
  for (const [name, width, height, data] of cases) {
    const image = new Image();
    image.src = 'data:image/svg+xml;base64,' + data;
    await image.decode();
    const xml = new TextDecoder().decode(Uint8Array.from(atob(data), c => c.charCodeAt(0)));
    const doc = new DOMParser().parseFromString(xml, 'image/svg+xml');
    const svg = document.importNode(doc.documentElement, true);
    document.body.appendChild(svg);
    await document.fonts.ready;
    const sheet = svg.getBoundingClientRect();
    const problems = [];
    const labels = svg.querySelectorAll('text');
    function fits(a, b) {
      const e = 0.1;
      return a.width > 0 && a.height > 0 && a.x >= b.x - e && a.right <= b.right + e
          && a.y >= b.y - e && a.bottom <= b.bottom + e;
    }
    for (const text of labels) {
      const line = text.getBoundingClientRect();
      if (!fits(line, sheet)) problems.push(['sheet', text.textContent]);
      if (text.hasAttribute('data-path')) {
        const panel = text.previousElementSibling.getBoundingClientRect();
        if (!fits(line, panel)) problems.push(['backing', text.getAttribute('data-path')]);
      }
    }
    if (image.naturalWidth !== width || image.naturalHeight !== height ||
        sheet.width !== width || sheet.height !== height) problems.push(['dimensions']);
    results.push([name, labels.length, problems]);
    svg.remove();
  }
  const output = document.createElement('pre');
  output.textContent = JSON.stringify(results);
  document.body.replaceChildren(output);
}
measure().catch(error => { document.body.innerText = String(error); });
"""


def cases(program, work):
    def render(name, data, theme, width, key=None):
        args = [program, "render", "-", "--theme", theme, "--width", str(width)]
        if key:
            args += ["--pick", "exhibit", key]
        result = subprocess.run(args, cwd=work, input=data, capture_output=True, timeout=30)
        assert result.returncode == 0 and not result.stderr, (name, result.stderr[:300])
        root = ET.fromstring(result.stdout)
        assert root.tag == "{http://www.w3.org/2000/svg}svg" and root.get("role") == "img"
        encoded = base64.b64encode(result.stdout).decode("ascii")
        return [name, width, int(root.attrib["height"]), encoded]

    for subject in ("garden", "wheels"):
        data = (EXAMPLES / (subject + ".glide")).read_bytes()
        for width in (320, 960, 1600):
            for theme in ("light", "dark"):
                key = "dune" if subject == "wheels" else None
                yield render(f"{subject}-{theme}-{width}", data, theme, width, key)
    data = (EXAMPLES / "wheels.glide").read_bytes()
    for key in ("reed", "kiln", "pier"):
        yield render(f"wheel-{key}", data, "dark", 320, key)
    quoted = data.replace(b'"Hub"', b'"<g> & \'"').replace(b"Old kiln", b"<script> & water")
    assert quoted != data
    yield render("quoted", quoted, "light", 960)


def run_probe(shell, work, pages, script):
    """Render local data URLs with one temporary browser profile and read a JSON result."""
    doc = work / "measure.html"
    doc.write_text(
        '<!doctype html><meta charset="utf-8">'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
        'img-src data:; script-src \'unsafe-inline\'; style-src \'unsafe-inline\'">'
        '<body><script>const cases = ' + json.dumps(pages) + ";\n" + script + "</script>",
        encoding="utf-8",
    )
    args = [
        shell, "--headless", "--disable-gpu", "--renderer-process-limit=1",
        "--disable-background-networking", "--disable-component-update", "--disable-extensions",
        "--no-first-run", "--disable-default-apps", "--user-data-dir=" + str(work / "profile"),
        "--dump-dom", "--virtual-time-budget=5000", doc.as_uri(),
    ]
    run = subprocess.run(args, cwd=work, capture_output=True, timeout=60)
    assert run.returncode == 0, run.stderr[:300]
    result = re.search(r"<pre>(.+?)</pre>", run.stdout.decode("utf-8", "replace"))
    assert result, run.stdout[-200:]
    return json.loads(html.unescape(result.group(1)))


def measure(program, shell, work):
    pages = list(cases(program, work))
    checked = run_probe(shell, work, pages, PROBE)
    assert [item[0] for item in checked] == [p[0] for p in pages] and len(checked) == 16
    for name, count, problems in checked:
        assert count > 0 and not problems, (name, problems)
    print(f"PASS  {len(checked)} image decodes, inline pages and {sum(x[1] for x in checked)} text boxes.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Run python tools/check_print_browser.py PATH_TO_GLIDE PATH_TO_HEADLESS_SHELL.")
    with tempfile.TemporaryDirectory(prefix="glide-layout-") as folder:
        measure(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(folder))
