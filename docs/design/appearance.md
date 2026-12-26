# Light and dark, with room for an artist

**Two built-in palettes. No theme code to write.** In a viewer offer **Auto**, **Light** and **Dark**. Auto follows the host, with Light as the standalone fallback when no preference is available. These are viewing choices. They never add a line to a drawing. An app could supply its own brand colours once. An author can specify a precise colour wherever the work demands it.

## The same fabric in two rooms

The cloth is the subject. Changing blue to yellow would be changing what the reader came to inspect. A drawing *about* the cloth has a different job. It should explain the weave clearly in either room.

![A fixed blue and orange swatch beside the same thread diagram in light and dark. Top thread passes under then over, bottom passes over then under.](pictures/appearance.svg)

This is a design study of [weave 06](pictures/weave.png). It shows the proposed colours and gaps. The [test notes](evidence.md#the-same-drawing-in-light-and-dark) separate these measurements from native Blood output.

On the left in each look, the two horizontal threads use the same blue. The vertical threads keep their orange. On the right the page shows through on each side of the thread that passes in front. Its direction is visible even when the two inks look alike. Top row goes under, then over. The bottom row reverses that sequence.

## When to name a colour

| Author's intention | In the drawing | Result |
|---|---|---|
| Follow the page | `stroke ink` or `fill teal` | Resolve that name in the active palette. Draw a flow diagram without mentioning colours at all. |
| Keep the colour exact | `indigo = rgb(26,89,113)` | Same source sRGB in both modes. Name the swatch and provide its value in the reading when colour itself is information. Give fixed art a fixed opaque ground. |
| Choose a pair for an exhibition | `river = paint light rgb(0,105,103) dark rgb(114,222,211)` | Later spelling to test against simply mapping a host role. Refer to `river` by name everywhere. No second copy of a picture. |

The first row fits the [small grammar](language.md#what-a-first-reader-must-understand). The later examples are proposals. A pair is paint data, available only to paint properties. Do not let it branch on scene, change a number, move a point or decide whether a sentence holds. A local name has one source. Refuse ambiguous declarations, incomplete pairs and out-of-range channels. No imported code, remote themes or user-defined cascade.

For example, the [printmaker](language.md#design-your-own-parts) can keep the title, flower and sheet together in either theme. The surrounding caption still follows the viewer.

```text
rose = rgb(182,45,65)
peach = rgb(255,187,145)
printInk = rgb(73,33,58)
frame 354 455 fill peach {
  flower = bloom(petals, rose, peach) at (177,203)
  title = text "Night Garden" at (177,383) align centre size 43 fill printInk
}
```

## A drawing anyone could change

Here is the small key at the right of each pair in proposed notation. The full-colour fabric uses its own inks. Both views would read the same four records.

```text
glide 1
rows crossings(place, x, y, above) {
  nw  "top left"      45  45  "vertical"
  ne  "top right"     83  45  "horizontal"
  sw  "bottom left"   45  83  "horizontal"
  se  "bottom right"  83  83  "vertical"
}
pick here from crossings at nw

part upright(x) {
  space = line (x,13) (x,115) stroke paper width 23
  warp = line (x,13) (x,115) stroke ink width 13
}

frame 128 128 fill paper {
  top = line (13,45) (115,45) stroke teal width 13
  bottom = line (13,83) (115,83) stroke teal width 13
  left = upright(45)
  right = upright(83)
  each p in crossings {
    when p.above == "horizontal" {
      gap = line (p.x-15,p.y) (p.x+15,p.y) stroke paper width 23
      turn = line (p.x-15,p.y) (p.x+15,p.y) stroke teal width 13
    }
  }
}
say "At the {here.place} the {here.above} thread passes over."
```

Use **flat ends** on these strokes or draw exact rectangles. The top-right repair ends at x = 98. At (106,45) the horizontal thread should still be teal. Round caps on the two repair strokes would [erase it there](evidence.md#leave-a-gap-or-paint-it).

The page-coloured stroke leaves five units of space on either side of the narrower one. On a flat sheet this has the same intended geometry as leaving intervals out of the lower thread, as the illustrated key does. A textured ground needs a real gap. Do not paint a flat strip over the texture.

**Flip only the bottom right.** Change `se` to “horizontal” and keep `nw` selected. Only one crossing in each drawing changes. The reading about the top left still says “vertical”. Select `se` to hear its new answer. Now switch to Dark. Check that the reading stays the same. This is a useful test for any subject where depth changes locally, including a route crossing over one road and under another.

This later experiment needs rows, parts, arithmetic and conditional marks. Treat `above` as a closed choice between the two named directions. Reject an unknown word, a missing cell or coordinates inconsistent with the four fixed intersections. For an editable grid, derive positions from shared column and row definitions. None of this requires the renderer to know what a loom is.

## What the host supplies

1. **Reader preference.** The host resolves its base scheme and supplies plain values for the current palette. An embedding app can map its own custom themes to these names. Missing optional entries fall back to stock choices for that base. Check the resulting pairs on the chosen paper. A bad or unknown backdrop calls for a known sheet and its inks, with a diagnostic. Keep font settings, user contrast requirements and reduced motion independent of the scheme.
2. **The drawing.** The host owns the surrounding controls. Inside a picture, resolve a mark's explicit paint, argument or local default as specified in the [style rules](language.md#design-your-own-parts). Names use the resolved palette. Literal sRGB stays literal. A drawing cannot restyle a save, error, link confirmation or focus control. Selection needs a second cue, such as a ring outside the measured point or a named row.
3. **Comparison.** In the ordinary comparison view reserve red and green for removed and added items. Give them signs and words. Show any exact old and new swatch values in the change description. Keep a separate original view for checking the art. A reader's theme switch creates no change entry. An authored palette edit is a presentation change with a source location.
4. **Output.** For a printable copy begin with the light scheme. Offer a deliberate “as viewed” copy too. Resolve all roles and backgrounds for that copy. Record the chosen colours, document revision, selected state, assumptions and relevant font identities. Keep authored sheets intact. Use labels, gaps or hatching for monochrome. Test an actual print. Screen RGB cannot guarantee a physical match.

[D2](https://d2lang.com/tour/themes/#dark-mode) can specify an alternate dark theme. [CSS Color 5](https://www.w3.org/TR/css-color-5/#light-dark) describes selecting a colour from a pair. Those are precedents for the two choices here. Keep the Blood boundary small enough to test without a browser or a style engine.

The current host already [separates ink, fill and motion](https://github.com/hmdfrds/workspace/blob/dd6e84bf7733117fc01f2c9ec1a654031a5613b6/pkg/look/theme.blood#L12-L59) and [checks a number of surfaces](https://github.com/hmdfrds/workspace/blob/dd6e84bf7733117fc01f2c9ec1a654031a5613b6/pkg/look/theme.blood#L122-L141). Keep that legacy contract under the [transfer checks](plan.md). A new drawing can stand on its own painted surfaces. They need separate checks.

## First palette to try

| Name | Light | Dark | Light on paper | Dark on paper |
|---|---|---|---:|---:|
| `paper` | `#FAF9F4` | `#102630` | — | — |
| `ink` | `#152F38` | `#F6F2E7` | 13.32 | 13.99 |
| `teal` | `#006967` | `#72DED3` | 6.19 | 9.77 |
| `moss` | `#436A33` | `#AFD777` | 5.95 | 9.55 |
| `gold` | `#8C590A` | `#EFC668` | 5.61 | 9.65 |
| `coral` | `#A13F31` | `#FFAC91` | 6.09 | 8.62 |

The last two columns are screen contrast ratios to 1 for an opaque foreground against that column's paper. Use the unrounded values for decisions. For this native prototype borrow the W3C [ordinary text target of 4.5](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) and [essential graphical boundary target of 3](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html). Include [another visible way to tell items apart](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html). These checks alone cannot establish accessibility.

**Why both colours matter.** For the two papers above, a single opaque text colour cannot meet 4.5 on both. Their ratio is 14.85. An intermediate colour reaching 4.5 against each would require at least 4.5 × 4.5 = 20.25 between the papers. Even black on the dark paper and white on the light paper fall short on the outer sides. A shared mid-grey such as `#777777` can clear 3 for a graphic on both. Use the required contrast for the job. [Relative luminance and the contrast ratio](https://www.w3.org/TR/WCAG22/#dfn-relative-luminance) define the calculation.

**Why one check per theme is insufficient.** The dark mode ink against the peach poster gives just 1.47. The stock light ink gives 8.54. The printmaker's plum in the illustration gives 8.18 and stays on the sheet in both schemes. None of the ten possible pairs among the five foreground colours in either scheme clears 3 when placed directly against each other. A line chart can label its ends, a map can separate adjacent routes with paper, and a weave can break the lower line at a crossing. Verify that any separator survives the smallest output size and does not silently move a measurement.

## A caption should stay put

Suppose the word *Peach* sits half on a pink swatch and half on the page. In Light the ordinary ink works. In Dark no one flat text colour reaches the text target across both. If the swatch edge matters, put the caption on a strip of its own in both views. The reader can keep their place.

An automatic label can stay on the drawing if a checked ink exists for each scheme at the same location. The inks may differ. Check the grounds that the text actually crosses, using the values available to the view. In the [55 background pairs](evidence.md#can-a-label-stay-in-one-place) we tried, fourteen allowed this. An author can always use a clear strip or keyed reading. No need for a colour-picking wizard.

## Contract to test in Blood

- Resolve a style at the output boundary. A palette-only switch must keep the same values, keys, selected leg or sample, measured geometry, caption, comparison meaning, and source bytes. Invalidate old paint and wait for the replacement frame before re-enabling hits. A change in metrics, layout, clipping or meaning cancels a gesture. A release during an unverified frame must cancel it too. Preview a pinned comparison in one scheme on both sides.
- For default text against a verified opaque area try the preferred ink, then a checked black or white. If a label crosses several fills, a photo or a translucent layer, require contrast everywhere it needs to be read. Where that cannot be established, move the label onto known paper or into a keyed reading. Keep the chosen position stable across both palettes. Keep other marks clear. An explicit artist's colour that fails should be identified at the source. Offer a separate readable rendition. Never silently “fix” the swatch.
- Use the same mechanism for important graphics on an unknown background. If the essential boundary cannot be verified, offer a labelled or patterned diagram and its values. Make system contrast settings authoritative for controls and safety messages. If an alternate drawing remaps an authored colour, identify that fact and retain access to the literal value. Test real system settings, keyboard focus and spoken descriptions.
- Re-run the fixed artwork beside the diagram after an edit, a theme change, a switch back and an export. Also test a failing host palette, a theme change while pressing a handle, a colour-only diff, an object that is itself red or green, small labels over two fills and a chart with more categories than available colours. Assign names, shapes or patterns by stable category identity. Never wrap the palette and leave two unlabeled items indistinguishable.

[Back to the illustration studies](README.md) · [Measured evidence](evidence.md) · [Engineering plan](architecture.md)
