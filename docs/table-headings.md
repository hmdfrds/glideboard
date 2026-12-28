# Read a tinted table heading

A market board uses white for Sales and black for Stock. Keep both fills in the document, even when a tint interferes with the title.

```text
sales: Sales { shape: sql_table; style.fill: #FfFfFf; left: 0; top: 0; item: int; price: int }
stock: Stock { shape: sql_table; style.fill: #000000; left: 244; top: 0; item: int; count: int }
```

## Dark

Before the fix the left title sits on a grey wash.

![Two fictional tables before the fix. Sales is pale on a medium grey.](design/pictures/market-before-dark.png)

The white moves to a stripe in the margin. The heading keeps its place.

![The same two tables with white on the left edge of Sales. Stock is unchanged.](design/pictures/market-dark.png)

With Stock selected, compare [the old dimmed title](design/pictures/market-before-dark-focus.png) with [the new one](design/pictures/market-dark-focus.png).

## Light

Both titles already work on Light when neither table is selected. The two renders of this view agree pixel for pixel.

![White behind Sales and grey behind Stock in the Light theme.](design/pictures/market-light.png)

Selecting Stock used to make Sales difficult to read. The title now keeps its ink while the rest of the card fades.

![Before the change. Stock is selected and the Sales title is pale grey.](design/pictures/market-before-light-focus.png)

![After the change. The Sales title is dark and the rest of its card stays dim.](design/pictures/market-light-focus.png)

## What the renderer checks

For each table heading, [boardview](../pkg/boardview/headers.blood) tests the plain name or both signed words of a rename against the intended background. A visible heading gets an opaque background so the group behind it cannot change the result. Each ink needs a ratio of at least 4.5 to 1 in linear light and after rounding the composed colours to eight bits per channel. The check also models an eight-bit stored background and the byte used for glyph opacity. The painter tries the requested opacity first and raises it if needed. At zero opacity the heading disappears.

The board comparison reader clears the original fills when it places removed and added words beside each other. Here the header checks both inks against the neutral comparison background. An ordinary table keeps its authored fill. Neither view rewrites the source.

The two supplied themes have suitable inks on the raised surface. Hosts supplying a custom resolved palette need to check their own ink, red and green against that surface. This check covers heading colours. The contrast of body text, tiny letters after zooming out, and the accessibility of the surrounding application require separate checks.

### Sales at normal size

The white fill on Dark originally gave Sales a contrast ratio of **2.60 to 1**. These are calculated ratios for the replacement, using the palette values and the title opacity before rasterization. Highlighting Stock dims Sales to 28 percent. The title keeps more ink when it needs it.

| Theme and source of the white fill | Treatment | Normal | Stock selected |
|---|---|---:|---:|
| Dark, on Sales | White stripe on the raised surface | 11.24 | 6.12 |
| Dark, inherited from a group | Keep the inherited wash | 5.50 | 4.85 |
| Light, on Sales | Keep the wash | 15.51 | 15.32 |

The Dark title uses half opacity when Stock is selected. The Light title needs full opacity on this background. The [tests](../pkg/boardview/headers_tests.blood) check those choices on the resolved colours. The picture comparison checks where the change appears on screen.

## Repeat the comparison

Use the [one-core queue](../HANDOFF.md#working-on-this-pc) for each command. Use Blood 0.0.25 and a new output folder for the current four pictures.

```sh
blood test pkg/boardview
python tools/check_board_headers.py market-pictures
python tools/test_board_headers.py
```

The [tests](../pkg/boardview/headers_tests.blood) include nested fills, signed renames, clicking the stripe, fading and a rounding boundary. The [picture check](../tools/check_board_headers.py) draws both themes at 480 × 128, highlights Stock and compares all four images. To repeat the historical comparison, use Blood 0.0.21 in [the heading release](https://github.com/hmdfrds/glideboard/tree/2149dd3da1d58879aa2f4f47858b3ec0e36a4e09) and add `--before BASE` to that revision's picture command. Substitute a clean `v0.1.0` checkout for `BASE`. In that comparison the pixels outside the Sales heading must stay unchanged.

The [negative controls](../tools/test_board_headers.py) change copies of the saved pictures in memory. They remove letters, reduce contrast, strip alpha and substitute an unselected image for the focus view. The pixel check looks for strong ink across each title, the selected border of Stock and the dimmed body of Sales. The Blood tests check the actual words and positions. A screenshot alone cannot establish that every letter is readable.

The original [package pair](board.md#original-transfer) remains at `v0.1.0`. The [0.1.1 pair](https://github.com/hmdfrds/glideboard/issues/72) introduced this treatment. See the [current toolchain and package pins](board.md#use-the-released-packages) and repeat the [caller trial](https://github.com/hmdfrds/glideboard/issues/5) before adoption.
