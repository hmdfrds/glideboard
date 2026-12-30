# Can a rope reach the far bank?

At fictional Cedar Bend the river is 42 m across. The `bank` record gives a possible rope length of 38 to 45 m. The `ridge` record raises the upper bound to 46 m. **Some lengths reach the bank in either record.** What changes if the river is 46 m across?

## Read the ruler

Open [Cedar Bend](../examples/composition/reach.glide) in the [viewer](viewer.md). Start with the default record and input.

```sh
glideview examples/composition/reach.glide
```

1. Read the caption, then find the low circle and high square on the ruler. **Both endpoints count**, including the hollow circle. The diamond marks the river span. The scenery stays fixed. Only the ruler is to scale.
2. Switch from `bank` to `ridge`. The square moves one tick right and the arrow follows it. The circle stays at 38 m and the diamond stays at 42 m.
3. Set the span to 46 m. At `ridge` the diamond lines up with the square. A 46 m rope just reaches, so **some** lengths qualify. Switch back to `bank` at the same span. Its longest rope falls a metre short, so **none** qualify.

Open the exact fit directly with this command.

```sh
glideview examples/composition/reach.glide --pick view ridge --sample span 46
```

Return to **42 m** for the pictures. Both use `bank`. Only one digit in the recorded length changes.

| Upper bound 45 m | Upper bound 46 m |
|---|---|
| ![The square and arrow mark 45 m. The circle stays at 38 m and the diamond at 42 m.](design/pictures/reach-before.svg) | ![The square and arrow move to 46 m. The circle stays at 38 m and the diamond at 42 m.](design/pictures/reach-after.svg) |

To reproduce the pictures, render [the original file](../examples/composition/reach.glide) and a copy with `bank 38 45` changed to `bank 38 46`. Both use the Light theme at width 960. Choosing `ridge` in the original gives the same geometry. Its reading points to a different cell.

## Which change is closest?

Start again at **42 m**. **Change** asks for the nearest setting with any different answer. **None** asks how far the river must widen before every rope falls short. The viewer measures distance in steps of the input, one metre here.

| Record | Upper square | Nearest change from 42 m | Nearest span with none |
|---|---|---|---|
| `bank` or `equal` | x = 242 | 38 m (all) and 46 m (none) | 46 m |
| `ridge` | x = 272 | 38 m (all) | 47 m |

At `ridge`, narrowing to 38 m takes four steps and widening to 47 m takes five. [Try a suggestion](preview-question.md) and press Escape to return to the previous input. Resetting the input and resetting the record are separate actions.

```sh
glideview examples/composition/reach.glide --pick view ridge --question coverage change
glide inspect examples/composition/reach.glide --compare coverage change
glide inspect examples/composition/reach.glide --pick view ridge --compare coverage change
glide inspect examples/composition/reach.glide --pick view ridge --compare coverage none
```

Each comparison above starts at the file's 42 m default. Check that `comparison.complete` is true and `comparison.goal` matches the request before reading `comparison.nearest`. Keep both answers in a tie.

## Use one measurement for the drawing and the words

This excerpt follows `glide trial 1` in the [river source](../examples/composition/reach.glide).

```text
rows trip(low m, high m) {
  bank 38 45
  ridge 38 46
  equal 38 45
}
pick view from trip at bank
drive span = 42 m in 38..47 m step 1 m
let lowerX = 32 + 30 * ((view.low - 38 m) / 1 m)
let upperX = 32 + 30 * ((view.high - 38 m) / 1 m)
let spanX = 32 + 30 * ((span - 38 m) / 1 m)
classify coverage = view.low .. view.high >= span
```

The first tick is at x = 32. Each metre adds 30 drawing units. Dividing the difference by `1 m` removes the unit. The record controls the two ends and the temporary input controls the diamond. The [classification](classification.md) compares the original decimal measurements, so rounding a drawing coordinate cannot change the answer.

**Why use a formula?** Placing the square at a fixed x = 242 works for `bank`. After the correction to 46 m the caption updates, the result at 42 m stays “some” and the square still marks 45 m. Using `upperX` for both the interval and the square moves them together. The [arrow](illustrated-links.md) follows the square's named tip. Fixed coordinates still suit the river scene and tick marks, which stay put across records.

