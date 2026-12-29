# Check a label at the print limits

[Issue #81](https://github.com/hmdfrds/glideboard/issues/81) covers the inclusive range of 11 to 128 display units for a [composition label](inspect-composition.md). At page width 488 the frame below has 440 units available. Its label should print at exactly 11. Multiplying the two binary approximations gives 10.999999999999998.

```text
glide trial 1
frame 448 100 fill paper {
 letter = text "H" at (224,50) size 11.2 fill ink
}
say "Letter H."
```

## Use the same decision in both printers

```mermaid
flowchart LR
  F["Frame, label and available space"] --> B{"Exact size within 11 to 128?"}
  B -->|No| R["Try one column or refuse the print"]
  B -->|Yes| P["Place text and backing"]
  P --> S["SVG text and rectangle"]
  P --> N["Native preflight and font measurement"]
```

A frame width, frame height and label size come from decimal literals. Recover their integer thousandths `w`, `h` and `s` only if each converts back to the original value. For inner width `W` and `c` columns, `A = W − 16(c − 1)` remains after gaps. The smaller of `A × s / (c × w)` and `540 × s / h` sets the text size. Compare by cross multiplication. With up to eight frames, 1,600 units of width and one billion thousandths per literal, the largest product is at most 4,320,000,000,000.

Use the exact endpoint on equality. Retain the existing floating projection for interior values. Even a tolerance of one billionth changes real outcomes. Three square frames of side 990999.97 at page width 1071 leave 991 units after margins and gaps. With size 32999.999, the strip projects to 11 minus 1 / 2972999910. Stack the frames. At width 1072 they fit in a row. Rounding to an integer would also erase valid size differences.

For a 448-unit page, call `art_svg(c, dark, 448)` or `art_layout(c, dark, 400)`. The layout takes the inner width after two 24-unit page margins. For a 448 × 240 frame with H at size 143.36, those 400 units give exactly 128. Passing 448 to the layout would put that H above the limit.

Use the tile returned by `art_layout`. Each tile now carries `strip_width` and `columns`. Native preflight calls `art_overlays_match` to check the projection, size, baseline, full backing, contrast, fixed ground and label inks, overlap with earlier labels and clearance for directed links. A detached label size or frame dimension off the source decimal grid is rejected for labelled tiles. Keep the selected palette with its drawing. The validator checks contrast for theme colours.

## Keep contact independent of drawing order

At page width 448 the right edge of B touches the left edges of A and C at 131.44. Changing the order of these three labels must leave all three readable. Moving B right to 95.001 overlaps. Moving it left to 94.999 opens a gap.

```text
glide trial 1
frame 380 380 fill paper {
 a = text "I" at (154.736,152) size 121.6 fill ink
 b = text "II" at (95,218.5) size 60.8 fill ink
 c = text "II" at (154.736,285) size 60.8 fill ink
}
say "Labels."
```

Trimming the most recently placed label can change the next comparison. Compute each backing directly from its own centre. The [projection](../pkg/glide/art_label.blood) uses the chosen size ratio `P × s / Q`. Advances are hundredths of an em, so a common denominator of `200 × Q` represents half an advance, the ascent, the descent and the margins exactly. Compare grid edges before division and round a shared edge once. The largest intermediate width fits in a signed 64-bit integer even for 256 characters of 125 hundredths each. Adjust the stored length down one binary step only if adding it to the origin would overrun the computed edge.

A stretch can move the centre off the original decimal grid. Use the finer backing grid when the transformed coordinate and the separate signed offset each convert back exactly. Otherwise use the projected baseline and margins directly on that axis. A rotation or sampled expression can still produce inexact coordinates. Contact outside the backing grid follows floating arithmetic. The text baseline stays on the original drawing transform.

Native font fallback can still make a valid plan too wide. SVG leaves font choice to its reader. Rechecking a detached label plan cannot identify the requested theme or authenticate the source of the other marks.

## Native examples

| Width 448 · Dark | Width 432 · Light |
|---|---|
| ![Capital H at 128 display units on dark paper](design/pictures/label-h-dark.png) | ![Narrow capital I at 128 display units on light paper](design/pictures/label-i-light.png) |

Use the middle sizes in the second and third rows below. The stills use two native frames, heights 472 and 700, and the same sources as the check. The baseline is at (224,176) for H and (21.45,25) for I, in frame units.

## Repeat on the old and proposed revisions

Use Blood 0.0.21 and the [shared verification queue](../HANDOFF.md#working-on-this-pc). Record both full commits. Build `glidecli.main` and `glideview.main` from each clean checkout into separate empty output directories. Keep the same fonts, rendering backend and scale. Run the [candidate check](../tools/check_label_edges.py) from the proposed checkout with each matching pair. Substitute the actual executable paths.

```sh
python tools/check_label_edges.py OLD_VIEWER OLD_GLIDE --before
python tools/check_label_edges.py NEW_VIEWER NEW_GLIDE
```

Each row uses the same source for both themes and both printers. Use a centred capital I at width 432 to exercise its narrow backing. The other rows use H. The middle value must reproduce the original refusal with `--before`. The adjacent controls must have the same outcomes in both runs. The expected results below describe the proposed version.

| Page width | Frame | Sizes in source order | Expected print |
|---|---|---|---|
| 488 | 448 × 100 | 11.199, 11.2, 11.201 | Refuse, 11, above 11 |
| 448 | 448 × 240 | 143.359, 143.36, 143.361 | Below 128, 128, refuse |
| 432 | 42.9 × 50 | 14.299, 14.3, 14.301 | Below 128, 128, refuse |
| 320 | 380 × 1026 | 20.899, 20.9, 20.901 | Refuse, 11, above 11 |

The check uses decimal fractions independent of the implementation. It verifies inspection and unchanged source bytes, SVG size and translated placement, or the expected refusal diagnostics with no output file. On a successful native print, it checks the two stems and crossbar of H or the narrow stroke of I and estimates the baseline from the lowest ink pixel. The native probes reject sparse dots and a solid bar in place of H. A narrow bar can resemble I, so the pixel check establishes only approximate shape and position. The SVG checks reject zero opacity, a displaced letter with unchanged coordinates, a shifted origin, a letter inside an unpainted definitions block and an opaque sheet over the frame. Moving the same sheet behind the frame must pass. Save the check output for review. The temporary images are removed.

A PNG cannot distinguish adjacent binary sizes. The [native tests](../cmd/view/print_label_size_tests.blood) check the declared font, width and baseline and reject altered plans. The [layout tests](../pkg/glide/art_label_size_tests.blood) cover touching backings with both neighbours 0.001 away. They include both paint orders for a stretched part, all six orders of the three labels above, and a height-limited print at page width 959 that fits in a strip at 960.

Run both test files through the [normal verification process](../CONTRIBUTING.md#verify-locally) including `print`. The proposed pair runs there. Keep the separate `--before` comparison on the earlier pair. Have a second reviewer repeat the decisive cases on the same head and base. Record the actual outcomes, a capture or diagnostic and any skipped checks before marking the issue verified.

## Keep a one-point frame

At page width 320 the following [strip](https://github.com/hmdfrds/glideboard/issues/123) has 272 points of room. Its height is exactly `49 × 272 / 13328 = 1`. Multiplying by the rounded scale instead gives 0.9999999999999999. The same error occurs on the other axis when the 540-point height cap limits a 49 × 26460 frame.

```text
glide trial 1
frame 13328 49 fill paper {
  band = line (0,24) (13328,24) stroke ink width 16
}
say "One narrow strip."
```

The [layout](../pkg/glide/art_layout.blood) chooses one ratio `P/Q` for the frame and its labels. Using the thousandths and available width above, take the smaller of `A / (c × w)` and `540 / h`. Both `P × w` and `P × h` must reach `Q`. Set the corresponding bound to exactly one on equality. Keep the drawing transform for strokes and interior extents.

Hosts that build their own tiles should call `art_layout` for the bounds. The public `art_overlays_match` check now rejects a sub-point frame even when its dimensions are proportional and it has no labels. Native preflight recomputes the plan and rejects even a one-step change to the clip. A host can supply floating dimensions off the decimal grid only for frames without labels or arrows.

| Short side | Single frame at 320 | Beside four 272 × 100 frames at 1472 |
| --- | --- | --- |
| 48.999 | Refuse | Stack the five frames |
| 49 | Print at one point | Keep one row |
| 49.001 | Print above one point | Keep one row |

Rounding the displayed size would keep a 29366.667 × 100 frame in a three-column strip at page width 961. Each slot has 881/3 points. The projected height is only 88100000/88100001, so the frames must stack. A width of 29366.666 fits. Even a tolerance of one billionth would wrongly admit 998466.667 × 3400. Revisit the integer bounds if the language changes its decimal precision or dimension limits.

For the frame comparison use Blood 0.0.25 and fresh matched builds as above. Run the [same check](../tools/check_frame_edges.py) from the proposed checkout for both pairs.

```sh
python tools/check_frame_edges.py OLD_VIEWER OLD_GLIDE --before
python tools/check_frame_edges.py NEW_VIEWER NEW_GLIDE
```

The earlier printers must refuse both exact singles and stack the five frames at equality. Check the neighbours in both themes. Compare the original stroke with one in the paper colour. For each exact axis, change only the colour of a wide stroke and measure its clipped run in the native images. An unchanged image pair and a shortened or shifted SVG clip must fail their probes. Pixels cannot establish an exact decimal extent. The [layout tests](../pkg/glide/art_extent_tests.blood) check the fractional slots and retry earlier labels when the last frame forces a column. The [viewer tests](../cmd/view/print_extent_tests.blood) check the declared clip and reject inconsistent plans before painting.
