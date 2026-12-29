# How far would the ribbon have to move?

The Blood library evaluates each setting. Use the [command and print guide](compare-settings.md) to ask a question and see all the answers. The [viewer controls](preview-question.md) are a separate step.

A kite is somewhere between 38 and 45 metres above a park. A ribbon marks 42 metres. Could the kite be at or above the ribbon? Yes. Must it be? No.

[Open the Sunbird drawing](../examples/composition/kite.glide). The kite is an emblem. Only the ribbon moves on the marked scale. These fictional measurements illustrate a finite question.

```glide
rows sky(low m?, high m?) {
  park 38 45
  yard 38 46
  fog _ 45
}
pick view from sky at park
drive ribbon = 42 m in 38..47 m step 1 m
classify coverage = view.low .. view.high >= ribbon
```

This fragment follows `glide trial 1`. Give the drawing at most one `classify` line after the [drive and its calculations](models.md), before any [tests](conditions.md), swatches or parts. Choose a distinct name. The two ends can be numeric literals, cells of the selected record, or fixed cells such as `sky.park.low`. Give each end the unit of the drive. For example, use `38 m .. 45 m` for two literal heights. The drive declaration accepts `38..45 m`. In a classification that would leave the low end unitless. Keep the drive on the right. Each end stays fixed throughout a comparison.

## Read one answer

The interval includes both ends. Ask which possible heights satisfy `>=` at this setting. A complete interval yields `all`, `some` (at least one but fewer than all) or `none`. With an absent endpoint the result is `missing`. A reversed interval is an error, even in another row.

At 46 m the marker stays in the same place across three records. No possible height at the park qualifies. Some heights at the yard qualify, including exactly 46 m. For fog, one endpoint is absent. The result is `missing` even though the high end is 45 m. The drawing’s caption lists the bounds and ribbon setting. Use `class_reading` for the computed class and `compare` for the nearest settings.

The other operators are `>`, `<`, `<=`, `==` and `!=`. At the park both endpoints differ from 42, but the interval includes 42. The result for `!=` is therefore `some`. No frequency or probability follows from this comparison.

## Compare settings

A goal applies to the same classification throughout the search. `change` asks for any different class. `all` asks for a guarantee. `none` asks for a setting where no possible value qualifies. Count distance in steps of the declared grid. An already satisfied guarantee has distance zero. A change must alter the class.

For the park at 42 m, the complete independent table reads as follows.

| Ribbon in m | Coverage | Distance | Change | All | None |
|---:|---|---:|---|---|---|
| 38 | all | 4 | yes | yes | |
| 39 | some | 3 | | | |
| 40 | some | 2 | | | |
| 41 | some | 1 | | | |
| 42 | some | 0 | | | |
| 43 | some | 1 | | | |
| 44 | some | 2 | | | |
| 45 | some | 3 | | | |
| 46 | none | 4 | yes | | yes |
| 47 | none | 5 | yes | | yes |

A “yes” in the table means that setting meets the goal. For example 47 meets two goals but is five steps from 42. Both 38 and 46 are nearest changes. Only 38 guarantees coverage. With the ribbon at 45, a change takes one step and a guarantee takes seven. With the same starting value of 42 at the yard, 46 is still `some`. Only 38 remains nearest. If the yard bounds were 37 to 47, the answer would be `some` everywhere on this grid. A complete comparison of ten settings would rule out a change. In fog the missing low end stops the search before the first setting. Nothing has been ruled out.

## Why the whole interval matters