A second drive could also move the square, but a change of record would then leave the author responsible for setting that drive to the recorded value. The formula reads the same cell as the classification. The independent drive still answers a different question, how wide the river is.

A second reading of the same cell costs another expression node. The limit is 256 nodes per record at the requested input. The reader uses the original tokens for all records. A named anchor needs one declaration check. Its position still depends on the record and is checked for every one.

Even a part that no frame calls must have positive stretch factors. If a measurement makes a factor zero or negative, the error names the row. This also applies to the first row. A factor that uses only the drive has no row to name.

### Keep the drawn point with its source

A drive can put a circle at x = 35. A second drawing can put it at x = 45 with the same caption, names and byte positions. This also works if a table in one drawing fits in the space occupied by comments in the other. A caption or a list of source positions cannot distinguish those circles.

For a model or a drawing with arrows, the reader keeps one copy of the selected frames, paint list and decisions. It checks them with the selected reading before returning an inspection, a frame caption or an SVG. Keeping the copy for models without tables matters when the caller gives one of them a frame from another drawing. The [caller tests](../cmd/glide/measured_tests.blood) try both swaps and put the original frame back.

Use the composition returned by the reader as a whole. Call `matches_source` with the bytes you plan to inspect. Treat `ok` as a check for a drawing and a clean report only. A drawing without a model or arrows has no saved copy of its geometry. Read the source again if you have changed fields in memory.

### Reading a literal on many records

For a table with more than one row, parse each numeric literal on the first row and keep the results in evaluation order. A literal’s exact value is independent of the record. Each formula can have its own list. There are at most 64 lists and 256 expression nodes in all. Every record still supplies its own measured values and pays for each use.

Compare the two ways to evaluate `let x = p.level + 1.125`. In two steps the formula instead adds `base`, defined by `let base = 1.125`. The long input inserts 250,000 zeros before the 1. Both spellings must return the same result. Within each input the two implementations must agree byte for byte on the entire report, including the source spans, work and coordinates.

The two cost columns show the median over five Windows `inspect` processes in CPU cycles, including startup. Both implementations ran on the same core. Each went first in 20 of the 40 pairs for cell inputs. On each long input the version that kept literals went first three times out of five. On short cell inputs the other version went first three times. Ratio divides the kept median by the reread median. Disjoint means their observed ranges did not overlap.

| Input | Rows | Literal | Reread | Kept | Ratio | Disjoint | Rule |
|---|---:|---|---:|---:|---:|---|---|
| Cell in one step | 1 | Short | 21,207,752 | 21,245,478 | 1.002 | No | Pass |
| Cell in one step | 1 | Long | 30,425,535 | 29,178,415 | 0.959 | No | Control |
| Cell in two steps | 1 | Short | 21,191,400 | 20,583,559 | 0.971 | No | Pass |
| Cell in two steps | 1 | Long | 30,901,747 | 29,123,502 | 0.942 | No | Control |
| Cell in one step | 64 | Short | 22,321,981 | 20,159,748 | 0.903 | No | Pass |
| Cell in one step | 64 | Long | 103,525,632 | 35,643,738 | 0.344 | Yes | Pass |
| Cell in two steps | 64 | Short | 21,216,546 | 20,922,273 | 0.986 | No | Pass |
| Cell in two steps | 64 | Long | 111,832,914 | 47,699,512 | 0.427 | Yes | Pass |
| Drive in one step | 64 | Short | 21,992,068 | 22,742,021 | 1.034 | No | Extra |
| Drive in two steps | 64 | Short | 21,224,936 | 20,234,367 | 0.953 | No | Extra |

