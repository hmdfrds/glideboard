# Start with an unfamiliar drawing

You have a file and the [compiled CLI](cli.md). You want to know which measurements the drawing uses and what you can ask about them. Read the same file throughout. The example is an [indigo wash on cloth](indigo.md).

```sh
glide schema
glide check examples/composition/indigo.glide
glide inspect examples/composition/indigo.glide
```

To start from a question instead of a file, [look it up in the guide](../examples/README.md).

## Find the reader

Use the first command to get the catalog. Pass the source to plain `check`. For a source held in memory, pass the catalog's `stdin` value (`-`) as the filename and supply the original bytes on every call. Keep the arguments separate. A path, caption or label can contain characters a shell treats as commands.

1. Require exit 0 and `ok` equal to `true`. On an error, read the diagnostics on standard error. An early failure can use the root schema before the CLI has selected a reader.
2. Resolve each entry of `reader_pointers` on the catalog. The empty pointer selects the entire catalog. Choose the **one** reader whose `schema` matches the successful check. Stop if there is no unique match.
3. Read `commands` from that reader. Build each request in the order given by `args` and respect `required` and `excludes`. The result of `render` is SVG. Keep plain JSON for discovery, even when reading it yourself.
4. Request a full inspection. A short check can omit a declared question. Resolve the flag’s `requires_inspect` pointers on the full result, then check `requires_values` on the selected record. Require every named value to be present and non-null. **Zero is a measurement.**

Use `--text` for a follow-up reading. A caption can say “All values qualify” even in a drawing with no question. A calculation can also look like a caption. In plain `inspect` JSON, look for the `classification` object before trying a comparison.

