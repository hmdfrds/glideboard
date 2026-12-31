# Glide 1 · language preview

Glide is a text format for diagrams, illustrations and the words that explain them. Use the same named value for every appearance of a measurement. An agent and a reader can then locate the same fact without matching digits in an image.

This is the experimental subset implemented in [Blood](../pkg/glide/). Keep old `.board` documents on the existing reader. A host must choose the Glide reader explicitly. The reader requires `glide 1` on the first physical line. The [larger design](design/language.md) includes future experiments.

Use the [command line](cli.md) to inspect a scene, try a value or request a one-token edit. [Editor operations](../pkg/glide/edit.blood) check the expected value against the supplied source and return a proposal or a refusal. The host checks which copy is open and whether its revision is still current.

## A complete example

```text
glide 1
height = input 4 cm in 0..10 cm step 1 cm
frame 120 120 {
  y = scale 0..10 cm to 110..10
  stem = line (60,110) (60,y(height)) stroke moss width 4
  bud = circle (60,y(height)) radius 8 fill gold
}
say "The shoot is {height} tall."
```

In [shoot.glide](../examples/shoot.glide), change just the `4` on line 2 to `7`. The top of the stem and the centre of the bud both move from y = 70 to 40. The caption says “The shoot is 7 cm tall.”

| What to try | What to expect |
|---|---|
| [A short sequence](../examples/tree.glide) | `seed -> sprout -> tree` gives three nodes and two directed links. |
| [Two inputs to a loom](../examples/loom.glide) | Repeating `loom` reuses one node. Blank lines and comments between links change nothing. |
| [Tide at Gull Point](../examples/harbour.glide) | Change one input to move the sea, the grip and the reading. The `flood` and `ebb` scenes use the same artwork. |
| [Two editable readings](../examples/twin-gauges.glide) | Try each grip independently. Reset to the selected source scene. |
| [Two gauges](../examples/gauges.glide) | The base has east at 2 m and west at 1 m. The `later` scene sets east to 5 m. The west bar stays put. |

## What the reader accepts

- Put one statement or mark on a physical line. Use `#` to start a comment outside quoted text. Use spaces or tabs between adjacent words and numbers. Names start with an ASCII letter followed by letters, digits or underscores. Names are case sensitive. Captions and comments support Unicode. Directional controls and U+FFFE and U+FFFF are refused with a source location.
- Use `west = 1 m` for a fixed quantity. `input` adds an increasing closed interval and a positive step that divides it exactly. Values are signed decimals with up to three fractional digits, between −1,000,000 and 1,000,000. Write `0.5` for a half. Supported units are `m`, `cm`, `min` or no unit. Units must match exactly.
- `scene later { east = 5 m }` overrides one named value. Every other value comes from `base`. An explicit override equal to the base still owns its number. Values, scenes and the things and links outside groups share one set of names. Use each name once.
- A `frame` starts with positive width and height, then `{`. End with `}` on a line of its own. Coordinates start at the top left and increase to the right and down. A point takes two literal coordinates or scale calls, in any combination. Scale names and mark names belong to their frame. A scale must cover all allowed values it uses.
- Use `rect (0,0) (80,40) fill teal`, `line (0,0) (80,40) stroke ink width 2` or `circle (40,20) radius 8 fill gold` after a mark name and `=`. Widths and radii are positive. Paints are `paper`, `ink`, `teal`, `moss`, `gold` and `coral`.
- `pull = handle east along y at x=64` binds a vertical track to an input and a scale. Both ends of travel must fit inside the frame. Midpoints snap toward the higher input even on a reversed scale. A track with indistinguishable steps fails validation.
- `say "East {east}."` inserts the number and unit. Write `{{` and `}}` for literal braces, `\"` for a quote and `\\` for a backslash.

## Follow a link

In [the loom](../examples/loom.glide), `warp -> loom -> cloth` uses the same word `loom` as the target of the first arrow and the source of the second. The next line, `weft -> loom`, names the same node at a different byte range. [Inspect each arrow](cli.md#find-one-arrow) to see which words it uses.

A file has one graph. Blank lines, comments, values and scenes between its links do not divide it. A frame or a caption ends it. A name in the graph cannot also be a value or a declared scene. The implicit scene allows a node called `base`.

Give a thing words with `dock = "Dock"`, open a group with `{` after them and reach into it with `dock.a`. [Name the things in a graph](graph-groups.md) has the rules. `glide inspect` reads these forms and `glide render` draws them as [two lists](graph-groups.md#the-picture). The viewer refuses them for now.

`glide set` proposes numeric changes only. Replacing the middle word in a chain changes both links. To redirect just the first arrow while keeping `loom -> cloth`, you may need to split the chain into two lines. See the [graph design decision](graph-mentions.md).

## Reading from Blood

`glide.read_bytes(bytes)` takes UTF-8. `glide.read(source)` takes a string. Neither opens a file or runs instructions in a drawing. Check `doc.ok()` before using the document. On error, inspect `doc.errors` for a code, message and span. A failed read exposes no partial model. Keep the original bytes in the host when conversion fails or the source is too large.

Use `glide.propose(doc, edit)` for a document or `glide.propose_text(source, edit)` for the exact source string. Both resolve the declaration and its readers from the same fresh read. Check `proposal.ok()` first. Review `proposal.read_by` even when `changed` is false. It lists the owner first and then the scenes that inherit the value, in source order. An explicit override owns its value even when it matches the base. Refusals have no readers.

Skip the write when `changed` is false. Keep the opening, revision and request with the proposal. Check all three and the permission to write before installing the new bytes in the same atomic operation. On a conflict, reread and review a fresh proposal. If the host cannot make that check atomically, return the proposal without saving. Recompute from trusted input before using a proposal returned by another caller. [Follow a proposed edit](cli.md#which-scenes-change).

The experimental `EditBuffer` and `EditReply` have moved to the comparison tests. [Keep an edit with its original copy](edit-openings.md) when switching between identical documents or handling delayed replies.

A span uses zero-based byte offsets `[start, end)` and one-based line and byte column numbers. The optional leading byte order mark, CRLF and LF count toward offsets. A quantity’s span covers only its number. Use `glide.decimal` and `glide.number_text` for exact integer thousandths. `glide.project` returns drawing units. Never use a rounded drawing coordinate as the stored value.

| Resource | Maximum |
|---|---:|
| Source | 262,144 bytes |
| Physical lines | 4,096 |
| Tokens | 256 per line and 32,768 total |
| Name | 64 bytes |
| Quoted caption before expansion | 2,048 bytes between quotes |
| Facts, scenes, blocks, marks, runs, nodes and links combined | 1,024 |
| Groups inside each other | 12 |
| Diagnostics returned | 32 |

The graph counts as one block plus its distinct nodes and every directed link. The words of a node or link count one for each piece of text or value, and the first piece pays for the node or link.

Run [the viewer](viewer.md) to control a value or [export a still](cli.md#render-one-scene) with `glide render`. Both consume the same evaluated panels and bindings as `glide inspect`.

The [reader tests](../pkg/glide/glide_tests.blood) exercise failed reads and byte positions. The [example tests](../pkg/glide/example_tests.blood) check the two drawings above. The full package test command is `blood test` with Blood 0.0.28. Follow the [local run instructions](../HANDOFF.md#working-on-this-pc) on the shared machine.