The [rule set before the test](https://github.com/hmdfrds/glideboard/issues/68#issuecomment-8191439101) requires both long 64-row medians to fall by at least half. Reject a rise above ten percent on a short cell case when the ranges are disjoint. Use the exact counts for both tests. The long single row controls for parsing without repetition. The extra cases replace `p.level` with a drive input `d` to test formulas that use no cell. These figures apply to this trial on one host.

### What if a measurement is missing?

Use a required numeric column in a [calculation](models.md) after a drive. Match the units. Changing `high m` to `high m?` makes `view.high` invalid in the formula even when the selected row has a number. Expect `formula_field` and no drawing. Text and closed choices cannot supply a coordinate either.

A separate [classification](classification.md) can describe an absent endpoint as `missing`. That means evidence is incomplete. A result of `none` requires enough evidence to rule out every length. Use a declared record key. An unknown key fails, and the reader never fills gaps by interpolating between records.

The reader checks every row at the requested input. An invalid calculation or impossible placement on another row rejects the request. Only the selected row's terms appear in the result. Check other input settings separately.

## Trace the arrow as an agent

```sh
glide schema
glide check examples/composition/reach.glide
glide inspect examples/composition/reach.glide --pick view ridge
glide inspect examples/composition/reach.glide --pick view ridge --at 1 pointer
```

1. Read `trial.commands` and `trial.calculation_cells` in the [catalog](discovery.md). For `check` and `inspect`, require exit 0, `ok` true and `schema` equal to `glide-trial/1`. Keep the same UTF-8 bytes, key and input across both inspections.
2. Start with the complete frame. Find the `pointer` mark by path. Its `links` run from `guide.start` to `upper.tip`. The focused command isolates the arrow. Use the full result to find the `upper` instance and its `terms` entry for `upperX`.
3. Match that entry's `declaration` to the `span` of `upperX` in `sample.terms`. Its `cells` entry has a `span` for the formula's `view.high` and a nested `cell.span` for the original `46`. Check `cell.key` is `ridge`, `cell.column` is `high`, `value` is `"46"` and `unit` is `"m"`.
4. Match the same cell to `classification.high.cell` and the corresponding caption entry in `words`. Check that the interval ends at (272, 200) and the arrow ends just above it at (272, 182). The repeated value 45 in `bank` and `equal` illustrates why matching by number alone can select the wrong record.

The optional `cells` list preserves direct measured operands in order, including repeated reads. The `uses` list names direct references to the drive or earlier terms. In Blood, follow `SampleTerm.cells` to each `SampleCell` and its `CellRef`. Use byte offsets from `start` up to but excluding `end`, including any leading byte order mark in the count. After a reorder, look up the key again and read fresh spans.

### Try a repeated measurement

Suppose `high` and `near` both contain 45 m and the drive `tip` is 45 m. These two calculations put a dot at x = 45.

```text
let twice = (view.high - tip + view.high) / 1 m
let mixed = (view.high - tip + view.near) / 1 m
```

Raise only `high` to 46 m. Now `twice` gives 47 and `mixed` gives 46. In `twice` the two use spans differ but both identify the same cell. In `mixed` they identify two different columns. To follow the written order, merge `uses` and `cells` by each use's starting byte.

### Why keep the source of each use?

The [Vega formula transform](https://vega.github.io/vega/docs/transforms/formula/) can store a derived field on a record. Here, a calculation can also depend on the temporary setting. Keeping the operand addresses with the sampled result lets us trace two uses to one observation without adding a column to the table. The [W3C provenance model](https://www.w3.org/TR/prov-o/#qualifiedUsage) likewise distinguishes a use from the entity used.

## Turn the ruler upright

![The upper square marks 14 cm. The lower circle marks 9 cm and the goal diamond marks 12 cm.](design/pictures/sprout-before.svg)

The [seedling](../examples/composition/sprout.glide) is a fixed sketch. Each centimetre moves a mark **up** by 36 drawing units. The top tick at 16 cm is at y = 56. From `basil`, choose `thyme` to raise the upper square from 14 cm to 15 cm (y = 128 to 92). Choose `sage` from `basil` to raise only the lower circle from 9 cm to 10 cm. The diamond stays at 12 cm until you change the goal. At a 10 cm goal every possible `sage` height qualifies, including the lower endpoint.

```sh
glideview examples/composition/sprout.glide --pick plant thyme --theme dark
glide inspect examples/composition/sprout.glide --pick plant sage --sample target 10
```

[Input tests](../cmd/view/measured_tests.blood) · [Geometry and renderer checks](../tools/check_measured.py)
