# Inspect and print a reading

The [canal lock](../examples/observations/lock.glide) records two visits at 4 m. At `wait` both gates are shut. At `go` the upper gate is open. Choosing a name changes the point and the words, even though the water stays at the same height.

![The selected observation at four minutes, with the water and boat at four metres, both gates shut and four recorded readings.](design/pictures/lock-wait.svg)

[Enter at 1 m, Dark](design/pictures/lock-enter.svg) · [A young basil plant, Dark](design/pictures/basil-week.svg) · [Day 14 at 320 pixels](design/pictures/basil-last.svg)

For keyboard navigation and a labelled list, [open the native viewer](viewer.md#choose-a-reading) with the same `--pick PICK KEY`.

These are SVG exports of [named observations](observations.md). A selected point has an extra ring drawn behind the dots. The reading names the selected row. Each row stays in the table even if its dot is omitted from the plot.

A point keeps its measured centre, radius and fill on one `mark-` circle, such as `mark-1-dot-go`. Count measurements by row key and mark ID. A paper edge behind an ink edge keeps the point visible over artwork of either colour. The two strokes are decorative. Both scale with the page. The native viewer uses the same pen widths in its own display units.

Use the row key and the table to identify a sample. The selection ring stays behind every point. The ring and the outlines carry [`aria-hidden`](https://www.w3.org/TR/svg-aam-1.0/) and [`pointer-events="none"`](https://www.w3.org/TR/SVG2/interact.html). The SVG exposes one image with a title and description. A browser or screen reader can present that image in its own way.

### Check the edge over ink

In a copy of the lock, add `bed = rect (260,20) (305,75) fill ink` on its own line immediately before `each`. Select `wait`. At `go`, the unselected point has the same fill as its surroundings.

| 960-pixel export | Without the paper edge | With the paper edge |
|---|---|---|
| Light | ![Ink over ink in Light](design/pictures/sample-before-light.png) | ![The unselected point stands out in Light](design/pictures/sample-after-light.png) |
| Dark | ![Ink over ink in Dark](design/pictures/sample-before-dark.png) | ![The unselected point stands out in Dark](design/pictures/sample-after-dark.png) |

Each 48 × 48 detail comes from the browser at the requested page size. A backing disc loses the inner edge where the point meets the clip. A [non-scaling stroke](https://www.w3.org/TR/SVG2/painting.html) can cover the selection when a host shrinks the page. Instead, divide 3 and 1.5 by the frame scale. The page transform then scales each stroke along with the selection. The outline has a minimum radius of 1.25 page units. A small fill can disappear under the edge. Use the row key, the mark ID and the table to distinguish a tiny point from an omitted one. Only the omitted one lacks a mark. SVG clips the point and its outline to the frame. The native viewer can draw the outline into the frame inset. The selection ring can extend into that inset in both views. For a smaller view, request a new export at the intended width.

Use `python tools/check_rows_browser.py PATH_TO_GLIDE PATH_TO_HEADLESS_SHELL` through the queue to measure both colours. Repeat with the earlier CLI and `--before` for the original failure. The [browser check](../tools/check_rows_browser.py) measures both sides of the thin ink line. Hiding only the paper stroke should remove the contrast. The [native check](../tools/check_rows_view.py) uses the viewer's own projection. Antialiasing and the native frame inset can differ.

## Choose by name

Use the [CLI build](cli.md) and a new output destination for each export. On the shared machine follow the [one-core queue](../HANDOFF.md#working-on-this-pc). The following commands use `glide` on the path.

```sh
glide schema
glide check examples/observations/lock.glide
glide inspect examples/observations/lock.glide --pick now go --text
glide inspect examples/observations/lock.glide --pick now go
glide render examples/observations/lock.glide --pick now wait --theme light --width 960
glide render examples/observations/lock.glide --pick now enter --theme dark --width 960
glide render examples/observations/basil.glide --pick visit week --theme dark --width 960
glide render examples/observations/basil.glide --pick visit last --theme light --width 320
```

The second argument of `--pick` is the row key. To use the original selection, omit the entire option. The two subjects use different pick names, `now` and `visit`. Replace a file argument with `-` for standard input. Use binary streams for the UTF-8 source and SVG result.

## Read the machine result

1. Run `glide schema` and verify the normal `glide/1` result. Use its `rows` member for this experiment. Check `format`, `schema`, `read_only` and `commands`. Never use `set`, `--scene`, `--preview`, the session store or the ordinary edit protocol with these documents.
2. For a successful JSON command on `glide rows 1`, require exit 0, `ok` true and `schema` equal to `glide-rows/1`. Before dispatch, invalid arguments and input errors use `glide/1`. The [exit codes](cli.md) are shared. Discard stdout on failure. `--text` requests a human reading, including quoted text cells and notices. `render` returns SVG bytes only on success.
3. `check` gives the byte count, original and current selection, table name, number of rows and notices. `inspect` adds ordered columns, rows and their typed cells, frames and ordered marks, caption and its constituent words. Numeric values are decimal strings. Drawing coordinates are numbers. Every cell also has its original `spelling`.
4. Resolve a mark's `uses` or a word's `cell` by row key and column name. Match the byte interval `[start,end)` against the same source. Its UTF-8 spelling must match exactly, including signs, decimal places and quotes. Line and byte column start at one. Do not transfer an offset to another revision.
5. A repeated mark is identified by its frame, name and row key. A fixed mark has an empty `row`. `coincident` means that both measured coordinates agree. `rounded_overlap` warns that different measurements project to a single double-precision position. A pixel can cover several positions. Each key retains its own reading. Check the notice keys and their source cells. An omitted point has no mark or invisible input target. A deleted key is an error. Never choose a substitute by index.

The plot has the low and high value of both scales [at its ends](plot-axes.md) where they fit. The plot frame's `axes.x` and `axes.y` describe the horizontal and vertical scales. `low` and `high` are decimal strings in the source unit. `first` and `last` give their coordinates in the frame. `span` locates the scale name at its definition and `expression.span` locates the corresponding application. `direction` and `label` describe the same mapping in words. Both axes remain when no point fits.

## Verify one change

This example reads a fictional fixture twice in memory. The named sample drops by half a metre. The boat moves by 17 drawing units and its point moves by 18 because the frames have different scales.

```python
import json
import subprocess
from pathlib import Path

exe = Path("glide.exe").resolve()
source = Path("examples/observations/lock.glide").read_bytes()


def inspect(data):
    args = [exe, "inspect", "-", "--pick", "now", "wait"]
    p = subprocess.run(args, input=data, capture_output=True, check=True, timeout=15)
    result = json.loads(p.stdout)
    assert result["ok"] and result["schema"] == "glide-rows/1"
    assert result["pick"]["key"] == "wait"
    return result


def positions(report):
    art, plot = report["frames"]
    boat, = [m for m in art["marks"] if m["name"] == "boat"]
    dot, = [m for m in plot["marks"] if m["row"] == "wait"]
    return boat["a"]["y"], dot["centre"]["y"]


before = inspect(source)
row, = [r for r in before["table"]["rows"] if r["key"] == "wait"]
cell, = [c for c in row["cells"] if c["column"] == "level"]
assert cell["kind"] == "number" and cell["unit"] == "m"
a, b = cell["span"]["start"], cell["span"]["end"]
assert source[a:b] == cell["spelling"].encode() == b"4"
after = inspect(source[:a] + b"3.5" + source[b:])
assert positions(before) == (180, 46) and positions(after) == (197, 64)
```

See the [full CLI checks](../tools/check_rows.py) and [print checks](../tools/check_rows_svg.py). A full page is limited to 320–1600 pixels wide, 16384 pixels tall and 4 MiB. To put one plot into a smaller space, [export a single drawing](single-frame.md). A complete table that cannot fit produces a rendering diagnostic. The text reading remains available. Font coverage and physical printing depend on the host. Neither the table nor the plot infers an intermediate observation.
