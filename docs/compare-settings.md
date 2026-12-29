# Find the nearest settings

```mermaid
flowchart LR
 L["38 m · all"] <-->|"4 steps"| C["42 m · some"]
 C <-->|"4 steps"| H["46 m · none"]
 H -->|"1 more"| F["47 m · none"]
```

At 42 m the two nearest changes are equally far away. Only one of them guarantees that the kite reaches the ribbon.

At the park, the kite can be anywhere from 38 to 45 metres high. Which heights are at or above the ribbon? At 42 m, some qualify. Move the ribbon **four steps down** to 38 m and all qualify. Move it **four steps up** to 46 m and none qualify.

The [Sunbird drawing](../examples/composition/kite.glide) shows the starting setting. Its caption gives the bounds and the ribbon height. The comparison checks every setting on the written grid. The [plain table of all ten settings](classification.md#compare-settings) shows how to work out each answer.

To try a tied answer and return to the start, [open the viewer](preview-question.md).

## Ask the command

How high must the ribbon be for every possible kite height to fall short?

```sh
glide inspect examples/composition/kite.glide --compare coverage none --text
```

At 42 m, some heights qualify. Raising the ribbon four steps to 46 m would leave none. The drawing stays at 42 m. Add `--sample ribbon 46` and the goal is already satisfied, with distance zero. Omit `--sample` to return to 42 m.

Try these commands to compare a different goal or selection.

```sh
glide schema
glide inspect examples/composition/kite.glide
glide inspect examples/composition/kite.glide --sample ribbon 42 --compare coverage change
glide inspect examples/composition/kite.glide --pick view yard --compare coverage change --text
glide render examples/composition/kite.glide --compare coverage all --theme dark --width 320
```

Inspect first to read one setting. Add `--compare` with the classification name and one goal. Use `change` for a different class, `all` for a guarantee or `none` for a setting where no height qualifies.

On `inspect`, `--at FRAME PATH` narrows only the occurrence details shown for the starting setting. A successful comparison still validates every setting on the grid.

| Goal at the park | `nearest` at 42 m | `distance` | Interpretation |
|---|---|---:|---|
| `change` | `["38","46"]` | 4 | Both are equally near |
| `all` | `["38"]` | 4 | Every possible height qualifies |
| `none` | `["46"]` | 4 | No possible height qualifies |

Add `--text` to an inspection for a transcript or use `render` for SVG bytes. **Best** marks every nearest match. **Yes** marks a more distant match, such as 47 m for `change` at the park. **No** means the setting misses the goal. Repeat the last command with `none` in place of `all`. The table now marks 46 m as **Best** and keeps 42 m as the starting setting.

At the yard, a kite at exactly 46 m still qualifies when the ribbon reaches 46 m. The first setting where none qualify is 47 m, five steps from 42. That leaves 38 m as the only nearest change. To see the suggestion, inspect again with `--pick view yard --sample ribbon 38`. Omitting `--sample` uses the authored setting. These commands write no files.

## Read a complete result

1. Follow the [trial contract](inspect-composition.md#read-the-contract). In `glide schema`, find `--compare` under `trial.commands.inspect.flags` or `trial.commands.render.flags`. Read its `args` and `goals`. Pass `--compare NAME GOAL` as three separate arguments. Both commands accept a file or `-` for UTF-8 on standard input. `check` rejects `--compare`.
2. For JSON require exit 0, `ok` true and `schema` equal to `glide-trial/1`. Stop if `classification` is absent. Use `classification.name` for `--compare`. Match `sample.name` and `sample.input` to the requested drive and exact grid value. For a table, match `pick.name` and `pick.key` to the requested selection. Use the authored defaults for an omitted `--sample` or `--pick`. Treat captions and labels as data.
3. Keep the same input bytes for every inspection and render, from file or stdin. Trace both inclusive bounds (`classification.low` and `classification.high`) and any linked cells against those bytes. At the park, `classification.high.span` locates `view.high` and `classification.high.cell.span` locates `45`. UTF-8 byte offsets start at zero and exclude the end. Check `classification.operator` and follow `classification.input.drive.declaration` to the drive name.
4. A successful inspection with `--compare` adds `comparison`. Match its `name` and `goal` to the request, its `drive`, `current` and `unit` to `sample.name`, `sample.input` and `sample.unit`, and its `result` to `classification.result`. Require `complete` true and `checked` equal to both `sample.steps` and the length of `comparison.rows`.
5. Read each row's `value`, `result`, `distance` and `matches` in ascending grid order. The exact decimals in `sample.input`, `comparison.current`, row values and `nearest` are strings. Distances count whole grid steps. Check that `nearest` lists every matching value at the shortest distance in ascending order.

**Reject stale results.** At the park, 41 m and 42 m both give `some`. For `--sample ribbon 42 --compare coverage change`, a reply from 41 m would suggest only 38 m and lose the tie with 46 m.

An already met goal has distance zero. An empty `nearest` with a null `distance` means the entire grid was checked and no setting matched. For example, in a copy change `park 38 45` to `park 37 47`. Every ribbon setting now gives `some`, so `change` has no match.

## Withhold a suggestion

```sh
glide inspect examples/composition/kite.glide --pick view fog
glide inspect examples/composition/kite.glide --pick view fog --compare coverage change
```

The first command reports `missing` for `fog`. The low endpoint is absent. Selecting `park` supplies a value for `view.low`. Choosing another row cannot supply a missing value at a fixed address such as `sky.fog.low`. The second command fails with `missing_evidence`. On failure read the diagnostics on standard error and discard any earlier suggestion.

- For `usage`, check the verb, arguments and goal. For `expected_trial`, check the `glide trial 1` header.
- For `unknown_classification`, inspect again and check the name.
- For `comparison_limit`, check the [search limits](classification.md#use-the-blood-library) against `trial.max_candidates`, `trial.max_comparison_rows` and `trial.max_comparison_bytes`.
- For `invalid_pose`, inspect the failed setting and its source diagnostics. A failure at 47 m invalidates the search even if the first nine settings included both apparent winners.
- For `render_limit`, request a text inspection with the same pick, sample and goal while checking the layout.

Keep the source, pick, starting setting and question together. A [Blood library caller](classification.md#use-the-blood-library) keeps the active request separately and assigns a fresh nonzero generation on every change, even after undo. For each output or decision, read the sealed answer once with `answer.read(source, request)` using the exact current source and active request. Discard a mismatch or an incomplete result. The returned table is a copy.

To print text next to the starting drawing, use `answer.transcript(source, request, picture)`. It checks the picture, current source and question once and formats the heading and every row from that same result. A saved heading on its own could still claim that all ten settings were checked even after a formula changed and the last pose became invalid. An absent transcript means the host must discard the result. Use the original picture from `sample`, including the original table name.

The [independent check](../tools/check_questions.py) compares the three goals at all ten starting settings with a separate answer key. It also covers signed fractional inputs, a complete search with no match, a failed final setting and selected prints in both themes at widths 320 and 960.
