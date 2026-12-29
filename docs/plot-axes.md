# Numbers at the ends of a plot

The plot of an [observation](observations.md) writes the low and high value of both scales next to the drawing, with their unit. [Issue #110](https://github.com/hmdfrds/glideboard/issues/110) asked for this because an exported plot had only lines for its axes. A reader had to combine two sentences below it to find out what the top of the plot means.

![The canal lock. Its plot has 0 min and 5 min below it and 0 m and 5 m at its left side.](design/pictures/lock-wait.svg)

```sh
glide render examples/observations/lock.glide --pick now wait --theme light --width 960
```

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

A selection ring reaches 7.5 past a point that touches the edge of the frame. So a gap of 12 keeps every number clear of points and rings. The font size is 12 at every size of the plot. The words below the plot stay, such as `time  0 to 5 min  ·  left to right`. They name the column and the direction, and they are what a screen reader gets. The table and the description stay as they were.

The plot gets the numbers of all four ends or none of them. It keeps only the words when

- an end lies outside of the frame, such as `0..30 min to 20..270` in a frame 240 wide, where a number at the edge would name the wrong position,
- two numbers of the same scale would come closer than 4 side by side or 16 from line to line or
- nothing is left between the bands.

In the native viewer the numbers are also left out when the font of the computer is wider than the estimate, or when the smaller plot can no longer show one of its marks.

## Why bands beside the plot

| Option | What happens to the lock | Decision |
|---|---|---|
| Write over the plot | A point at an end can cover its number, and an author can draw anything in that place. | No |
| Bands that make the plot smaller | At 960 the plot is 339 wide in place of 365, and the lock beside it 486 in place of 523. Nothing overlaps. | Chosen |
| Only the words, as before | Both drawings stay larger. A plot [exported alone](single-frame.md) can only be read by way of its two lines. | Stays as the fallback |

Chart tools do the same. [Vega](https://vega.github.io/vega/docs/specification/) describes its `fit` setting as making the plotting region smaller to accommodate axes, legends and titles. Its [axes](https://vega.github.io/vega/docs/axes/) can hide labels that overlap or leave the range with `labelOverlap` and `labelBound`. A scale here has two declared ends and no steps, so its two numbers go together. Both scales share one fallback. Then the layout has one set of bands and each painter one case without numbers. The price is that a collision on one scale also removes the numbers of the other.

`plot_axes` in [the shared layout](../pkg/glide/plot_axes.blood) decides the texts, the bands and the scale once for the SVG and the viewer. It estimates the width of a text without a font, as [labels](label-edges.md) do. [`row_split`](../pkg/glide/rows_display.blood) divides a row between two drawings. It takes the bands off first, so both stay equally tall, and each drawing needs 240 of its own. If the four numbers do not fit into the column and would fit the whole width, the drawings stand below each other. A plot that cannot show them even with the whole width and height of its host keeps its place beside the drawing. A caller of `row_split` has to place the plot with `plot_axes`.

## Limits

- The numbers are not part of a mark. `glide inspect` gives the same facts as `axes.x` and `axes.y`, with `low`, `high`, `unit`, `first` and `last`.
- There are no numbers between the ends. Read the value of a point from the table or from the description.
- At 320 the plot of the basil is 204 wide. A dot covers more than 1 cm there, so read exact heights from the table.
- A page that shows a picture smaller also shrinks its numbers. The 960 export has numbers below 11 pixels when it is shown less than 880 wide. Export at the final width or [fit one drawing](single-frame.md).
- The numbers add up to 28 to the height of a page while its drawings keep their places. A pair that has to stand below each other for its numbers adds far more. The lock with its time scale at `100..140` grows by about 785 at 960. A page that was close enough to the limit of 16384 before is then refused with `render_limit`.
- With a font wider than the estimate, the plot in the viewer fills its bands and stands a little taller than its neighbour.
- In the viewer the numbers add up to 28 to the height of the plot. In a window lower than about 400 they can start below the edge until you scroll.

The [layout tests](../pkg/glide/plot_axes_tests.blood) cover the wider range, the reversed scale, the omitted row, the missing room, the fallback and both orders of a pair. The [SVG check](../tools/check_rows_svg.py) computes each position again from `glide inspect` and must reject two swapped numbers. The [native check](../tools/check_rows_view.py) finds the ink of all four numbers in the picture and accepts neither an empty place nor half of a number. The [browser check](../tools/check_rows_browser.py) measures the real width of the letters.
