# Record a gap in a table

In the [tide pool guide](../examples/composition/field-guide.glide), the noon record gives six arms and a bed of kelp. The author did not record the diameter. The drawing uses a count for its rays and makes no claim about scale.

![A six-armed sea star in the tide pool guide. The noon entry identifies the gaps in its record.](design/pictures/star-noon.png)

[Five arms at dawn](design/pictures/star-dawn.png) · [Seven arms at dusk](design/pictures/star-dusk.png)

## Write the row

In [a composition](composition.md), replace an unknown observation with the single token `_`. Declare the column optional with a question mark. Every row still has one field for each column.

```text
rows pool(arms number, diameter cm?, ground oneof("Rock","Sand","Kelp")?, note text?) {
  dawn  5  17.5  "Rock"  "Under a ledge"
  noon  6  _     "Kelp"  _
  dusk  7  23    _       "Near the channel"
}
pick star from pool at noon
```

This is the table portion of the example. The `glide trial 1` header opts into the experiment. The separate `glide rows 1` format keeps its original grammar.

| Written value | Meaning | Inspection |
|---|---|---|
| `0` in `cm?` | The recorded length is zero. | `kind` is `number` and `value` is `"0"`. |
| `""` in `text?` | An empty string was recorded. | `kind` is `text` and `value` is `""`. |
| `"_"` in `text?` | The author wrote a literal underscore. | `kind` is `text` and `value` is `"_"`. |
| `_` in an optional column | No value was recorded. | `kind` is `missing` and `value` is JSON `null`. |
| No token | The row is incomplete. | The reader reports a missing cell. |

Use `oneof` for a closed set of two to eight distinct, nonblank quoted choices. The comparison uses the decoded string exactly, including case. `"kelp"` fails here. Put `?` after the closing parenthesis to allow a missing entry. Use `text` or `text?` for an unrestricted note.

A closed choice must contain at least one character outside Unicode whitespace. The reader preserves a space around a real word and matches it exactly.

The reader checks each row, including those outside the current selection. A repetition needs an actual count in every applicable row. A gap cannot create zero occurrences. Missing text is shown as “not recorded”. A quoted cell can also literally contain those words. Check the quoted fields or the machine reading to tell them apart.

## Read the result

```sh
glide schema
glide inspect examples/composition/field-guide.glide --pick star noon
glide inspect examples/composition/field-guide.glide --pick star dusk --text
glide render examples/composition/field-guide.glide --pick star dawn --width 320 --theme light
glideview examples/composition/field-guide.glide --pick star noon --theme dark
```

Follow the [command contract](inspect-composition.md#read-the-contract). The catalog entries under `trial` include `missing` and `max_choices`. An inspection keeps a column's `optional` flag, `type_span` and `choices` with the original byte ranges. A row preserves its key and cell order. A cell keeps its exact `spelling` and `span`, even for a gap. A measurement retains the column unit. A named reference on a word still points to the relevant row, column and source token.

The [library](../pkg/glide/choice_tests.blood) represents an absent observation with `CellValue.Missing`. Callers matching that enum need to handle the added case. The [command checks](../tools/check_choices.py) also use a cloth register, spelling errors in unselected rows and temporary model inputs. The [native checks](../tools/check_choices_view.py) locate each arm and the water between neighbours. [Simulated controls](../cmd/view/choice_tests.blood) check the visible and spoken fields before selection. A narrow summary keeps the missing field beside the known bound. A long text note can be omitted in the list. If the named measurements and gaps alone exceed 112 bytes, the summary flags missing fields and invites the reader to open the full reading. A real speech-device check remains open.
