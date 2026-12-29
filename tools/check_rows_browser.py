"""Check a plotted observation over matching artwork in a software-rendered browser."""

import argparse
import base64
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from check_print_browser import run_probe
from check_rows_svg import NUMBER_WIDTHS
from check_rows_view import EXAMPLES, paper_bands, visible_rim
from check_svg import ROLES


PROBE = """
async function inspect() {
  const results = [];
  for (const [theme, data] of cases) {
    const xml = new TextDecoder().decode(Uint8Array.from(atob(data), b => b.charCodeAt(0)));
    const svg = document.importNode(new DOMParser().parseFromString(xml, 'image/svg+xml').documentElement, true);
    document.body.appendChild(svg);
    const dot = svg.querySelector('#mark-1-dot-go');
    const m = dot.getCTM();
    const {x, y} = new DOMPoint(dot.cx.baseVal.value, dot.cy.baseVal.value).matrixTransform(m);
    const r = dot.r.baseVal.value * m.a;
    const left = Math.floor(x) - 24, top = Math.floor(y) - 24;
    const numbers = Array.from(svg.querySelectorAll('text[text-anchor]'), t => {
      const box = t.getBBox();
      return [t.textContent, box.width, box.height];
    });
    const patch = document.createElement('canvas');
    patch.width = patch.height = 48;
    const ctx = patch.getContext('2d');
    async function sample(uri) {
      const image = new Image();
      image.src = uri;
      await image.decode();
      ctx.drawImage(image, left, top, 48, 48, 0, 0, 48, 48);
      return Array.from(ctx.getImageData(0, 0, 48, 48).data);
    }
    const pixels = await sample('data:image/svg+xml;base64,' + data);
    const png = patch.toDataURL().split(',')[1];
    const rim = dot.nextElementSibling;
    let hidden = null;
    if (rim) {
      // The same measured point without visible paper must fail the edge check.
      rim.firstElementChild.setAttribute('stroke-opacity', '0');
      const altered = new XMLSerializer().serializeToString(svg);
      hidden = await sample('data:image/svg+xml;charset=utf-8,' + encodeURIComponent(altered));
      rim.firstElementChild.removeAttribute('stroke-opacity');
    }
    // Keep the tested points inside the viewport even in a small headless window.
    svg.style.cssText = 'position:fixed; left:' + (180-x) + 'px; top:' + (80-y) + 'px';
    const hit = document.elementFromPoint(180, 80);
    const ring = svg.querySelector('#selected-1-wait circle');
    const edge = new DOMPoint(0, -ring.r.baseVal.value).matrixTransform(ring.getScreenCTM());
    const target = document.elementFromPoint(edge.x, edge.y);
    const caught = target && target.closest('#selected-1-wait');
    results.push([theme, x-left, y-top, r, pixels, hidden, hit === dot, !!caught, png, numbers]);
    svg.remove();
  }
  const pre = document.createElement('pre');
  pre.textContent = JSON.stringify(results);
  document.body.replaceChildren(pre);
}
inspect().catch(error => { document.body.innerText = String(error); });
"""


def check(program, shell, work, before):
    path = EXAMPLES / "lock.glide"
    source = path.read_bytes()
    each = b"  each row in lock {"
    assert source.count(each) == 1
    bed = source.replace(each, b"  bed = rect (260,20) (305,75) fill ink\n" + each)
    cases = []
    for theme in ("light", "dark"):
        call = [program, "render", "-", "--pick", "now", "wait", "--theme", theme, "--width", "960"]
        p = subprocess.run(call, input=bed, cwd=work, capture_output=True, timeout=30)
        assert p.returncode == 0 and not p.stderr, p.stderr[:300]
        cases.append([theme, base64.b64encode(p.stdout).decode("ascii")])
    images = {}
    for theme, x, y, radius, pixels, muted, hit, caught, png, numbers in run_probe(shell, work, cases, PROBE):
        assert theme not in images and hit and 4 < radius < 16
        paper, ink = [bytes.fromhex(c[1:]) for c in ROLES[theme][:2]]

        def measure(values):
            assert len(values) == 48 * 48 * 4 and set(values[3::4]) == {255}

            def pixel(col, row):
                i = 4 * (48 * row + col)
                return values[i:i + 3]

            for col in (int(x), int(x + radius + 3)):
                assert pixel(col, int(y)) == list(ink)
            return paper_bands(pixel, x, y, radius, paper, ink)

        bands = measure(pixels)
        print(theme, "inner edge, ink and outer edge", [round(n, 3) for n in bands])
        if before:
            assert muted is None and max(map(abs, bands)) < .01
        else:
            assert not caught and visible_rim(bands)
            # The page gives each number a line of 16 and an estimated width. The real font must stay inside.
            # Chrome's box also holds the empty ascent and descent of the font, so it may be one higher.
            assert [n[0] for n in numbers] == ["0 min", "5 min", "0 m", "5 m"]
            for text, wide, high in numbers:
                assert 0 < wide <= NUMBER_WIDTHS[text] and 0 < high <= 17, (text, wide, high)
            print(theme, "number widths", [round(n[1], 1) for n in numbers])
            assert max(map(abs, measure(muted))) < .01
        images[theme] = base64.b64decode(png, validate=True)
    assert list(images) == ["light", "dark"] and path.read_bytes() == source
    return images


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for the observation browser check.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path)
    parser.add_argument("shell", type=Path)
    parser.add_argument("--before", action="store_true", help="require the original invisible point")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="glide-points-") as tmp:
        check(args.program.resolve(), args.shell.resolve(), Path(tmp), args.before)
    result = "original hidden point" if args.before else "visible point and invisible control"
    print(f"PASS  Both appearances, {result}.")
