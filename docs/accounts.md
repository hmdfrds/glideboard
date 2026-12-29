# Did Omar say they walked back?

Lina said they walked. At [Sable Bay](../examples/composition/quay.glide), Omar has **no recorded account of the return**. He denies taking the ferry on the way out and gives no other route.

| Question | Lina | Omar |
|---|---|---|
| Ferry on the way out? | We took the ferry out. | No ferry on the way out. |
| Ferry on the way back? | No ferry back. We walked. | **No account recorded** |

## Keep the leg and switch speakers

From the repository root, open the [viewer](viewer.md#build-and-run) with the outbound leg selected. The [input](viewer.md#step-through-a-model) named `speaker` has two settings, 0 for Lina and 1 for Omar.

```sh
glideview examples/composition/quay.glide --pick leg out --sample speaker 0
```

1. Look for Lina’s ferry. Press **More** (+) once. The question should stay the same, the caption should name Omar and the entire crossing should disappear. Press **Less** (−) to bring Lina’s ferry back.
2. Choose `back` in the row controls. Follow Lina’s dotted trail. Press **More** again. The trail should vanish and the caption should end with “Omar — not recorded”.

```mermaid
flowchart LR
  O["out · Ferry on the way out?"] --> L["Lina · crossing"]
  O --> D["Omar · denial"]
  B["back · Ferry on the way back?"] --> W["Lina · footpath"]
  B --> M["Omar · missing reply"]
  D --> N["No route drawn"]
  M --> N
```

*Both of Omar’s pictures leave the water clear. Read the caption to tell a denial from a gap.*

## Trace the reply

```sh
glide schema
glide inspect examples/composition/quay.glide --pick leg out --sample speaker 1
glide render examples/composition/quay.glide --pick leg back --sample speaker 0
glide inspect examples/composition/quay.glide --pick leg back --sample speaker 1 --text
glide inspect examples/composition/quay.glide --pick leg back --sample speaker 1
```

Follow the [trial commands](inspect-composition.md#read-the-contract). Match `pick.key` and `sample.input` to the requested leg and speaker. Join `words[].text` for the caption. Follow the reply’s `cell` to its key, column and UTF-8 byte span in the same source. In the frame’s `branches`, follow each [decision](conditions.md#inspect-and-compare) to see which travel marks the question, speaker and exact reply support.

In a copy, replace Omar’s return cell `_` with `"not recorded"`. The caption stays the same. Look up `back` and column `omar` in `table.rows`. The cell’s `kind` changes from `missing` to `text`. Look for quotation marks around the literal words in the row above the drawing in the SVG and below it in the viewer. Both accounts can appear there, whichever speaker you choose.

## Read the logbook

At [Lantern Hill](../examples/composition/observatory.glide), each observation has one key. Compare the eyepiece with the logbook beside it.

| Question | Mira | Ren |
|---|---|---|
| A blue arc at dusk? | No, I didn't see an arc. | Yes — a blue arc! |
| A gold ring at midnight? | My note says "a gold ring". | **No account recorded** |

```sh
glide inspect examples/composition/observatory.glide --pick plate duskRen
glide render examples/composition/observatory.glide --pick plate nightMira --theme light
glideview examples/composition/observatory.glide --pick plate nightRen
```

Start at `nightRen`. The glass and page should both be clear. Choose `duskMira`. Her denial puts three lines in the logbook and leaves the glass clear. Look for the same three lines with Ren’s blue arc at `duskRen` and Mira’s gold ring at `nightMira`. The centre of the ring stays dark.

### Can a different entry change the sky?

In a copy, add this row inside `rows log` and select it with `--pick plate fog`.

```text
  fog "A blue arc at dusk?" "Ren" _
```

An [earlier design](https://github.com/hmdfrds/glideboard/issues/48) matched the dusk question and read a fixed cell, `log.dusk.ren`. In the [comparison](../tools/accounts/borrowed.py), that rule drew Ren’s dusk arc at `fog` beside “not recorded”. Editing only the other entry erased the arc.

Here, `fog` should start with clear glass and a blank page. Change only the unselected `duskRen` reply to `"No, I didn't see an arc."`. Reopen the copy at `fog`. Both glass and page should still be clear. Select `duskRen` to confirm the edit. Expect three lines and no arc.

The quay’s two controls let you hold the question steady. At the observatory, separate optional reply columns could make Ren’s gap trigger warnings during Mira’s complete reading. Each condition checks every operand. One key per observation keeps those checks on its own row. Changing observers costs another selection, and a missing reply still gives three notices, one each for `arc`, `ring` and `denial`.

## Challenge the pictures

Use the two tables above as independent keys. Compare each question, name and exact reply, including punctuation. Try each change separately in a fresh copy.

- Reverse the rows. Each named choice should keep its answer. Swap Omar’s outbound denial with Lina’s return reply in both row orders. Asking only “Did they take the ferry?” misses two wrong attributions per order, four in all. The return walk loses its supporting quote.
- Give Lina and Omar the same outbound denial. Switching speakers should change the name and the source cell, even though the quotation and picture stay the same.
- Swap only the quay questions. Neither route should appear. Removing the final period from Lina’s original outbound reply alone should fail the declared choice check.
- In a copy, change the jetty trim’s second point from `(32,2)` to `(250,2)`. Select Omar on the way out. His denial still reads correctly, but an amber line now joins the banks. The print and the viewer checks must both catch that false crossing.
- Compare the complete labelled row in the text reading, visible SVG and SVG description. Swapping just the speaker labels is an error even if both quotes and the final caption survive. A correct quote linked to the wrong speaker or the wrong source span also fails. For example, Ren’s arc must point to Ren’s own dusk question even though Mira’s reads the same.

These fictional drawings show reports. They cannot settle what happened. New wording or translations need a fresh review of the matching rules. Separate work covers [typed descriptions](https://github.com/hmdfrds/glideboard/issues/76), [study materials](https://github.com/hmdfrds/glideboard/issues/70), [reader comparisons](https://github.com/hmdfrds/glideboard/issues/17) and [physical input and speech](https://github.com/hmdfrds/glideboard/issues/25).

The [viewer test](../cmd/view/account_tests.blood) switches speakers in one window with a small route drawing. It counts strokes on the picture’s own canvas. The header has its own strokes. The [two-client check](../tools/check_accounts.py) uses the complete examples above. Run it in the [models group](verification.md#find-a-group). It compares the printed words and the source links separately, then checks the pixels of each still against the expected reply.

## Capture the eight views

Use the original files and a fresh output name for each [still](viewer.md#themes-and-stills). On the shared PC, use the [one-core queue](../HANDOFF.md#working-on-this-pc). A still records one viewport. Repeat the speaker switch in one window to check that the leg stays selected.

```sh
glideview examples/composition/quay.glide --pick leg out --sample speaker 0 --width 320 --height 1500 --theme light --frames 2 --headless-render out-lina.png
glideview examples/composition/quay.glide --pick leg out --sample speaker 1 --width 320 --height 1500 --theme light --frames 2 --headless-render out-omar.png
glideview examples/composition/quay.glide --pick leg back --sample speaker 0 --width 960 --height 1500 --theme dark --frames 2 --headless-render walk-back.png
glideview examples/composition/quay.glide --pick leg back --sample speaker 1 --width 960 --height 1500 --theme dark --frames 2 --headless-render silent-back.png
glideview examples/composition/observatory.glide --pick plate duskMira --width 320 --height 1500 --theme dark --frames 2 --headless-render denial-log.png
glideview examples/composition/observatory.glide --pick plate nightRen --width 320 --height 1500 --theme dark --frames 2 --headless-render silent-log.png
glideview examples/composition/observatory.glide --pick plate duskRen --width 960 --height 1500 --theme light --frames 2 --headless-render dusk-ren.png
glideview examples/composition/observatory.glide --pick plate nightMira --width 960 --height 1500 --theme light --frames 2 --headless-render night-mira.png
```
