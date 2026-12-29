# Numbers at the ends of a plot

The plot of an [observation](observations.md) writes the low and high value of both scales next to the drawing, with their unit. [Issue #110](https://github.com/hmdfrds/glideboard/issues/110) asked for this because an exported plot had only lines for its axes. A reader had to combine two sentences below it to find out what the top of the plot means.

![The canal lock. Its plot has 0 min and 5 min below it and 0 m and 5 m at its left side.](design/pictures/lock-wait.svg)

The numbers come from the scale declarations. Change `scale 0..5 min to 20..290` to `scale 0..6 min to 20..290` and the right end says 6 min, with no other edit. Reverse the coordinates to `290..20` and the two numbers change places. An end stays where it is when a row is omitted or when no point fits.

## Where they stand

```mermaid
flowchart LR
  S["scale 0..5 min to 20..290"] --> E["Two ends, each with a text and a position"]
  E --> B["Bands beside and below the plot"]
  B --> F["Fit the plot between the bands"]
  F --> P["SVG page and single drawing"]
  F --> V["Native viewer"]
  S --> W["Words below the plot"]
```

| Side | Room in display units |
|---|---|
| Below | 28. That is a gap of 12 and a line of 16. |
| Left | The wider vertical number and a gap of 12, or half of the wider horizontal number if that is more. |
| Right | Half of the wider horizontal number, because it is centred on an end that can lie on the very edge. |

A selection ring reaches 7.5 past a point that touches the edge of the frame. So a gap of 12 keeps every number clear of points and rings. The numbers are 12 high at every size of the plot. The words below keep their name, range and direction. The table and the description stay as they were.

The plot gets the numbers of all four ends or none of them. It keeps only the words when

- an end lies outside of the frame, such as `0..30 min to 20..270` in a frame 240 wide, where a number at the edge would name the wrong position,
- two numbers of the same scale would touch or
- nothing is left between the bands.

In the native viewer the numbers are also left out when the font of the computer is wider than the estimate.

## Why bands beside the plot

| Option | What happens to the lock | Decision |
|---|---|---|
| Write over the plot | `go` is at the high end of time. Its ring and the number would share one place. | No |
| Bands that make the plot smaller | At 960 the plot is 339 wide in place of 365. Nothing overlaps. | Chosen |
| Only the words, as before | The picture stays larger. A single drawing needs its sentence to be read at all. | Stays as the fallback |

Chart tools do the same. [Vega](https://vega.github.io/vega/docs/specification/) describes its `fit` setting as making the plotting region smaller to accommodate axes, legends and titles. Its [axes](https://vega.github.io/vega/docs/axes/) can hide labels that overlap or leave the range with `labelOverlap` and `labelBound`. A scale here has two declared ends and no steps, so both numbers go together.

`plot_axes` in [the shared layout](../pkg/glide/plot_axes.blood) decides the texts, the bands and the scale once for the SVG and the viewer. It takes the width of a text from the estimate that also places [labels](label-edges.md). [`row_split`](../pkg/glide/rows_display.blood) takes the bands off before it divides a row between two drawings, so both stay equally tall.

## Limits

- The numbers are not part of a mark. `glide inspect` gives the same facts as `axes.x` and `axes.y`, with `low`, `high`, `unit`, `first` and `last`.
- There are no numbers between the ends. Read the value of a point from the table or from the description.
- `row_split` reserves the bands before it knows whether the numbers fit. If two numbers then touch, or the font is wider than the estimate, the plot fills its bands and stands a little taller than its neighbour.

The [layout tests](../pkg/glide/plot_axes_tests.blood) cover the wider range, the reversed scale, the omitted row, the missing room and the fallback. The [SVG check](../tools/check_rows_svg.py) computes each position again from `glide inspect` and must reject two swapped numbers. The [native check](../tools/check_rows_view.py) finds the ink of all four numbers in the picture and accepts neither an empty place nor half of a number. The [browser check](../tools/check_rows_browser.py) measures the real width of the letters.
