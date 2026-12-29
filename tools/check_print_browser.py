"""Check print text boxes, covered paint and arrows with a local Chromium headless shell.

This optional probe takes the CLI and the browser as explicit arguments.
It uses only local fixtures and a fresh temporary browser profile.
"""

import base64
from copy import deepcopy
import html
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

sys.dont_write_bytecode = True
from check_art_svg import PALETTE, coords
from check_questions import reject
from static_svg import NS, static_svg

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "composition"

# Exercise both image decoding and inline layout. A title can look fine
# against a flat page while its line box extends beyond the backing.
PROBE = """
function inline(data) {
  const xml = new TextDecoder().decode(Uint8Array.from(atob(data), c => c.charCodeAt(0)));
  const doc = new DOMParser().parseFromString(xml, 'image/svg+xml');
  const svg = document.importNode(doc.documentElement, true);
  document.body.appendChild(svg);
  return svg;
}

async function paint(data) {
  const svg = inline(data);
  const cover = svg.querySelector('circle[data-path="cover"]');
  svg.remove();
  const canvas = document.createElement('canvas');
  canvas.width = 320;
  canvas.height = svg.height.baseVal.value;
  const ctx = canvas.getContext('2d', {willReadFrequently: true});
  async function sample(uri) {
    const image = new Image();
    image.src = uri;
    await image.decode();
    if (image.naturalWidth !== canvas.width || image.naturalHeight !== canvas.height)
      throw new Error('Unexpected paint dimensions');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(image, 0, 0);
    // At 6.8 pixels per unit, (30,20) lies 204 px from the left of the
    // drawing and 136 px above the bottom. Leave 24 px for each margin.
    const centre = ctx.getImageData(228, canvas.height - 160, 1, 1).data;
    return {centre: Array.from(centre), pixels: ctx.getImageData(0, 0, canvas.width, canvas.height).data};
  }
  const changed = () => sample('data:image/svg+xml;charset=utf-8,' +
      encodeURIComponent(new XMLSerializer().serializeToString(svg)));
  const original = await sample('data:image/svg+xml;base64,' + data);
  cover.setAttribute('stroke', cover.getAttribute('fill'));
  cover.setAttribute('stroke-width', '0.5');
  cover.setAttribute('fill', 'none');
  const hollow = await changed();
  cover.remove();
  const uncovered = await changed();
  if (!hollow.pixels.some((v, i) => v !== uncovered.pixels[i]))
    throw new Error('Missing outline on the hollow cover');
  return [original, uncovered, hollow];
}

async function arrow(data) {
  const image = new Image();
  image.src = 'data:image/svg+xml;base64,' + data;
  await image.decode();
  const canvas = document.createElement('canvas');
  canvas.width = image.naturalWidth;
  canvas.height = image.naturalHeight;
  const ctx = canvas.getContext('2d', {willReadFrequently: true});
  ctx.drawImage(image, 0, 0);
  // 272 / 100 = 2.72. The 163.2 px frame takes 164 px above the bottom margin.
  const top = canvas.height - 24 - 164;
  const points = [[35,20], [76,18], [76,22], [20,20], [50,20], [65,20], [80,20],
                  [72,16], [72,24], [35,24], [35,22]];
  return points.map(([x, y]) => Array.from(ctx.getImageData(
      Math.floor(24 + x * 2.72), Math.floor(top + y * 2.72), 1, 1).data));
}

async function measure() {
  const results = [];
  for (const [name, width, height, data] of cases.layouts) {
    const image = new Image();
    image.src = 'data:image/svg+xml;base64,' + data;
    await image.decode();
    const svg = inline(data);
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
  const covers = [];
  for (const [theme, before, after] of cases.paint) {
    const first = await paint(before);
    const last = await paint(after);
    covers.push([theme, ...first.map(({centre, pixels}, i) => {
      const second = last[i];
      const same = pixels.length === second.pixels.length && pixels.every((v, j) => v === second.pixels[j]);
      return [centre, second.centre, same];
    })]);
  }
  const arrows = [];
  for (const [theme, images] of cases.arrows) {
    const samples = [];
    for (const image of images) samples.push(await arrow(image));
    arrows.push([theme, samples]);
  }
  const output = document.createElement('pre');
  output.textContent = JSON.stringify([results, covers, arrows]);
  document.body.replaceChildren(output);
}
measure().catch(error => { document.body.innerText = String(error); });
"""


def export(program, work, name, data, theme, width, key=None):
    args = [program, "render", "-", "--theme", theme, "--width", str(width)]
    if key:
        args += ["--pick", "exhibit", key]
    result = subprocess.run(args, cwd=work, input=data, capture_output=True, timeout=30)
    assert result.returncode == 0 and not result.stderr, (name, result.stderr[:300])
    root = static_svg(result.stdout)
    assert int(root.attrib["width"]) == width
    return root, base64.b64encode(result.stdout).decode("ascii")


def cases(program, work):
    def render(name, data, theme, width, key=None):
        root, encoded = export(program, work, name, data, theme, width, key)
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


