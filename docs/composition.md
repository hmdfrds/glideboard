# Compose a picture from local parts

In [Night Garden](../examples/composition/garden.glide) a printmaker draws a petal once. The three prints use six, ten and sixteen copies. In [Wind wheels](../examples/composition/wheels.glide) a count comes from the selected exhibit. Both use the same Blood reader.

[Inspect a print and trace its source](inspect-composition.md) with the compiled tool. It can also export a labelled SVG.

Start with the first line `glide trial 1`. This is a read-only experiment. A caller can use `glide.compose_bytes(bytes, glide.RowPick {})` on the original UTF-8, or `glide.compose(source, pick)` on a string. Check `ok()` before using a result. A failure returns diagnostics with source spans and no partial drawing. The older [Glide 1](glide.md), [observation](observations.md) and [.board](board.md) readers remain separate.

## Make a small rosette

```text
glide trial 1
swatch lake = rgb(24,104,118)

part leaf(tone paint) {
  left = quad (0,-6) (-18,-23) (0,-48) stroke tone width 4
  right = quad (0,-6) (18,-23) (0,-48) stroke tone width 4
  anchor tip = (0,-48)
}

part bloom(n count, colour paint) {
  repeat i in n {
    petal = leaf(colour) stretch (6/n,1) turn (360*i/n)
  }
  heart = circle (0,0) radius 7 fill gold
}

frame 144 124 fill paper {
  flower = bloom(8,lake) at (72,62)
}
say "Eight leaves around a gold centre."
```

Each `petal` call narrows its local x coordinates to 6/8 of their original values. A turn of 45° separates neighbours. The point `flower.petal[0].tip` lands at (72,14). The next lands near (105.94,28.06). The point belongs to the drawing even though it has no visible mark of its own.

```mermaid
flowchart LR
  A["One leaf shape"] --> B["Apply a paint argument"]
  B --> C["Stretch x by 0.75"]
  C --> D["Turn by 45° times the index"]
  D --> E["Place the centre at 72,62"]
  E --> F["Eight pairs of curves and eight tips"]
  F --> G["Paint the centre last"]
```

The reading here is author text. If you change `8` to `10`, update the sentence too. Use a table when a value should supply a drawing, its [labels](label-values.md) and its reading.

## Read the file in order

