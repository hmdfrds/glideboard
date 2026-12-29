# Which way to Market is quicker?

At dusk, **Park takes 12 minutes and River takes 18**. A pair of bars drawn on different scales can make the two trips look equal. At noon the same drawing can even make the longer trip look shorter.

Start with [the four journeys](../tools/rulers/journeys.glide). Both bars use one scale in the first frame. The second frame plots the pairs of times. Choose by key because two rows have the same title.

```sh
glide inspect tools/rulers/journeys.glide --pick pair dusk --text
glide render tools/rulers/journeys.glide --pick pair dusk --width 408 --theme light > market.svg
glide inspect tools/rulers/journeys.glide --pick pair noon
```

The top bar is River. At noon it should shorten from 90 to 85 page units. Park stays at 60. Inspect each bar’s `uses` and the caption’s `words` to find the cell, then check its byte range against the [source row](observations.md). Passing `--pick pair Market` should give `unknown_row` with no substitute drawing.

## One ruler for one question

For direct length comparisons, use one frame with a common zero, direction, unit and distance per unit. Give the exact values as text. A second view can use its own scale when it answers a different question. If two panels must be compared, check the final lengths **after** placement. Subtract the projected origin of each bar from its endpoint.

| Test at width 408 | River | Park | What the lengths mean |
| --- | ---: | ---: | --- |
| Same frame, 0–24 min, 120 units each | 90 | 60 | The ratio is 3 to 2. |
| Both start at 10 min, five units per minute | 40 | 10 | The rank survives. The apparent ratio is 4 to 1. |
| Separate frames, 120 and 180 units over 0–24 min | 90 | 90 | The shorter trip looks as long as the other. |
| Same spans, Park now covers 0–36 min | 90 | 60 | Five units per minute again, with different maxima. |
| Two stacked frames, second height changed from 120 to 600 | 90 | 36 | The height limit reduces the second frame’s width to 216. |

The second frame also carries the plot. In the split comparison its horizontal scale extends to 30 minutes at coordinate 270, outside the 240-unit frame. This keeps the same point positions as 24 minutes at 220. Use the written axis range for that view. The bars use their own scales. The original common-frame example keeps both plot endpoints inside, so its plot has [numbers at the ends](plot-axes.md) and is narrower.

The [geometry checks](../tools/rulers/bars.py) also compare 50 and 100 with two different maxima. Both can yield 60. Changing the second span or domain restores 60 and 120. Changing Park’s column **and** its scales to centimetres gives a valid drawing but the two lengths no longer compare travel times. Changing only the bar scale gives a unit error.