For `38 .. 45` and a ribbon at 42, checking the two ends alone would call equality impossible and inequality guaranteed. The interior value 42 disproves both claims. Following the [certain and possible comparisons in Boost.Interval](https://www.boost.org/doc/libs/1_84_0/libs/numeric/interval/doc/comparisons.htm), ask whether every value qualifies and whether at least one does. These two answers determine `all`, `some` and `none`. A missing measurement gives neither answer. It cannot stand for an unbounded end.

The [interval tests](../pkg/glide/classify_tests.blood) compare each operator against individual values. A threshold can be below a singleton, equal to it or above it. For two distinct ends, it can also coincide with either end or fall in between. Those eight positions across six operators give 48 cases.

## Keep written evidence through repetition

A part may turn by `360*i/000000004.000` at every step. Each pose parses its own source. Within a pose the parser stores the denominator as an exact number and keeps its byte span. Resolving a parameter or a field still needs the current scope. Retaining the written digits as the value would repeat decimal parsing on each copy. Normalising them to a shorter string would still require parsing that string again. A numeric argument and a cell containing the same number keep different sources.

## Use the Blood library

```blood
let request = glide.Question {
    name: "coverage", goal: .Change, generation: 1
    pick: glide.RowPick { name: "view", key: "park" }
    setting: .Some(glide.Setting { name: "ribbon", value: 42000 })
}
let result = glide.compare(source, request)
```

The exact input is in thousandths. Use `glide.compose` or `glide.sample` to obtain a `Composition`. Call `picture.classification()` for a copy of its evaluated statement without a search. A picture with no statement returns `.None`. A statement with a missing operand has an explicit `.Missing` result. Each operand carries a value and a byte span, along with any referenced cell or drive. Read `high.span` from the same UTF-8 bytes for `view.high` and `high.cell.span` for the numeric spelling, `45` in the park row. After changing the source, find `park` by key again and read the new spans. Use `classification.consistent(picture)` to check the statement, selection, input grid and operands. Before using spans with source bytes, call `classification.from_source(picture, source)`. Two consistent snapshots can belong to an earlier document. Evaluate a changed drawing afresh. The answer to `compare` is one of two variants.

- On `.Complete(answer)`, call `answer.read(source, request)` with the current source and active question. A mismatch returns `.None`. On success the returned `AnswerTable` is a copy of the request, selected row, grid, current classification, candidate rows in ascending order and every equally nearest value. Only a complete scan may return an empty `nearest` with no `distance`.
- `.Incomplete(problem)` gives the reason and count checked. A failed drawing may also identify its setting, unit and source diagnostics. Do not show a suggested value for any incomplete result.

Use `glide.GridSearch.start` for an interruptible comparison. Call `advance` with the current source and request. A true return asks for another turn. Call `finish` with the current pair before displaying anything. To stop early, call `cancel`. A premature finish is terminal. Assign a fresh, nonzero `generation` whenever the document, selection, setting or question changes, even if a later action restores the earlier values. Drop the old preview and announcements at the same time. Keep the live request separately. Passing the original request back cannot tell you that another question has replaced it. Read once for each output or decision. Changes to a local copy never update the completed answer. When pairing the answer with an existing drawing, use `answer.for_picture(source, request, picture)`. This checks the original selection, model grid, temporary setting and classification as well. A temporary preview needs its own drawing.

For controls that show choices next to a heading, use `answer.presentation(source, request, picture)`. Unpack the table and heading from the same checked pair. Keep neither for a later action. A click can arrive after the question or the document changes. Check the request again before showing the chosen preview.

A changed formula can give the same picture and reading at 42 m yet fail at 47 m. Matching the classification and current input alone would attach a complete table to the wrong picture. A classified composition keeps its statement with the original source, table, initial and selected keys, resolved caption and evaluated sample. This lets `for_picture` reject even an equal-length substitution without evaluating the drawing again. The extra copy includes the source bytes and bounded data for one reading. Changing a calculated value or one of its references invalidates that reading. Two formulas may give identical terms at the selected angle. The original source still has to match. Pass an unmodified composition from `sample`. This check covers the classification. It cannot certify manual changes to drawn shapes.

### Library construction

The new private field changes how other packages use `glide.Composition` in Blood 0.0.25. Obtain a picture from `compose` or `sample`. Use `Option<glide.Composition>` for a slot with no picture yet. Construction with `glide.Composition {}`, struct updates with `..picture` and destructuring with `let glide.Composition { frames, .. } = picture` now fail the compiler’s privacy check. Read public fields directly, for example `picture.frames.len()`.

The private record keeps the source and classification together. If a caller could replace both, a complete answer from one source could appear to belong to another.

The optional `budget` on `compare` counts grid positions after validation. Even with zero budget, the starting picture must be evaluated. When the loop reaches that setting it reuses the initial picture. A budget below the number of settings cannot produce an answer.

The search checks each pose, including the last one. A failure invalidates earlier matches. Allow at most 64 settings, 128 combinations of settings and records (count a drawing without a table as one record) and 2 MiB for the source byte count multiplied by the number of settings. The byte limit counts the source processed across poses. It does not measure memory use. These limits are tighter than the limit for choosing [one model value](models.md). The result covers only the permitted settings of this written model.

[Classification tests](../pkg/glide/classify_tests.blood) and [search tests](../pkg/glide/question_tests.blood) exercise the endpoints, a singleton, tied answers, negative fractional values, an impossible pose, changes to a request and interruption.
