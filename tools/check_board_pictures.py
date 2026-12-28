"""Compare the two fixture boards with a separate window host, including actual pixels.

Use the same local Chromium shell as the other print checks. The scene painter
runs once for each scale and theme. Only the window host produces the native PNG.
"""
import base64
import copy
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from board_fixture import build, prepare
from check_board_svg import BOARDS, MONO, SVG, audit, export, layer
from check_print_browser import run_probe


def require(value, message):
    if not value:
        raise ValueError(message)


def compare(page, record):
    """Align the first outline. There is no fitting, rescaling or per-card offset."""
    boxes = list(page.iter(SVG + "rect"))[1:]
    originals = record["rectangles"]
    require(len(boxes) == len(originals) > 0, "rectangle count")

    def extent(box):
        b = float(box.get("stroke-width", 0))
        return (float(box.get("x")) - b / 2, float(box.get("y")) - b / 2,
                float(box.get("width")) + b, float(box.get("height")) + b, b)

    x0, y0, *_ = extent(boxes[0])
    dx, dy = originals[0]["x"] - x0, originals[0]["y"] - y0
    # Hundredth-point SVG numbers, aligned at one rounded origin. Native scene
    # coordinates are single precision. Compare the complete ordered layout.
    def close(a, b):
        return len(a) == len(b) and all(abs(u - v) <= 0.02 for u, v in zip(a, b))

    for r, orig in zip(boxes, originals):
        x, y, w, h, b = extent(r)
        require(close((x + dx, y + dy, w, h, b), [orig[k] for k in ("x", "y", "w", "h", "border")]),
                f"box location {r.attrib} {orig}")
    texts = list(page.iter(SVG + "text"))
    require(len(texts) == len(record["runs"]) > 0, "text count")
    for text, run in zip(texts, record["runs"]):
        advance = float(text.get("textLength"))
        x = float(text.get("x")) - {"start": 0, "middle": 0.5, "end": 1}[text.get("text-anchor")] * advance
        require(run["text"] == text.text, "wrong visible word")
        face = run["face"]
        require(run["scale"] == 1 and face in range(5), "unsupported native font")
        require(text.get("font-family") == (MONO if face == 4 else None), "font family")
        require(text.get("font-weight") == ("400", "500", "600", "700", "400")[face], "font weight")
        require(close((float(text.get("font-size")),), (run["size"],)), "font size")
        require(close((x + dx, float(text.get("y")) + dy, advance),
                      (run["x"], run["baseline"], run["w"])), f"word placement {text.text} {run} {text.attrib}")
    tips = [part for part in layer(page, "arrows").iter(SVG + "path") if part.get("fill") != "none"]
    require(len(tips) == len(record["heads"]) > 0, "head count")
    for tip, orig in zip(tips, record["heads"]):
        x, y = map(float, re.match(r"M(\S+) ([^L]+)L", tip.get("d")).groups())
        require(close((x + dx, y + dy), (orig["x"], orig["y"])), "tip location")
    return dx, dy


def controls(page, record):
    def catches(bad, reason):
        try:
            compare(bad, record)
        except ValueError as e:
            require(str(e).startswith(reason), str(e))
        else:
            raise ValueError("the wrong picture still agreed with the host")

    bad = copy.deepcopy(page)
    box = list(bad.iter(SVG + "rect"))[2]
    box.set("x", str(float(box.get("x")) + 1))
    catches(bad, "box location")
    bad = copy.deepcopy(page)
    labels = layer(bad, "labels")
    labels[-1].remove(labels[-1].find(SVG + "text"))
    require(bad[1].text == page[1].text, "changed reading")
    catches(bad, "text count")
    bad = copy.deepcopy(page)
    word = next(bad.iter(SVG + "text"))
    word.set("font-size", str(float(word.get("font-size")) + 1))
    catches(bad, "font size")
    bad = copy.deepcopy(page)
    word = next(bad.iter(SVG + "text"))
    if "font-family" in word.attrib:
        del word.attrib["font-family"]
    else:
        word.set("font-family", MONO)
    catches(bad, "font family")
    bad = copy.deepcopy(page)
    arrow = layer(bad, "arrows")[0]
    arrow.remove(arrow[-1])
    catches(bad, "head count")