def cover_frame(root, theme, role):
    """Locate both dots independently of the browser's point calculation."""
    frame, = root.findall(NS + "g")
    height = int(root.get("height"))
    assert root.get("viewBox") == f"0 0 320 {height}", "wrong paint viewport"
    top = height - 24 - 272
    assert frame.get("transform") == f"translate(24 {top})" and top > 0
    defs, paper, clip = frame
    assert defs[0].get("id") == "clip-1" and clip.attrib == {"clip-path": "url(#clip-1)"}
    assert coords(defs[0][0], "width", "height") == coords(paper, "width", "height") == [272, 272]
    group, = clip
    assert group.get("transform") == "scale(6.8)"
    assert [m.get("data-path") for m in group] == ["first.inner.dot", "second.inner.dot", "cover"], "dot order"
    for node, x, radius, paint in zip(group, (10, 30, 30), (2, 2, 5), ("teal", role, "ink")):
        assert node.tag == NS + "circle" and coords(node, "cx", "cy", "r") == [x, 20, radius]
        assert node.get("fill") == PALETTE[theme][paint]
    return group


def paint_cases(program, work):
    from check_paint_scope import covered_sources

    original, changed = covered_sources()
    for theme in ("light", "dark"):
        pair = []
        for role, data in (("teal", original), ("gold", changed)):
            root, encoded = export(program, work, role, data, theme, 320)
            group = cover_frame(root, theme, role)
            if role == "teal":
                missing = deepcopy(root)
                del cover_frame(missing, theme, role)[0]
                reject("dot order", cover_frame, missing, theme, role)
                shifted = deepcopy(root)
                shifted.set("viewBox", f"0 0 640 {root.get('height')}")
                reject("wrong paint viewport", cover_frame, shifted, theme, role)
                group[1].set("fill", PALETTE[theme]["gold"])
                expected = ET.tostring(root)
            else:
                assert ET.tostring(root) == expected
            pair.append(encoded)
        yield [theme, *pair]


def check_covers(results):
    assert [row[0] for row in results] == ["light", "dark"]
    for theme, original, uncovered, hollow in results:
        ink, teal, gold = ([*bytes.fromhex(PALETTE[theme][name][1:]), 255] for name in ("ink", "teal", "gold"))

        def covered(pair):
            before, after, same = pair
            assert before == after, "changed centre under cover"
            assert before == ink and same is True, (theme, pair)

        covered(original)
        assert uncovered == hollow == [teal, gold, False], (theme, uncovered, hollow)
        reject("changed centre under cover", covered, hollow)


def arrow_cases(program, work):
    source = b"""glide trial 1
part peg() {
  anchor tip = (0,0)
}
frame 100 60 fill paper {
  a = peg() at (20,20)
  b = peg() at (80,20)
  band = line (28,20) (54,20) stroke ink width 12
  edge = a.tip -> b.tip stroke ink width 2
}
say "A single direction."
"""
    for theme in ("light", "dark"):
        root, encoded = export(program, work, "edge", source, theme, 320)
        frame, = root.findall(NS + "g")
        top = int(root.get("height")) - 188
        assert top > 0 and frame.get("transform") == f"translate(24 {top})"
        assert frame[2][0].get("transform") == "scale(2.72)"
        assert [m.get("data-path") for m in frame[2][0]] == ["band", "edge"]
        # Put a 5 px paper patch over one stroke at a time, after the entire
        # drawing. Leave the tip, wing ends and middle of the shaft intact.
        data = base64.b64decode(encoded)
        images = [encoded]
        for x, y in ((119, 54), (230, 48), (230, 59)):
            patch = (f'<rect x="{x - 2}" y="{top + y - 2}" width="5" height="5" '
                     f'fill="{PALETTE[theme]["paper"]}"/>').encode()
            altered = data.replace(b"</svg>", patch + b"</svg>")
            assert altered != data
            images.append(base64.b64encode(altered).decode("ascii"))
        yield [theme, images]


def check_arrows(results):
    assert [theme for theme, _ in results] == ["light", "dark"]
    for theme, samples in results:
        ink, paper = ([*bytes.fromhex(PALETTE[theme][name][1:]), 255] for name in ("ink", "paper"))
        # The band remains at y=24. Opaque paper separates it from the shaft at y=22.
        expected = [ink] * 10 + [paper]

        def visible(points):
            assert points == expected, "obscured arrow stroke"

        assert len(samples) == 4
        visible(samples[0])
        for i, altered in enumerate(samples[1:]):
            assert altered == expected[:i] + [paper] + expected[i+1:], (theme, i, altered)
            reject("obscured arrow stroke", visible, altered)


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
    inputs = dict(layouts=pages, paint=list(paint_cases(program, work)), arrows=list(arrow_cases(program, work)))
    checked, covers, arrows = run_probe(shell, work, inputs, PROBE)
    assert [item[0] for item in checked] == [p[0] for p in pages] and len(checked) == 16
    for name, count, problems in checked:
        assert count > 0 and not problems, (name, problems)
    boxes = sum(x[1] for x in checked)
    assert boxes == 358, boxes
    check_covers(covers)
    check_arrows(arrows)
    print(f"PASS  {len(checked)} print layouts, {boxes} text boxes, 4 paint renders, "
          "12 cover images and 2 hollow covers rejected. 2 arrow renders and 6 obscured strokes rejected.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Run python tools/check_print_browser.py PATH_TO_GLIDE PATH_TO_HEADLESS_SHELL.")
    with tempfile.TemporaryDirectory(prefix="glide-layout-") as folder:
        measure(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(folder))
