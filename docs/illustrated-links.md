# Which threads reach the loom?

The warp runs lengthwise. A shuttle carries the thread that crosses it. Both reach the same loom at different points. The finished cloth leaves from a third point.

Try the [Reed Room](../examples/composition/weave-room.glide). The two stations differ by one setting. Look for the arrow that turns while its tip stays still.

| Station 1 | Station 2 |
| --- | --- |
| ![The spool and shuttle feed the high loom. An arrow slopes down to the cloth.](design/pictures/loom-station-1.svg) | ![The two inputs meet the lower loom. The arrow to the same cloth slopes up.](design/pictures/loom-station-2.svg) |

*The spool, shuttle and cloth stay in place. The loom changes height.*

```sh
glide inspect examples/composition/weave-room.glide --sample station 1 --text
glide inspect examples/composition/weave-room.glide --sample station 2
glide inspect examples/composition/weave-room.glide --sample station 2 --at 1 feed
```

| Link | Station 1 | Station 2 |
| --- | --- | --- |
| `feed` from the spool | Arrives at (128,72) | Arrives at (128,96) |
| `pass` from the shuttle | Arrives at (128,116) | Arrives at (128,140) |
| `draw` to the cloth | Starts at (208,94) | Starts at (208,118) |

The loom moves down 24 units. The first two tips move with it. The third still points at the cloth at (254,106). Its wings turn to follow the shaft.

## Give each end a name

In the [source](../examples/composition/weave-room.glide), the spool exposes `anchor end = (34,0)`. The loom exposes `top`, `side` and `exit`. Once the calls have placed the four objects, three lines connect them.

```text
feed = warp.end -> loom.top stroke ink width 3
pass = shuttle.nose -> loom.side stroke ink width 3
draw = loom.exit -> cloth.edge stroke ink width 3
```

In a copy, exchange `warp.end` and `loom.top`. The first head now lands on the spool. The two other links keep their directions. The first sentence about a link becomes “feed from loom.top to warp.end.”

Each end names an anchor on an earlier single call in this frame. A part may expose a child’s anchor. An entire repeat or a conditional call cannot supply a unique, always present end. Draw shapes first, arrows next and labels last. Both arms of a conditional must respect that order.

For a second example, follow the water from the [rain collector](../examples/composition/rain-collector.glide). Two roofs supply separate inlets. Where does the tank empty?

```sh
glide inspect examples/composition/rain-collector.glide
glide inspect examples/composition/rain-collector.glide --at 1 water
```

Look for `tank.tap` followed by `bed.inlet`. Reversing them would suggest that the herb bed supplies the tank.

## Export the two drawings

