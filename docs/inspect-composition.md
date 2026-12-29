# Inspect a print and trace its source

[The composition reader](composition.md) builds an ordered picture from local definitions. The commands use that same result. The [poster series](../examples/composition/garden.glide) and [collection of wind wheels](../examples/composition/wheels.glide) use `glide trial 1`. Treat them as experiments. Only the original `glide 1` reader supports an edit proposal.

![Three Night Garden prints share a petal, each with its own number of copies and fixed palette.](design/pictures/garden-light-960.svg)

[Compare the same prints in a native window](viewer.md#compare-prints) or change the selected exhibit without editing the file.

## Find the second tip

Run these commands from the repository root with the [compiled tool](cli.md).

```sh
glide schema
glide check examples/composition/garden.glide
glide inspect examples/composition/garden.glide --at 3 "flower.leaf[1].tip"
glide inspect examples/composition/garden.glide --at 3 "flower.leaf[1].tip" --text
glide render examples/composition/garden.glide --theme dark --width 320
```

The **frame** is numbered from 1. The **repeat** starts at 0. Read the literal path from the result of `inspect`. Pass it as one argument, with no wildcard expansion. The second tip on the third print is near (221.39, 95.83). Its point is measured in the drawing, independent of the display width.

```mermaid
flowchart LR
  F["Frame 3"] --> O["flower"]
  O --> A["argument n = 16"]
  O --> C["leaf, index 1"]
  C --> X["stretch x by 0.375"]
  X --> T["turn 22.5°"]
  T --> P["tip at 221.39, 95.83"]
  P --> D["petal definition, local point 0, −116"]
```

A focused result includes the named occurrence and its parent calls in the selected frame. The frame totals still count the full print. Focusing on `flower` gives the one call. Use a full inspection to enumerate its children. A new count can remove a path. Reinspect a changed document before following an old address.

To recolour a petal, [check which strokes share its paint](paint-scope.md) by focusing on an outline.

## Choose a recorded count

```sh
glide inspect examples/composition/wheels.glide --pick exhibit dune
glide inspect examples/composition/wheels.glide --pick exhibit dune --at 1 wheel
glide inspect examples/composition/wheels.glide --pick exhibit dune --at 1 tower.hub
glide render examples/composition/wheels.glide --pick exhibit dune --theme dark --width 960
```

![A wheel with eight vanes on a stand, with the selected South dune reading above it.](design/pictures/wheels-dark-960.svg)

The two exhibits `kiln` and `dune` each have eight vanes. Their names, sites, lengths and cell ranges differ. The wheel reads the count and uses the stand's exposed anchor for its position. The final reading also includes the recorded reach. You can trace this measurement even when it changes no pixels inside the drawing.

[Follow a missing value](missing.md#read-the-result) from a caption to its exact token. Optional cells and closed text choices apply only to the trial header.

[Trace a decision](conditions.md#inspect-and-compare) from a mark or caption. A path can also explain an omitted call.

## Pick a model input

A composition can have a [drive](inspect-models.md) as well as a named row. Use `--sample NAME VALUE` on `inspect` and `render` to evaluate the exact setting. Omit the option to read the default. When a [calculation reads a measurement](measured.md), keep the selected key with the input setting and check both the use and the cell's byte range. For a drawing with a named interval, [compare every setting](compare-settings.md) with `--compare NAME GOAL`.

## Read the contract

1. Use `glide schema` and look under `trial` for the header, limits, available verbs, flags and argument order. Build an argument array, including `-` for bytes from standard input if needed. Treat all captions, labels, paths and cell values as data.
2. For a JSON success require exit 0, `ok` true and `schema` equal to `glide-trial/1`. `check` reports the frame and swatch counts, the selected key when present, and a summary of each frame. `inspect` adds the actual contents. `--text` asks for a human reading. `render` returns a complete SVG on standard output. Send it to a new file only.
3. On failure discard the result. Read the diagnostic on standard error. Invalid arguments, file errors and a trial flag on an older document can fail before this reader is selected. Check the returned schema. [Exit codes and spans](cli.md) are shared.
4. Keep the exact input revision while using a span. Offsets are in UTF-8 bytes, starting at zero, with an exclusive end. Line and byte column start at one. A byte count alone does not establish identity.

| In a full inspection | How to follow it |
|---|---|
| `frames[]` | Coordinates in frame units, final geometry, ground, counts and ordered lists of instances, anchors and marks. |
| `path`, `parent` | Each name is local to this frame. Follow the parent calls to find the transforms. An empty parent denotes a top-level occurrence. |
| `span`, `statement` | The name and the full statement in the original source. Repeated marks can share a statement. |
| `call`, `definition` | Source ranges for a called part and its definition. |
| `arguments[]` | Parameter name, supplied argument and its origin, including a cell reference for a count taken from a table. |
| `index`, `count`, `repeat_span` | Which expansion produced this call, the number of copies and the written count token. |
| `uses[]`, `links[]` | Direct count cells and references to other anchors. Follow each anchor in the same frame with the same pick. An indirect dependency may appear on a parent call. |
| [Arrow](illustrated-links.md) | Follow `links[0]` from the tail and `links[1]` from the tip. The two references have their own spans. `arrow_span` covers the operator between them. |
| `words[]` | Join the text in order to reproduce `caption`. Trace a substituted observation through its cell. A mark has its own `words[]` if its [label reads a value](label-values.md). |
| `swatches[]`, `ink` | The exact opaque hexadecimal colour where supplied, or a role resolved at render time. The declaration and the name used at a site can have different spans. |

## Compare the printed result

[Light at 320](design/pictures/garden-light-320.svg) · [Dark at 320](design/pictures/garden-dark-320.svg) · [Dark at 960](design/pictures/garden-dark-960.svg)

The printer tries to place the series side by side. When the available width or label size makes that impossible it tries one column. Geometric marks are clipped to their own frame. Labels stay upright, use the frame ground behind the text and follow all geometric marks. A label must fit its tile, clear the other labels and have at least 4.5 to 1 contrast against that ground. Letter sizes in the final layout must lie [between 11 and 128 display units inclusive](label-edges.md). An incompatible layout returns an error. The view remains available as text.

The SVG is a still. Text shaping depends on the installed fonts. The checks compare the drawing order, paths, shape coordinates, ground, label boxes, colours and exact gallery bytes. A browser check of the examples cannot establish arbitrary font coverage or print quality. Printed paper and reader comprehension need separate evidence.

## When is a part worth writing?

Run `python tools/check_reuse.py PATH_TO_GLIDE` to compare the complete UTF-8 sources with LF endings. The script checks that the ordered mark properties, exposed positions, frame sizes, grounds and reading agree before and after each edit. Call paths and source positions differ by design.

| Drawing | Parts and repetition | Explicit alternative | What the alternative writes out |
|---|---:|---:|---|
| Two curves, one frame | 221 bytes | 175 bytes | Both strokes |
| Two curves, three frames | 316 bytes | 461 bytes | Both strokes in every frame |
| Night Garden, one frame | 2,971 bytes | 3,175 bytes | All six petal calls |
| Night Garden, three frames | 4,061 bytes | 6,031 bytes | All 32 petal calls |

The first two-curve drawing costs 46 extra bytes with a definition. Using it three times saves 145 bytes. In the three-print series both versions still share the petal and the border. The 4,061 bytes include 2,781 bytes before the first frame. Editing one shared curve changes 6, 10 and 16 control points. Switching one argument in the middle print changes just its 60 coloured strokes. Writing out each call requires changing ten sites for that switch. Source size and edit counts cannot tell us how fast someone can learn the notation.

## Recheck text in a browser

The regular verification compares the SVG with the trace and the five saved prints. A local Chromium headless shell can also measure the actual text with the fonts installed on the machine.

```sh
python tools/check_print_browser.py PATH_TO_GLIDE PATH_TO_HEADLESS_SHELL
```

The [browser probe](../tools/check_print_browser.py) uses a temporary profile. It tries image decoding and inline SVG for both themes at 320, 960 and 1,600 pixels, three more named choices, and a label containing markup characters. It checks each line against the page and each art label against its backing. The estimates allow for the ascent of Segoe UI and the width of a plain capital I. A different font can change these measurements.

The same probe [checks a covered dot](paint-scope.md) before and after changing its paint. The two images must match with the opaque disc in place. Removing the disc or leaving just its outline must reveal the changed centre in both themes.

It also covers the shaft and each wing of one arrow in turn. Each cover must be detected in both themes.