The [625-pair comparison](https://github.com/hmdfrds/glideboard/issues/124#issuecomment-8148455565) counts every pair of whole minutes from 0 to 24. At 120 and 180 units, 84 comparisons reverse, 8 give a false tie and 24 lose a real tie. The [arithmetic](../tools/rulers/limits.py) checks the count independently of the renderer.

### One extra point

The ordinary [two-frame layout](../pkg/glide/rows_display.blood) can give the second drawing the last point. It makes no promise of a shared scale. In the split example, a minute takes up 1/72 of a frame’s displayed width. With River at 18 min and Park at 17.999 min, the extra point matters.

| Page width | Frame widths | River length | Park length |
| ---: | ---: | ---: | ---: |
| 787 | 739 and 739, stacked | 184.75 | 184.73974 |
| 788 | 358 and 358 | 89.5 | 89.49503 |
| 789 | 358 and 359 | 89.5 | **89.74501** |
| 790 | 359 and 359 | 89.75 | 89.74501 |

At an odd width let the first frame have width `w`. The excess of Park over River is `(17999 − w) / 72000` page units. This is positive at all 406 odd widths from 789 through 1599. The figures above round for display. The test compares the unrounded coordinates. Pixel coverage and what a reader notices are separate questions.

For [side-by-side readings](https://github.com/hmdfrds/glideboard/issues/113#issuecomment-8157585210), try one shared width and leave the extra point outside both plots. Splitting the point equally would preserve the continuous lengths too. Compare the rendered edges before choosing between them. The existing one-frame pair avoids both choices.

## When space runs out

The [selection check](../tools/rulers/readings.py) goes from dusk to noon and back at width 320. The River bar shortens. On the plot only the selected ring moves. Swapping the axis directions, shifting the plot or keeping the dusk bar at noon must fail even when the caption is correct.

Extend just the bar scale to 30 min. At 24 minutes the River bar takes 96 drawing units. At 25 it takes 100. Park stays at 48. Each length is multiplied by 272/360 on the page. The plot still stops at 24. At 25 the selected dot and ring disappear. The key and reading remain and the notice identifies the River cell. At 24 the point returns.

The CLI prints a complete SVG for the requested width. It takes no height argument. At width 320 the dusk page is 1,011 units high. Its heading and reading would need 162 with both margins. A 161-unit host would lose the bottom margin.

For a **proposed** short host, compare the available height with the full SVG, including axes, notes and all rows. If only the existing title, selected key and caption fit, keep those lines together with their margins. One point below that limit, use the full text reading in a scrollable view. With an omission notice, prefer the full text over a summary that would lose the notice. This choice assumes the job is to read the selected pair. A task that needs the whole table still needs the full view.

The [native test](../cmd/view/rows_caption_tests.blood) uses a different pair of Market keys in one 320 × 320 scene. A long note occurs in the table too. Check the caption’s own lines, the selected key, the navigation description and the scroll position during a key press, paging and a pointer return. These are simulated inputs and text measurements.

## Which stroke changes?

In the [paint example](../tools/rulers/ink.py), River takes a paint passed through two calls. Park names a swatch directly. Passing `moss` at the outer call changes only River. Passing another swatch with the same RGB value can leave every SVG byte unchanged while changing the result of the next edit. Follow the argument, origin and declaration in [inspection](inspect-composition.md). Explicit parameter passing covers this example. An automatic cascade would need its own evidence.

[Contrast checks](../tools/rulers/contrast.py) use the unrounded [relative luminance](https://www.w3.org/TR/WCAG22/#dfn-relative-luminance). The two labels both display a ratio of 4.50, but only 4.502783 meets the 4.5 threshold. The reader refuses the 4.498127 case on export. For an arrow on a dark band, 2.999824 and 3.003237 both display as 3.00. Both arrows render. Only the second clears 3 against its adjacent band. Checking just the light card misses this. These are scoped comparisons using the [text](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) and [non-text](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html) criteria. No general accessibility result follows.

## Fixed inks

Keep a necessary legend with its marks. An editor palette can serve a different purpose. The [flower and fabric comparison](../tools/rulers/palette.py) models removing only the last swatch list at width 320. Both examples use 359 units of height with the list and 270 without it. In a 320-unit space the two printed codes fall below the edge. The model preserves the artwork, inspection and SVG description.

The flower uses decorative inks. The fabric needs a reader to identify Warp and Weft. Both colours give 112 in the same integer grey conversion. Labels beside the threads and visible gaps still identify the strands. Hiding either label, swapping them or closing the gap must fail even when the words still appear in the palette.

Keep the current print default for now. The shorter version loses the codes on paper. Before choosing a reader view, ask a new reader to name both strands in grey and a second person to reproduce the colours from a print. Compare a hidden list with a requested print key. Preserve the inspection in every version. The comparison does not add a switch.

## Repeat the study

Build [the CLI](cli.md) and run the comparison from the repository root. [Shared PC queue rules](../HANDOFF.md#working-on-this-pc) apply on the shared machine.

```sh
python tools/check_rulers.py PATH_TO_GLIDE
python tools/verify.py --group observations --group native
```

The [observations group](verification.md#find-a-group) exercises the compiled reader. The native group includes the simulated selection. The [cell controls](../tools/rulers/cells.py) move a value and all its references together to another equal token. They also extend a numeric token into the space that follows it. Reading the spelling alone misses this. Check the key and the gaps between consecutive source tokens on that physical line. Keep quotes, tabs, comments and line endings intact.

The [96 decisions](styling-decisions.md) separate retained checks from open questions and deferred work. [Vega-Lite](https://vega.github.io/vega-lite/docs/resolve.html) distinguishes shared and independent scales. [Cicero](https://arxiv.org/abs/2203.08314) describes transformations for responsive views. Neither determines the placement of these drawings. Revisit this choice if a [reader trial](https://github.com/hmdfrds/glideboard/issues/17) shows that the aligned pair hides an important relationship. Prepare prompts in [#70](https://github.com/hmdfrds/glideboard/issues/70) and record physical input and speech separately in [#25](https://github.com/hmdfrds/glideboard/issues/25).
