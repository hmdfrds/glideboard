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
rain = text say "Rain {depth}" at (160,63) size 18 fill teal
marks = text "4 marks" at (160,99) size 14 fill ink
```

Quotes directly after `text` are literal and hold no braces. Put `say` before the quotes and they read values, with the same rules as the reading at the end of the file. If you forget `say`, the reader points at the brace and tells you.

- `{depth}` is the input or a calculation of the [model](models.md). `{view.depth}` is a cell of the [picked row](observations.md). `{{` and `}}` are braces.
- The number format, the units and the words “not recorded” are those of the reading. A missing cell never shows as zero.
- To show an input without its unit, write a calculation such as `let high = finish / 1 m` and use `{high}`. A cell always has the unit of its column.
- The count or the index of a part is not a value here.

Every row is checked, also the ones you did not pick. The text can have 256 bytes, the same as a typed label. An error names the row whose words are too long or blank. In a part that is never drawn, the names are checked, but not the length or a blank value.

A longer value can need more room than the one you see. The [placement check](inspect-composition.md#compare-the-printed-result) refuses a label that does not fit instead of cutting it off. That happens in `render` and in the viewer. `check` and `inspect` still accept the file. Try the longest value.

## Convert an old label with braces

Before this form existed, a plain label drew its braces as typed. The reader now refuses such a label instead of guessing. Write `say` and double every brace to get the same drawing.

| Old label | New label | Drawn |
|---|---|---|
| `text "{depth}"` | `text say "{{depth}}"` | {depth} |
| `text "{{x}}"` | `text say "{{{{x}}}}"` | {{x}} |

`glide` writes no file, so the original stays as it is. None of the 184 labels in this repository's trial files has a brace. The [atlas](../examples/atlas) can put a typed title into a label. It converts a title with braces by itself.

## What can still be wrong

The label and the reading show the same evaluated value. A shape follows it only if its own coordinates read it. A bar with typed coordinates stays where it is beside a label that changed. A number typed into a plain label can go stale, and `inspect` shows such a label without `words`.

## Follow it

In `glide inspect` a label that reads values has `words`, in the same form as the reading. Each word has its `span` in the source. A value also has a `term` with its declaration, or a `cell` with its key, column and place in the table. Look up the cell under `table` to tell a missing value from the typed words “not recorded”. `terms` on the mark still lists what moves the label. The output for typed labels did not change.

## Why this form

| Option | Result on the rain gauge | Decision |
|---|---|---|
| Warn about digits in a typed label | Flags “4 marks”, which is right, and links nothing. In the 24 trial files of this repository 80 of 184 labels have a digit | No |
| `text {depth}` | One value alone. “Rain 7 cm” needs a second label beside it | No |
| `text "Rain " {depth}` | Works. It is a second way to mix words and values beside the one of the reading | No |
| `text "Rain {depth}"`, all labels read braces | Works and is the shortest. An old label `{depth}` beside an input `depth` would show the value without a word | No |
| `text ("Rain {depth}")` | Works. Parentheses hold positions everywhere else, and they look optional | No |
| `say "Rain {depth}"` without `text` | Works. `say` would be a mark and could still be the name of a part | Close |
| A new first line | Every file would need a conversion, although no label in ours has a brace | No |
| `text say "Rain {depth}"`, braces refused without `say` | One word tells literal from read. It uses the reading's own parser, and no old label changes in silence | Yes |

What the refusal adds, on the same labels in a file with an input `depth`:

| Plain label | Braces drawn as typed | Braces refused |
|---|---|---|
| `text "Rain {depth}"`, `say` forgotten | Draws “Rain {depth}”. `check` reports nothing, and only a look at the picture shows it | Error at the brace, with the fix |
| `text "{depth}"`, meant as typed | Draws {depth} | Error at the brace. The conversion draws the same |
| `text "4 marks"` | Draws “4 marks” | The same |

The price is one edit for each old label that really wants a brace. The gain is that `check` finds a forgotten `say`, which matters most when a program writes the file.

Python marks such a string [with a letter before the quotes](https://peps.python.org/pep-0498/) and keeps the plain form literal. D2 decides by [the kind of quotes](https://d2lang.com/tour/vars): only single quotes keep a reference as typed. Here a plain string with a brace is an error, because it is either an old label or a forgotten `say`.

Nobody has yet compared how authors get on with `say`. Leaving it out is an error with a hint, so no wrong drawing follows. The first line still says `trial`. If one grammar replaces the three formats, that is the moment to let every quoted sentence read values and to drop `say`.

The older [graph](glide.md) and [observation](observations.md) formats have no labels to place. Their numbers come from the caption, and an observation plot has [numbers at the ends of its scales](plot-axes.md). They do not get this form. Reconsider if a drawing in one of them needs a note that neither can give.

The [label tests](../pkg/glide/label_values_tests.blood), the [report tests](../cmd/glide/label_output_tests.blood) and the [viewer test](../cmd/view/label_tests.blood) check these rules. The [sampling check](../tools/check_sampling.py) opens the rain gauge itself.
