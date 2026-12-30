# Which arrow did I point at?

In [the loom](../examples/loom.glide), which links would change if you replaced the first `loom` with `spindle`?

```text
glide 1
warp -> loom -> cloth
weft -> loom
```

```mermaid
flowchart LR
  W[warp] -->|1| L[loom]
  L -->|2| C[cloth]
  F[weft] -->|3| L
```

**Links 1 and 2 share the same word.** The third link reaches the same node through a different mention. Replacing the first word would leave `weft` connected to `loom`.

```sh
glide inspect examples/loom.glide --text
glide inspect examples/loom.glide
```

| Link | From | Arrow | To |
| --- | --- | --- | --- |
| 1 | warp [8,12) | [13,15) | loom [16,20) |
| 2 | loom [16,20) | [21,23) | cloth [24,29) |
| 3 | weft [30,34) | [35,37) | loom [38,42) |

These half-open UTF-8 byte ranges assume the example’s LF line endings. The [CLI guide](cli.md#find-one-arrow) shows two identical links with CRLF. The numbers belong to one reading of the file. Inspect again after any edit.

## Keep the spelling with the link

The [reader](../pkg/glide/graph_read.blood) sees every name and arrow. It records both roles as it reads each line. Library callers that used an index pair in `Graph.edges` use `edge.from.node` and `edge.to.node` for layout. For source locations use `edge.from.span`, `edge.arrow_span` and `edge.to.span`. The first mention still lives on the node.

Endpoint pairs alone cannot tell the two `a -> b` links in `a -> b -> a -> b` apart. A separate table of ranges could drift when links move. A single typed edge keeps the three ranges together. Layout still compares the two node indices, so repeated links get distinct rows even when their positions in the source differ. The renderer keeps the same visible names and spoken directions.

[Inspection](../cmd/glide/output.blood) reads the source once more before producing text or JSON. It evaluates that reading with the scene and the preview of the picture and compares every value and every panel as a whole. Checking spelling alone would accept an arrow from a comment. Checking offsets alone would miss a changed name, group or label.

Two authored captions could spell the graph header and its entire link report, with the suggested bytes pointing into a comment. The human reading labels each caption with its panel number. The CLI refuses a cached caption that differs from the source in any way. The SVG writer uses `valid_reading_line` to reject a line break or direction control. JSON keeps the authored words in the caption’s `text` field.

## Where a host has to take care

* **Address units.** In `glide 1\r\n# é🪶\r\na->a->a`, bytes [20,22) point to the first arrow. The same numbers in UTF-16 units point to the second. Convert against the original bytes and check the round trip before highlighting. The surrounding `a->a` looks right either way.
* **Reopening.** Two buffers with identical bytes can both have revision 1. An unchanged numeric reply from one passes the [old single-buffer check](edit-openings.md#what-distinguishes-the-designs) in both. A [test host](../pkg/glide/graph_opening_tests.blood) also checks an opening serial, panel, link ordinal and all three spans. That serial belongs only to the test. A production host still needs to invalidate queued operations, focus and undo across openings.
* **Writing.** `glide set` proposes a numeric change. It cannot retarget an arrow. To move only link 1, a writer may have to split the chain into separate statements and preserve link 2. [The editor and conversion work](https://github.com/hmdfrds/glideboard/issues/182) must prove this before retirement of the separate board reader.

## Cost and checks

The [limit case](../tools/graph_limit.py) fits one panel, one node and 1,022 self-links in 262,144 bytes and 4,096 lines. Each stored edge adds three spans of four 64-bit numbers each. The checker logs the actual response length including LF and the compact size with the three ranges removed. The input limit does not bound the response. Changing the final letter introduces a second node and must fail at line 4,096, byte column 69 with empty stdout.

Run the [same CLI checks on Windows and Linux](verification.md#compare-the-linux-and-windows-cli). Compare the reported lengths, hashes and refusal. [Occurrence checks](../tools/graph_occurrences.py) also exchange identical tokens, move a blank line between them and compare Light and Dark exports across line endings. Revisit the storage choice if measured client costs warrant a smaller representation that passes the same checks.