| First physical line | Success schema | Pointer | What you can inspect |
|---|---|---|---|
| `glide 1` | `glide/1` | empty | [Binding owners and dependent scenes](cli.md#which-scenes-change) |
| `glide rows 1` | `glide-rows/1` | `/rows` | [Named observations](read-observations.md) |
| `glide trial 1` | `glide-trial/1` | `/trial` | [Parts and optional controls](inspect-composition.md) |

A UTF-8 byte order mark is allowed. Put comments and blank lines below the header. A [board](board.md) has its own reader. A filename alone cannot tell you which commands apply.

## Ask about the cloth

The original inspection of `loom` gives a range of 38–46 cm and a seam at 42 cm. Some lengths reach the seam. How far must the seam move for none to reach it?

| Read this field | Value | Use it for |
|---|---|---|
| `pick.name` and `pick.key` | `reading` and `loom` | Choose an observation |
| `sample.name` and `sample.input` | `seam` and `"42"` | Preview a position |
| `classification.name` | `reach` | Ask about contact |

Append `--compare seam none` to the original inspection command. It fails with `unknown_classification`. Keep the source and change the name in that argument to `reach`.

```sh
glide inspect examples/composition/indigo.glide --compare reach none
glide inspect examples/composition/indigo.glide --pick reading loom --sample seam 47
glide inspect examples/composition/indigo.glide --pick reading loom --sample seam 47 --at 1 marker.point
glide render examples/composition/indigo.glide --pick reading loom --sample seam 47 --theme dark
glide inspect examples/composition/indigo.glide
```

```text
Seam position      38        39 … 42 … 46           47 cm
Lengths reaching   All           Some               None
                                 Start ── 5 steps ──►
```

Ten settings cover the whole grid. The arrow shows the shortest change that puts the seam beyond the recorded range.

At 46 cm the longest wash still reaches the seam. The nearest answer is `["47"]`, five 1 cm steps from `"42"`. The preview puts the marker there. Inspecting again without those flags gives 42 cm and the original observation.

Inspect with `--pick reading faded` instead. The lower bound is missing. A comparison returns `missing_evidence`. A completed search with no solution returns an empty `nearest` array and a null distance. Keep these outcomes separate.

## Build a different request

Read the pointer names below from the chosen flag in `commands`. Bind each selector to this inspection and repeat any temporary selection when following a path.

| Flag | Where to find its arguments |
|---|---|
| `--pick PICK KEY` | Resolve `pick_from` for the name. Choose a row in `rows_from` by `key_field`. Read `selected_from` and `initial_from` separately. |
| `--sample NAME VALUE` | Resolve `name_from`, `value_from` and the lower bound, upper bound and step in `grid_from`. Supply a decimal on this grid without a unit suffix. |
| `--compare NAME GOAL` | Resolve the question's own `name_from`. Choose from `goals`. Both endpoints may be literal numbers. |
| `--at FRAME PATH` | Use `frames_from` and `frame_field`. Choose a `path_field` from an entry in `path_collections`. Frame numbers start at 1 and repeat indices at 0. |
| `--frame NUMBER WIDTH HEIGHT` | [Export one drawing](single-frame.md). Count drawings from 1 and check both side limits. Omit `--width` and `--compare`. |

For a mark, follow the `--at` flag’s `paint_scope` descriptor to [find other marks that share its paint](paint-scope.md).

Before a comparison, count the candidates in `sample.steps`, including the two ends. Check `max_candidates`. Multiply the count by the source byte length for `max_comparison_bytes` and separately by the number of rows, at least one, for `max_comparison_rows`. Read all equally near answers in order. In the [kite](compare-settings.md), `--pick view park --sample ribbon 42 --compare coverage none` gives 46 m. Change the goal to `change` and both 38 and 46 m are four steps away.

A drive alone, as in the [crank](inspect-models.md), permits sampling. A comparison requires a declared question. An `off_grid` diagnostic can point at the author’s domain. Correct the argument and keep the source intact. Spans are zero-based, half-open UTF-8 byte ranges in the revision that produced the report.

Only `glide 1` offers `set`. Get the binding’s `original` and `owner` from `inspect`. Pass the original number as `--expect` and target that owner. Check `read_by` on the `set` proposal even when two scenes have the same value. Skip an unchanged proposal. [Review before saving](cli.md#before-saving) and require a host that can replace that exact revision atomically.

## Why discovery starts with a check

Two files called `picture.glide` can support different commands. Even the same drawing can offer a drive without a question. Guessing from the extension fails on both the cloth and the lock. Reading only the first line identifies the syntax but cannot tell you which declarations exist. A plain check selects the reader. A full inspection of those bytes supplies the names and values.

We keep the command rules in the catalog and publish pointers to the facts in the inspection. This lets a client follow a renamed question without a second grammar. For example, the seam can be called `thread` and the reach question `clearance`. Neither name has to occur in the client.

Use a fresh inspection after the source or selection changes. Two rows can have the same numbers at the same position and different captions. The rows and trial readers retain the input bytes and declarations with a resolved reading. They keep a copy of the source, table, chosen words and, for a sampled drawing, the evaluated terms. The report rejects a different calculated value or reference, and a source swap that preserves length, offsets and visible marks. A display assembled from fields alone has no such record. Use the result of the reader for display. Editing a shape by hand can leave it inconsistent with its sources.

A row can be outside a plot at both 6 and 7 minutes. Its notice changes even when the picture stays still. Two columns can also agree on height and disagree on which cell the mark uses. Checking just the table and the chosen key misses these differences when a caller mixes two results. The row reader keeps a copy of the resolved frames and notices with the reading. This costs space for one more bounded result and lets both short and full inspections check the same evidence without running the reader again. A trial drawing with a drive or arrows keeps one copy of the selected frames, paints and decisions. A formula can switch from a literal to a cell without moving any of the source spans. Keeping the frames for both lets the reader catch a swap in either direction. It checks that copy before inspection or export. Other trial drawings check the reading without keeping a second set of frames.

If a future reader can prove the same source and selection without retaining a copy, compare both on rows with equal numbers and a different caption before replacing the check.

## Copy a minimal trial

Pass the string at `trial.source_example` to `check` and `inspect`. Try the three positions 0, 45 and 90 degrees with `--sample angle VALUE`. The blue dot moves right and the reading changes. The example declares `swatch lake = rgb(20,95,140)`. Its inspected colour is `#145F8C`.

The catalog lists `deg` in `trial.drive_units`. To ask about the angle, insert `classify arc = 0 deg .. 45 deg >= angle` before the swatch, following the [declaration order](composition.md#read-the-file-in-order). Give both literal endpoints the drive’s unit. For a unitless drive omit both units. The nearest answer to `--compare arc none` is 90 degrees.

Run the [discovery client](../tools/check_discovery.py) with `python tools/check_discovery.py PATH_TO_GLIDE`. It uses standard input, checks the original selection after each temporary change and exercises wrong names, renamed inputs, missing measurements and comparison limits.