# Capture visible ink using the same device scale on each side. The two
# renderers rasterize glyphs differently. A solid fill must fail the probe.
PROBE = r"""
const statusLine = document.createElement("pre");
document.body.appendChild(statusLine);
let current = {};
function stage(name, step) {
  current = {name, step};
  statusLine.textContent = JSON.stringify(current);
}
function loadImage(name, kind, data) {
  stage(name, kind);
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(Error("image load failed"));
    image.src = "data:image/" + kind + ";base64," + data;
  });
}
async function measure() {
  const rows = [];
  for (const [name, png, data, encodedScene, dx, dy] of cases) {
    stage(name, "geometry");
    const scene = JSON.parse(atob(encodedScene));
    const native = await loadImage(name, "png", png);
    const picture = await loadImage(name, "svg+xml", data);
    stage(name, "inline SVG");
    const xml = new TextDecoder().decode(Uint8Array.from(atob(data), c => c.charCodeAt(0)));
    const svg = document.importNode(new DOMParser().parseFromString(xml, 'image/svg+xml').documentElement, true);
    document.body.appendChild(svg);
    stage(name, "fonts");
    await document.fonts.ready;
    stage(name, "selection");
    const labels = [...svg.querySelectorAll("text")];
    const selected = labels.filter(t => {
      const r = document.createRange();
      r.selectNodeContents(t);
      const selection = document.getSelection();
      selection.removeAllRanges();
      selection.addRange(r);
      return selection.toString() === t.textContent && getComputedStyle(t).userSelect !== "none";
    }).length;
    const s = scene.scale;
    const paint = (image, scale) => {
      const c = document.createElement('canvas');
      c.width = image.naturalWidth * scale;
      c.height = image.naturalHeight * scale;
      const ctx = c.getContext("2d", {willReadFrequently: true});
      ctx.drawImage(image, 0, 0, c.width, c.height);
      return ctx;
    };
    stage(name, "ink");
    const a = paint(native, 1), b = paint(picture, s);
    const ink = (ctx, x, y, w, h) => {
      const r = ctx.getImageData(Math.ceil(x * s), Math.ceil(y * s),
                                 Math.max(1, Math.floor(w * s)), Math.max(1, Math.floor(h * s))).data;
      let high = 0, low = 255;
      for (let i=0; i<r.length; i+=4) {
        const l = (2*r[i] + 7*r[i+1] + r[i+2])/10;
        high = Math.max(high,l); low = Math.min(low,l);
      }
      return Math.round(high-low);
    };
    let visible = 0, failures = [];
    for (const [k,r] of scene.runs.entries()) {
      const box = labels[k].getBBox();
      if (!(box.width > 0 && box.height > 0 && box.x >= 0 && box.y >= 0 &&
            box.x + box.width <= picture.naturalWidth && box.y + box.height <= picture.naturalHeight)) {
        failures.push([r.text, "outside SVG"]);
      }
      if (!/[A-Za-z]{2}/.test(r.text)) continue;
      const y = r.baseline - Math.min(10,r.h/2);
      const nativeInk = ink(a,r.x,y,r.w,11);
      const svgInk = ink(b,r.x-dx,y-dy,r.w,11);
      if (nativeInk < 32 || svgInk < 32) failures.push([r.text,nativeInk,svgInk]);
      ++visible;
    }
    const empty = document.createElement('canvas').getContext('2d');
    rows.push([name, native.naturalWidth, native.naturalHeight, selected, visible, failures, ink(empty,0,0,40,16)]);
    svg.remove();
    a.canvas.width = b.canvas.width = 1;
  }
  statusLine.textContent = JSON.stringify(rows);
}
measure().catch(error => {
  statusLine.textContent = JSON.stringify({...current, error: error.message});
});
"""


def b64(data):
    return base64.b64encode(data).decode("ascii")


def probe(program, shell, tmp):
    lock = prepare(tmp, "board_svg", "svgproof")
    host = build(tmp, lock, "svgproof.main")
    totals = [0] * 4
    for name in ("nursery", "market"):
        work = tmp / name
        work.mkdir()
        source = (BOARDS / (name + ".board")).read_bytes()
        native = subprocess.run([host], cwd=work, input=source, capture_output=True, timeout=120, check=True)
        reports = [json.loads(line) for line in native.stdout.splitlines()]
        require([rec["png"] for rec in reports] == ["light-1.png", "dark-1.png", "light-2.png", "dark-2.png"], "captures")
        shots = []
        for rec in reports:
            theme, suffix = rec["png"].split("-")
            require(suffix == str(rec["scale"]) + ".png", "scale")
            raw, notes = export(program, "-", "--theme", theme, data=source)
            require(not notes, notes)
            page = audit(raw)
            dx, dy = compare(page, rec)
            controls(page, rec)
            shots.append([rec["png"], b64((work / rec["png"]).read_bytes()), b64(raw.encode()),
                          b64(json.dumps(rec, ensure_ascii=True).encode("ascii")), dx, dy])
        if name == "nursery":
            broken = work / "bad-png"
            broken.mkdir()
            result = run_probe(shell, broken, [["bad.png", b64(b"broken"), *shots[0][2:]]], PROBE)
            require(result == {"name": "bad.png", "step": "png", "error": "image load failed"},
                    f"wrong bad PNG diagnostic {result}")
        results = run_probe(shell, work, shots, PROBE)
        require(isinstance(results, list) and len(results) == 4, f"{name} browser check stopped at {results}")
        for result, rec in zip(results, reports):
            png, w, h, selected, visible, failures, blank = result
            require((png, w, h) == (rec["png"], rec["width"], rec["height"]), str(result))
            require(selected == len(rec["runs"]) and visible >= 5 and not failures and blank == 0, str(result))
            for i, count in enumerate((len(rec["rectangles"]), selected, len(rec["heads"]), visible)):
                totals[i] += count
    print("PASS  Eight native and SVG pairs, %d boxes, %d selected runs, %d tips and %d ink checks" % tuple(totals))


if __name__ == "__main__":
    if len(sys.argv) != 3 or not __debug__:
        raise SystemExit("Use python tools/check_board_pictures.py BOARDSVG BROWSER_SHELL with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="board-pictures-") as folder:
        probe(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(folder))