1. Optionally give one [table and named pick](observations.md). Fields in a caption use the pick name. A selected `number` field may also supply a count. The reader checks every selectable row, including rows other than the initial one.
2. Optionally declare [one model input and its calculations](models.md). A row records an observation. A drive supplies a chosen value.
3. Optionally [compare named cells or the drive](conditions.md). Declare any named swatches as `swatch lake = rgb(24,104,118)`. Each channel is a whole number from 0 through 255. A swatch keeps its exact opaque RGB. The roles `paper`, `ink`, `teal`, `moss`, `gold` and `coral` follow the host theme. Swatch and part names must be distinct from these roles.
4. Define each `part` before it is called. A parameter has type `paint` or `count`. Supply one argument per parameter in order. Parentheses are required even for a part without parameters. A part cannot be named `line`, `quad`, `circle` or `text`. A call may use only earlier parts, which prevents recursion.
5. Give one or more `frame WIDTH HEIGHT fill PAINT` blocks. Each frame is independent. Write one statement per line and close a block with `}` on its own line. Names for marks, calls and anchors are unique within their block. End with one primary `say` reading and optional [conditional sentences](conditions.md#keep-one-place-in-the-drawing). It must contain more than white space for every selection.
6. The expanded marks in a frame paint in source order. A call paints its body in place. A repeat block contains exactly one named call. It expands from index zero through count minus one. Nest repetitions by calling another part.

A composition can include [optional observations and closed choices](missing.md). Declare which columns permit gaps.

The scanner accepts the [same names and decimal literals](glide.md) as the original language. `#` starts a comment outside quotes. A leading byte order mark, CRLF and missing final newline are all allowed. A label uses the quoted text rules of the reading. A name in braces [shows its value](label-values.md), and a doubled brace is a brace. Markup and commands inside a string are data.

## Place a part

Write the optional clauses in order after the call. Each missing stretch defaults to 1. The default turn is zero and the default origin is (0,0).

| Clause | Interpretation |
|---|---|
| `stretch (6/n,1)` | Stretch local x and y independently. Both factors are positive. |
| `turn (360*i/n)` | Rotate clockwise in degrees. x increases to the right and y increases down. |
| `at (177,203)` | Translate in the parent's coordinates. Apply outer transforms last. |
| `at tower.hub` | Place this call's origin at a point exposed by an earlier single call. The point has already been transformed. |

An expression in a stretch or turn consists of a decimal, an optional multiplication by this repeat's index, then an optional division by a count. Counts are whole numbers from 1 through 64. A computed scale or turn outside its bounds fails the complete drawing. Table fields used as counts must have type `number`. The experiment does not convert lengths or text to counts.

Use `anchor hub = (0,-178)` inside `stand` to expose a named location. A point may be a coordinate pair or an earlier single call's anchor, such as `tower.hub`. Referencing an entire repeat as if it had just one tip is ambiguous. Use paths with indices in the resulting inspection. A part can expose one of its own child's points under a new local name.

Use plain numbers for drawing coordinates. If a [model](models.md#write-the-model) gives the seam in centimetres, convert it before placing the stitch. In the [strip](../tools/indigo/strip.glide), 38 cm starts at x = 36 and each centimetre adds 24 drawing units.

```text
let x = 36 + 24 * ((seam - 38 cm) / 1 cm)
```

At 42 cm, `needle = stitch() at (x,0)` places the stitch at x = 132. Dividing by `1 cm` cancels the unit. Use `{seam}` in the caption so the reader still sees 42 cm. The [indigo example](indigo.md) puts the same measurement on a different scale.

## Draw and label

| Example statement | Interpretation |
|---|---|
| `spar = line (0,0) (0,-125) stroke ink width 2` | A straight segment. |
| `feed = warp.end -> loom.top stroke ink width 3` | An [arrow between exposed points](illustrated-links.md). Place it directly in a frame after the artwork and before labels. |
| `edge = quad (0,-125) (27,-109) (20,-78) stroke teal width 6` | A quadratic curve with one control point. |
| `cap = circle (0,0) radius 15 fill gold` | A disc. An unequal final stretch would turn a disc into an ellipse, so the reader rejects it. |
| `tag = text "Hub" at wheel.centre offset (226,6) size 26 fill ink` | An upright label, centred on its offset baseline. The offset is optional. |
| `rain = text "Rain {depth}" at (160,63) size 18 fill teal` | A label that [reads a value](label-values.md) by the rules of the reading. |

Strokes have positive widths in the final frame's units. Stretch moves the centreline and control points. It leaves stroke width alone. A circle's radius follows its uniform scale. Text size and offset use frame units. The offset moves the label independently of its reference point. The reading order and paint order require all labels to follow the geometric marks. The reader checks the baseline, and each renderer must still check the text box and ink.

The [Reed Mill weave](weave.md) uses a fixed palette and gaps between threads. Change one ink or one crossing, then follow the result by name.

## Trace an occurrence

In Night Garden the third frame contains `flower.leaf[1].tip`. The outer call supplies sixteen as `n`. The second petal uses a stretch of 0.375 and a 22.5° turn. The tip reaches approximately (221.39,95.83) after placement at (177,203). A shared change to `outerLeft` affects 32 curves. A different paint argument in the middle call can leave the other frames intact.

- Use the frame and exact occurrence path as the address in this evaluation. It can disappear when an argument, a row or a part changes. Re-evaluate before using it again.
- Follow `parent` through the instances. Each has the call name, the referenced definition, the statement, parameters and supplied arguments. An argument's `origin` follows forwarding to the written paint, count or selected cell.
- `uses` gives the direct count cells used for the call, its repetition and its transform. For indirect dependencies, also follow the ancestors and each `links` entry to its target anchor. A drawing that moves with `tower.hub` need not read a cell itself.
- Source ranges use zero-based UTF-8 bytes, including the byte order mark and any carriage returns. The end is exclusive. Line and byte column start at one. Use these ranges on the original revision only.

## Limits

| Resource | Bound |
|---|---|
| UTF-8 input and lines | 262,144 bytes, 4,096 lines, 256 tokens per line and 32,768 tokens overall |
| Definitions | 32 swatches, 32 parts, eight parameters per part, eight frames |
| Table and text | 64 rows, eight columns, 256 bytes per text cell or label, 2,048 source caption bytes and 4,096 bytes per reading |
| Source and expansion | 1,024 counted source items. A separate budget of 1,024 calls, anchors and marks across all frames for **each** selection. A label counts each reference and each piece of text between them. Typed words alone count once. |
| Calls | Twelve nested calls, 64 iterations per repeat |
| Numeric bounds | Up to three decimal places. Local stretch factors from 0.001 to 1,000. Composed scales from 0.000001 to 1,000,000. A final coordinate or a turn has magnitude at most 1,000,000. |

Computations at a coordinate, radius or combined scale limit can overshoot by one or two binary64 steps. The reader accepts these and brings a published coordinate or radius back to its endpoint. Larger overshoots fail.

The library checks names, types and references even in unused definitions. It evaluates geometric bounds with real arguments for reachable calls. It never opens a file, a window or a network connection. The [parts tests](../pkg/glide/composition_tests.blood), [numeric tests](../pkg/glide/art_matrix_tests.blood) and [limit tests](../pkg/glide/art_limits_tests.blood) exercise these rules.
