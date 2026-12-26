# Draw from named readings

An observation is a recorded value. A drawing, a plot and a sentence can all point to the same cell. Picking a different row gives another view of the same bytes.

The [canal lock](../examples/observations/lock.glide) has two readings at 4 m. The gates are shut at `wait` and open at `go`. Looking up the water level alone would lose that difference.

```mermaid
flowchart LR
 T["wait · 4 min · 4 m · Both shut"] --> S["pick now from lock at wait"]
 S --> A["Boat and water at y = 180"]
 S --> B["Selected dot at 236, 46"]
 S --> C["At 4 min the chamber reads 4 m. Gates — Both shut."]
 G["go · 5 min · 4 m · Upper open"] --> K["Pick go by name"]
 K --> D["Same water level, different dot and words"]
```

This diagram explains the model. [The original study](design/language.md#observations) shows the design target. The [Blood reader](../pkg/glide/observations_read.blood) is the current implementation under [#29](https://github.com/hmdfrds/glideboard/issues/29). Command output and the native chooser are separate steps in [#30](https://github.com/hmdfrds/glideboard/issues/30) and [#31](https://github.com/hmdfrds/glideboard/issues/31).

## A complete example

```text
glide rows 1
rows lock(time min, level m, gates text) {
  enter 0 1 "Lower open"
  shut  1 1 "Both shut"
  wait  4 4 "Both shut"
  go    5 4 "Upper open"
}
pick now from lock at wait

frame 310 220 {
  x = scale 0..5 min to 20..290
  y = scale 0..5 m to 190..10
  each r in lock {
    dot = circle (x(r.time),y(r.level)) radius 6 fill ink select now
  }
}
say "At {now.time} the chamber reads {now.level}. Gates — {now.gates}."
```

1. Start the first physical line with `glide rows 1`. Use a UTF-8 `.glide` file. [Glide 1](glide.md) and [`.board`](board.md) have separate readers.
2. Declare one table, its columns and one row per line. The first name in each row is the key. Column names must be distinct and so must keys. Every row needs one value for every column.
3. Use `number` for a unitless quantity, `m`, `cm` or `min` for a quantity with that unit and `text` for a quoted string. Units appear once in the header. A number has at most three decimal places. Inside a text cell, escape a double quote or backslash with a backslash. Braces, `#` and command names remain literal data.
4. Declare one `pick` with its table and initial row. A temporary choice must name that pick and an existing key. Presentation order follows source order. Reordering rows keeps the selected identity. A deleted or unknown key produces `unknown_row` with no replacement picture.
5. A frame can use scales, rectangles, lines and circles. Use `now.level` in a scale to refer to the selection. Scales used by the illustration must cover every observed value they draw. The full [canal example](../examples/observations/lock.glide) uses the same level to place the boat and the water.
6. End one frame with an `each` block. Repeat one circle. Both coordinates use scaled numeric fields from its loop variable, such as `r.time`. End the circle with `select` and the pick name. The two axes need distinct endpoints and matching units. Each mark instance keeps its authored name and row key.
7. Finish with a single `say` reading. A substitution uses the selected row, such as `{now.gates}`. Fixed words and field references retain separate source ranges. Cell text never becomes another substitution.

The plot frame keeps both axes even when no dot fits. Each `SampleAxis` names a source scale, its column index, the scale name’s byte span and the expression applying it to a row. `scale.domain` gives the range and unit. `scale.first` and `scale.last` give the drawing coordinates of the low and high endpoints in thousandths. Increasing drawing y runs down the page.

The [basil example](../examples/observations/basil.glide) uses the same rules for five visits to a plant. Day seven gives a stem height of 9.5 cm. The distance between measured points carries no claim about growth between visits.

## Read in Blood

```blood
let o = glide.observe_bytes(bytes, glide.RowPick { name: "now", key: "go" })
if o.ok() {
    let sentence = o.caption()
    let selected = o.table.row(o.pick.key)
}
```

Pass an empty `glide.RowPick {}` for the authored choice. Use `glide.observe(source, pick)` for already decoded UTF-8. Check `o.ok()` first. On failure read `o.errors` and keep the input unchanged. The library has no file, network or window capabilities.

| Result | How to trace it |
|---|---|
| `table` | Ordered columns, row keys, typed values and exact spans. Numbers are signed integer thousandths. |
| `pick` and `initial` | Current pick name and row key, plus the original key from the source. |
| `frames` | Coordinates in drawing units. Within one frame, identify an occurrence by `name` and `row`. The row field is empty for marks drawn just once. |
| `uses` | Read the row key, column name and byte span of each cell the mark or notice uses. |
| `words` | Each piece of the caption has a source span. Substitutions also identify the original table cell. |
| `notices` | Keep the listed keys available. `coincident` groups rows with equal numeric values on both axes. `rounded_overlap` flags distinct values that project to the same double-precision position. A display can also put nearby points in the same pixel. `outside_domain` and `outside_frame` explain omitted points. |

A span covers UTF-8 bytes from `start` up to, but excluding, `end`. Lines and byte columns start at one. A text cell's span includes the opening and closing quotes. Never reuse an offset against a different revision.

## Check the picture

| Change to the lock | Required result |
|---|---|
| Lower `wait` from 4 to 3.5 m | Water and boat move down 17 units, from 180 to 197. Only its dot moves down 18 units, from 46 to 64. |
| Move `wait` to 3.25 min and 2.75 m | Water and boat are at y = 222.5. Its dot is at (195.5, 91). The `go` dot stays at (290, 46). |
| Change `wait` to 5 min | Both `wait` and `go` share the dot location. Each still has its own gate reading. |
| Change `wait` to 6 min | The 0–5 min axis omits that point. The reading and row remain. Extend the domain to 6 min to draw the point again. |

See the [projection and identity tests](../pkg/glide/observations_tests.blood) and [limit cases](../pkg/glide/observations_limit_tests.blood). The plot tests whether the full circle fits before drawing it. A tangent circle is allowed. The reader never clamps a value to an axis or substitutes a neighbouring row.

## Limits

One table has 1–64 rows and 1–8 columns. A text cell allows 256 source bytes between the quotes. Use up to eight frames, one repeated-circle definition for the entire document and one final reading. Every row's expanded reading must fit within 4096 bytes. The [ordinary source limits](glide.md) also apply. Table cells and every expanded point count against the 1024-item budget, including omitted points.

This experiment is read-only. It has no interpolation, formulas, automatic inference of units, missing-value substitution, handles or persistent selection.
