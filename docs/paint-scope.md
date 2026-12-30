# Can I recolour just one petal?

In the second print of [Night Garden](../examples/composition/garden.glide), follow the left outline of the second petal. Get its path from a [full inspection](inspect-composition.md). Frames start at 1 and repeats at 0.

```sh
glide schema
glide check examples/composition/garden.glide
glide inspect examples/composition/garden.glide
glide inspect examples/composition/garden.glide --at 2 "flower.leaf[1].outerLeft"
glide inspect examples/composition/garden.glide --at 2 "flower.leaf[1].outerLeft" --text
```

The last command includes this summary.

```text
  Paint in this selection, including this mark
    Written tint · line 22, byte 54 · 32 marks (6 in frame 1, 10 in frame 2, 16 in frame 3)
    Supplied rose · line 92, byte 21 · 60 marks in frame 2
```

**Stop if you want just one petal.** Both edits reach other petals. Give that petal a separate call to control its colour independently.

*Each row shows a separate edit in a copy of the original. Replace one name with `moss`, which follows the theme. The `rose` swatch has a fixed RGB value.*

| Replace only | Which marks change paint? |
|---|---|
| `tint` after `stroke` on line 22 | The left outline on every petal in all three prints |
| `rose` in `bloom(10,rose,peach,butter)` on line 92 | Both sides of the outline, body and vein on all ten petals in the second print |

## Check the exact marks

1. [Find the reader](discovery.md#find-the-reader) through `reader_pointers` using the successful check’s schema, `glide-trial/1`. Read `trial.commands.inspect.flags["--at"].paint_scope`. Use the flag’s `frames_from` and `frame_field`, then the descriptor’s `collection` and the flag’s `path_field` to choose a mark in the full JSON.
2. Resolve the descriptor’s `from` pointer on the focused JSON. In `paint_scope`, check `frame`, `path` and `scope` (`all_frames_current_pick_and_sample`). For each of the one or two `sites`, follow its `roles`. The descriptor’s `token` and `origin` pointers locate the written paint and outermost argument on the mark. A direct colour such as `plum` on `studio` has both roles at one site, shown as **Direct**.
3. Match each site’s `spelling` to the original UTF-8 bytes at `[span.start, span.end)`. Compare its ordered `readers` by frame and path. Keep the same bytes, pick and sample throughout. Reinspect after any change. An anchor such as `flower.leaf[1].tip` has no paint scope.

Equal colours can have different sources. Run `python tools/check_paint_scope.py PATH_TO_GLIDE` to try both edits and compare two versions of the rose flower. Changing the supplied colour to `amber` reaches 60 strokes in one version and 50 in the other, where ten strokes use `rose` directly.

The lists omit intermediate arguments and the RGB declaration. A later `ink` mark can hide a change from `teal` to `gold`. Omitted marks have no readers in this selection. Check and inspect a copy, render in both themes and review other rows and settings separately. Trial inspection never writes the file.

## Why follow the word in the source?

In a copy, try `bloom(10,rose,peach,rose)`. The first `rose` supplies 60 strokes. The second supplies only the halo and eye. Grouping marks by spelling or RGB would combine the two.

A client can scan the full inspection for matching `ink.span` or `ink.origin` ranges. The [paint check](../tools/check_paint_scope.py) uses that approach to check the focused answer. Glide computes the lists only for the requested mark, so a full inspection never repeats one long list on every petal. Revisit that choice if readers need to compare many marks in one request.

Glide checks every row of a table. The paint report reuses the selected drawing to check mark order, paint ranges and the focused call chain before printing. This catches an argument borrowed from a neighbouring call during formatting. An error in the expansion itself needs a different check, such as replacing one word in a copy and inspecting the changed marks.
