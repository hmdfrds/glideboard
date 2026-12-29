# Use one condition for a picture and its reading

In the [lock register](../examples/composition/lock-report.glide), did the gate open later at the same water level? One test controls the seal and the final sentence. It compares `wait` with `go` whichever visit you select.

![The lock log. A seal in the left socket means that every required comparison passed. Both measurements have their own cell.](design/pictures/lock-yes.png)

[Inspect the wait record on a narrow screen](design/pictures/lock-at-wait.png)

A comparison against one known value has one truth value. For an interval such as 38 to 45 metres, [compare every permitted setting](classification.md) to distinguish what can happen from what must happen.

## Name the evidence

In `glide trial 1`, put `test` after any table and calculations, before swatches and parts.

```text
test held = canal.wait.time < canal.go.time and canal.wait.level == canal.go.level and canal.wait.gate == "shut" and canal.go.gate == "open"
```

- Write up to 32 tests, each on one line. Join up to eight comparisons with `and`.
- Use `canal.wait.level` for a fixed key or `visit.level` for the selected row. Keys survive reordering. Each comparison needs a cell or a declared `drive` input. The other side can be an exact literal.
- Compare numbers in the same unit with `==`, `!=`, `<`, `<=`, `>` or `>=`. Plain numbers have no unit. Rounded calculations cannot decide a branch.
- Compare [declared choices](missing.md) with `==` or `!=`. A literal must match a choice exactly. Two choice columns must allow the same set.

| What the records establish | Result | Drawing and reading |
|---|---|---|
| All required comparisons pass | `yes` | Use `then`. |
| All operands are available and at least one comparison fails | `no` | Use `else`. |
| Any required operand is missing, even with another failed comparison | `missing` | Withhold the choice and identify the missing evidence. |

Equal levels at two visits cannot establish what happened between visits.

## Keep one place in the drawing

The sockets are ordinary calls with permanent anchors. Put the conditional call directly in the frame.

```text
answer = if held then seal(teal) at left.centre else seal(coral) at right.centre
```

Keep one occurrence name and the same local part. Arguments and transforms may change. Use `else omit` to leave the position empty on a negative answer. The reader checks both alternatives and reserves the larger expansion. Put repeats inside the part. Use permanent anchors for later marks.

End with one main `say` and at most one `say if` per test.

```text
say "Selected visit — {visit.time}, {visit.level}, gate {visit.gate}. From wait to go, does the gate open later at the same level?"
say if held then "Yes. The level matches and the gate changes from shut to open." else "No. The two entries do not show that change."
```

## Check what each row can say

For every selectable row, the reader checks the main `say` and **both** alternatives separately after substitution. Even a missing operand cannot hide a blank answer. For the selected row, `words` and `caption` include only the main reading, chosen sentences and missing-evidence notices.

In an optional text field, `_` means missing and reads as “not recorded”. A recorded `""` contributes zero characters. For a pick named `p` with an empty note, `"{p.note}"` fails even in an unused `else`. With `"Note {p.note}"`, the sentence passes and the empty field keeps its source link when shown.

Each resolved sentence, label and `oneof` choice needs a character outside Unicode `White_Space`. Nonbreaking and ideographic spaces alone fail. Some controls cause an earlier syntax error. A zero-width space (U+200B) passes, so check visibility separately. See [how the reader checks words](design/reading-checks.md).

Each written sentence allows 2,048 UTF-8 bytes between its quotes. The combined reading allows 4,096 bytes. Reserve one space plus the longest of the two resolved answers and the missing-evidence notice per pair. A drawing-only test with missing evidence also needs room for its notice.

In a copy of the register, change the first `4` after `wait` to `6` to reverse the times. Then replace the next `4` in that row with `_`. The seal moves from left to right, then disappears. The main reading remains and the notice names `held`.

## Inspect and compare

```sh
glide schema
glide inspect examples/composition/lock-report.glide --pick visit go --at 1 answer
glide inspect examples/composition/lock-report.glide --text
glide render examples/composition/lock-report.glide --width 320 --theme light
glideview examples/composition/lock-report.glide --pick visit wait
```

For `empty_caption`, the diagnostic `span` includes both quotes. The message names the test and alternative when applicable, plus the row key for a field. On the original UTF-8 bytes, count from zero and stop before `end`. The line and byte column shown by `--text` start at one.

On success, follow the [trial command contract](inspect-composition.md#read-the-contract).

1. Join `words[].text` in order to reproduce `caption`. For a field, `span` locates the placeholder and `cell.span` locates its table value. Look up the cell by key and column. Its `kind` distinguishes a missing value from the literal text “not recorded”.
2. Follow `decision.name` on a word or frame branch to `decisions`. Check each comparison's operands, operator, result and source ranges. Trace the input declaration separately from its use.
3. In `branches`, `before` counts preceding marks. When `drawn` is false, the path remains. `decision.chosen` covers an explicit `omit` or is null for missing evidence. Neither exposes a child mark or anchor.

You can check operand types and results in a detached decision. To verify source spelling, the selected key and declared choices, rebuild from the current bytes with the intended selection and input.

## Test a second explanation

![The selected crossing is northeast. Its weft lies on top and the neighbouring gaps stay open.](design/pictures/woven-north.png)

[The crossing register](../examples/composition/crossings.glide) records whether warp or weft runs on top. Compare the [southeast reading](design/pictures/woven-south.png). Selecting another key moves the focus. Changing a cell alters one crossing while preserving its path and paint order.

The [evidence checks](../tools/check_conditions.py) cover reordering, deleted keys and blank answers. The [native comparisons](../tools/check_branches_view.py) check the three lock states and compare underpasses with the [hand-written weave](weave.md).

In [two accounts of a journey](accounts.md), both speakers deny taking a ferry at some point. Only one reports walking. Keep the question fixed and check which quotation supports the dotted trail.
