# Show a value in a label

Raise the water from 4 to 7 cm. The gauge still has four marks. In the [rain gauge](../examples/composition/rain.glide) the water, its label and the reading follow one input. The count of marks is typed and stays.

```sh
glide inspect examples/composition/rain.glide --sample depth 7 --at 1 rain
glide render examples/composition/rain.glide --sample depth 7 --theme dark --width 448
```

```mermaid
flowchart LR
  D["depth · 7 cm"] --> W["Water at y = 42"]
  D --> L["Label · Rain 7 cm"]
  D --> R["Reading · The gauge holds 7 cm of rain."]
  T["Typed · 4 marks"] --> K["Stays 4 marks"]
```

One input reaches three places. The typed label has no input.

## Write it

```text
rain = text "Rain {depth}" at (160,63) size 18 fill teal
marks = text "4 marks" at (160,99) size 14 fill ink
```

A label reads values by the same rules as the reading at the end of the file.

- `{depth}` is the input or a calculation of the [model](models.md). `{view.depth}` is a cell of the [picked row](observations.md). `{{` and `}}` are braces.
- The number format, the units and the words “not recorded” are those of the reading. A missing cell never shows as zero.
- To show an input without its unit, write a calculation such as `let high = finish / 1 m` and use `{high}`. A cell takes the unit of its column. For a required measurement in metres, `let number = view.high / 1 m` lets you display just the number with `{number}`. [See a ruler that follows the measurement.](measured.md)
- The count or the index of a part is not a value here.
- A value is filled in once. If a cell holds the text `{depth}`, the label shows {depth}, also when an input has that name.

Every row is checked, also the ones you did not pick. The text can have 256 bytes. An error names the row whose words are too long or blank. That includes both alternatives of an `if`. In a part that no frame calls, the names are checked, but not the length or a blank value.

A longer value can need more room than the one you see. The [placement check](inspect-composition.md#compare-the-printed-result) refuses a label that does not fit instead of cutting it off. That happens in `render` and in the viewer. `check` and `inspect` still accept the file. Try the longest value.

## Show a brace

Double it. Labels drew single braces as typed before they could read values, so an older file needs this change:

| Before | Now | Drawn |
|---|---|---|
| `text "{depth}"` | `text "{{depth}}"` | {depth} |
| `text "{{x}}"` | `text "{{{{x}}}}"` | {{x}} |

An unchanged `{depth}` shows the value if there is one with this name. Otherwise the reader points at it. Before this change none of the 184 labels in this repository's trial files had a brace. The [atlas](../examples/atlas) doubles the braces of a typed title by itself.

## What can still be wrong

The label and the reading show the same evaluated value. A shape follows it only if its own coordinates read it. A bar with typed coordinates stays where it is beside a label that changed. A typed number can go stale, and `inspect` shows such a label without `words`.

## Follow it

In the JSON of `glide inspect` a label that reads values has `words`, in the same form as the reading. `--text` lists only its path, colour and line. Each word has its `span` in the source. A value also has a `term` with its declaration, or a `cell` with its key, column and place in the table. Look up the cell under `table` to tell a missing value from the typed words “not recorded”. `terms` on the mark still lists what moves the label. A label of typed words has no `words`.

## Why this form

| Option | Result on the rain gauge | Decision |
|---|---|---|
| Warn about digits in a typed label | Flags “4 marks”, which is right, and links nothing. Before this change 80 of the 184 labels in this repository's 24 trial files had a digit | No |
| `text {depth}` | One value alone. “Rain 7 cm” needs a second label beside it | No |
| `text "Rain " {depth}` | Works. It is a second way to mix words and values beside the one of the reading | No |
| `text ("Rain {depth}")` | Works. Parentheses hold positions everywhere else, and they look optional | No |
| `text say "Rain {depth}"`, braces refused without `say` | Works. It finds a forgotten `say`, a mistake that only this form makes possible | No |
| `text "Rain {depth}"` | The shortest. One rule for braces in every sentence of the file | Yes |

`say` came first, to keep an old `{depth}` from changing in silence. The project keeps no compatibility before a stable release ([#182](https://github.com/hmdfrds/glideboard/issues/182)), so that reason is gone. The same labels in a file with an input `depth`:

| Label | With `say` | One rule |
|---|---|---|
| `text "Rain {depth}"` | Error at the brace, with a hint | Rain 7 cm |
| `text "Rain {dept}"` | Error at the brace, with a hint | Error at `{dept}`, no such value |
| `text "{depth}"`, braces wanted | Error at the brace, with a hint | 7 cm. Write `{{depth}}` |
| `text "4 marks"` | 4 marks | 4 marks |

The price is the third row: an author who wants braces around the name of a real value sees the value instead, as in the reading.

Python marks a string that reads values [with a letter before the quotes](https://peps.python.org/pep-0498/), because its other strings must stay as they are. D2 reads values [in every string without single quotes](https://d2lang.com/tour/vars). This form is closer to D2.

The older [graph](glide.md) and [observation](observations.md) formats have no labels to place. Their numbers come from the caption, and an observation plot has [numbers at the ends of its scales](plot-axes.md). They do not get this form. Reconsider if a drawing in one of them needs a note that neither can give.

The [label tests](../pkg/glide/label_values_tests.blood), the [report tests](../cmd/glide/label_output_tests.blood) and the [viewer test](../cmd/view/label_tests.blood) check these rules. The [sampling check](../tools/check_sampling.py) opens the rain gauge itself.