Run from the repository root. In Command Prompt the redirections below write the SVG bytes to new files. On the shared development PC follow the [queue instructions](../HANDOFF.md#working-on-this-pc).

```bat
glide render examples/composition/weave-room.glide --sample station 1 --theme light --frame 1 672 428 > loom-station-1.svg
glide render examples/composition/weave-room.glide --sample station 2 --theme light --frame 1 672 428 > loom-station-2.svg
```

[Export one frame](single-frame.md) for a picture without the surrounding page. Omit `--frame 1 672 428` to include the model and reading. Use `--theme dark` to see how the loom’s inks adapt. The night scene of the rain collector uses fixed swatches.

## Read the actual connection

`glide schema` supplies a complete `trial.arrow.source_example`. Inspect the whole drawing first. Use the same source, pick and setting with `--at 1 feed` to read that occurrence. For a mark with `kind` equal to `arrow` follow the [inspection contract](inspect-composition.md#read-the-contract).

- `links[0]` names the start `a`. `links[1]` names the tip `b`. Each range covers the reference in the statement. `arrow_span` covers just `->`. Trace the paths to the frame’s anchors and the calls that placed them.
- `left` and `right` are the starts of the two wings. Each joins `b`. Their positions are computed after stretch and turn in frame coordinates.
- The page appends one direction per arrow in drawing order. Its word points to the statement. A multi-frame page identifies each group. An image describes the shared reading and the directions of just its own frame.

A program can inspect `glide.Artwork.Arrow` and the mark’s two links. Use `c.caption()` for the page or `c.frame_caption(1)` for its first frame. A source change or another pick or setting requires a fresh reading. Two points can occupy the same place and still belong to different declarations.

## Why one arrow

For a list of steps, the [two-line graph](../examples/loom.glide) uses 34 bytes. It leaves the positions to the drawing. These three illustrated links need exact attachment points. They use 148 bytes. A prefix form such as `feed = arrow warp.end loom.top stroke ink width 3` takes 157 across the three and puts direction before both points. We chose `->` between the names. Give each link a name of its own. An existing part called `arrow()` remains an ordinary call.

The first link takes 46 bytes. The [comparison](../tools/check_arrows.py) uses 171 for a line and two independently placed wings. Counts use UTF-8 statements without indentation, joined with one LF and no final newline. The manual shaft follows the loom but the wings still meet at (128,72) in station 2. A marker attached only in SVG would leave the native viewer and inspection to derive the same geometry separately.

## Space and limits

- Use at most 32 arrows across all frames. Separate the anchors by at least six stroke widths. The head extends four widths back and two to either side. Leave room for the rounded ink at the edge.
- At the chosen scale the shaft must be at least 1.25 points wide. Use the same [contrast requirement](label-edges.md) as a label. A ground-coloured stroke three times the ink width separates each link from the artwork. Leave space between links and keep their ink clear of label backings. Move the anchors or give the drawing more room if an export refuses.
- One arrow costs six native strokes. The background takes one of the 256 places. A full canvas can show 249 ordinary lines and one arrow. One more line requires another frame or a simpler drawing. SVG has no native canvas budget.

The library now calls its tile check `art_overlays_match` in place of `art_labels_match`. Update exhaustive matches for the new shape. Keep the tile returned by the layout. Arrows sit together just before the labels, so their count identifies the whole layer. A line with identical ends and ink cannot reuse an arrow’s slot.

For a frame with arrows, the tile check verifies arrow geometry, label clearance and painted colours. A fixed name has one colour across the ground and marks, even when other names use that colour too. Each arrow, endpoint and owning call needs a unique path. An omitted call still reserves its name against those paths. To verify the original owners, words and sample, use the composition and the original bytes.

## Why moving both ends should preserve the fit

Move two anchors at 16 and 17.2 by the same amount, say 0.003 stretched by 0.5. They stay exactly six widths of 0.2 apart. Subtracting the rounded positions can give 1.1999999999999993 and lose the link. Allowing a small error can let two strokes touch through their backings.

The [first stretch](../pkg/glide/arrow_projection_tests.blood) can place a point on a millionth. A [second stretch](../pkg/glide/arrow_positions_tests.blood) can place it on a billionth. Multiplying 0.003 by 0.333 twice gives 0.000332667. Compute the products and add the origin before rounding the frame coordinate. Otherwise the second anchor can arrive one binary step below 17.200332667.

The same rule applies to a new drawing and a detached one. Use the **published coordinates**. If a position round-trips in billionths, use those exact ticks. This is the finest decimal grid with distinct ticks over the entire million-unit frame. Otherwise keep every bit of the binary value. Compare the two positions before rounding any difference. For instance, moving the start at 0.125 one binary step toward the end at 0.875 shortens a six-width link of width 0.125, even though subtraction still gives 0.75.

The [comparison](../pkg/glide/arrow_measure.blood) uses bounded wide integers from the standard library. Squaring coordinates in 64 bits can overflow. Skipping distant boxes first keeps the close comparisons local. A diagonal wing can use a decimal tick when its signed displacement proves the projection.

We chose one rule that a reader can apply with the points alone. Replaying the full transform history would require that history even for detached geometry. Further nesting and arbitrary turns can already have rounded a point before it reaches the frame. Only the published points determine the checks. Revisit this limit if an author needs an exact construction across every transform.
