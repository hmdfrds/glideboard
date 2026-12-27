# Use one condition for a picture and its reading

The [lock register](../examples/composition/lock-report.glide) asks whether the gate changed from shut to open at a later time with the same level. A seal and the last sentence use the same test. The selected inspection row can change while the two records being compared stay fixed.

![The lock log. A seal in the left socket means that every required comparison passed. Both measurements have their own cell.](design/pictures/lock-yes.png)

[Inspect the wait record on a narrow screen](design/pictures/lock-at-wait.png)

## Name the evidence

Put `test` after the optional table and calculations, before swatches and parts. This excerpt refers to two named keys in the table.

```text
test held = canal.wait.time < canal.go.time and canal.wait.level == canal.go.level and canal.wait.gate == "shut" and canal.go.gate == "open"
```

- Name up to 32 tests. Each compares up to eight pairs joined with `and`. Use one physical line per test.
- Write `canal.wait.level` for a specific cell or `visit.level` for the selected record. Row order does not change a reference by key. The declared `drive` supplies an exact input. Each comparison needs an observed cell or the input. You can also give an exact literal, including its unit.
- Compare like numeric units with `==`, `!=`, `<`, `<=`, `>` or `>=`. A plain number has no unit. A rounded calculation cannot decide a branch.
- For text, use [declared choices](missing.md) with `==` or `!=`. A literal must be an exact choice. Two choice columns must allow the same set. A typo is an error even on an unselected row.

| What the records establish | Result | Drawing and reading |
|---|---|---|
| All required comparisons pass | `yes` | Use `then`. |
| All operands are available and at least one comparison fails | `no` | Use `else`. |
| Any required operand is missing, even with another failed comparison | `missing` | Withhold the choice and identify the missing evidence. |

Each test checks only its written comparisons. Authors are responsible for what the words and symbols imply. Equal levels at two visits cannot establish what happened between visits.

## Keep one place in the drawing

The sockets are ordinary calls with permanent anchors. Put the conditional call directly in the frame.

```text
answer = if held then seal(teal) at left.centre else seal(coral) at right.centre
```

Use the same local part and one occurrence name. Arguments and transforms may change. `else omit` leaves the position empty on a negative answer. The reader checks both alternatives and charges the larger expansion. Put repeats inside the part. Do not attach a later mark to a conditional anchor. A branch may be absent.

End the document with one main `say` and, if needed, one extra sentence per named test. This pair of sentences comes from the register.

```text
say "Selected visit — {visit.time}, {visit.level}, gate {visit.gate}. From wait to go, does the gate open later at the same level?"
say if held then "Yes. The level matches and the gate changes from shut to open." else "No. The two entries do not show that change."
```

The combined reading fits in 4,096 UTF-8 bytes. Allow one separating space per pair and reserve the largest of its two sentences and missing-evidence notice. Both sentences must fit after substitution, even when the shorter one is selected.

The main reading remains available if evidence is missing. In a copy, replace the first `4` after `wait` with `6` to reverse the times. Then replace the next `4` in that same record with `_`. Compare the three outcomes. A missing level leaves both sockets empty and the explanation names `held`.

## Inspect and compare

```sh
glide schema
glide inspect examples/composition/lock-report.glide --pick visit go --at 1 answer
glide inspect examples/composition/lock-report.glide --text
glide render examples/composition/lock-report.glide --width 320 --theme light
glideview examples/composition/lock-report.glide --pick visit wait
```

Use the [trial command contract](inspect-composition.md#read-the-contract). Follow `decision.name` on a word or frame branch to `decisions`. Each comparison gives its own result, operator and two operands with original source ranges. A reference to a cell also gives its key and column. Follow the input declaration separately from the use of its name.

The `branches` list keeps the occurrence path and the number of preceding marks in `before`. When `drawn` is false the path can still explain the decision. For `else omit`, `chosen` covers the written `omit`. For a missing operand, `chosen` is null. Neither case exposes a child mark or anchor. Reinspect after changing the source, selection or input.

## Test a second explanation

![The selected crossing is northeast. Its weft lies on top and the neighbouring gaps stay open.](design/pictures/woven-north.png)

[The crossing register](../examples/composition/crossings.glide) records whether warp or weft runs over each crossing. Compare the [southeast reading](design/pictures/woven-south.png). Selecting another key changes the focus of the explanation. Changing a cell in the source changes one actual crossing. The part keeps the same path in the paint order.

The [evidence checks](../tools/check_conditions.py) challenge the lock comparison, including reorder, removal of a referenced key and combined changes. The [native comparisons](../tools/check_branches_view.py) check underpasses against the [hand-written weave](weave.md) and the three states of the lock register. The same evidence cannot establish that every reader understands the explanation.
