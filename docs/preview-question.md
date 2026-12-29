# Try a nearby setting

Open [Sunbird](../examples/composition/kite.glide) in the [viewer](viewer.md) and choose **Change**. At the park, the kite can be anywhere from 38 to 45 metres high. With the ribbon at 42 m, some possible heights reach it. Two settings change that answer in just four steps.

```mermaid
flowchart LR
 C["Start · 42 m, some"] -->|"Try 38 m"| A["38 m · all"]
 C -->|"Try 46 m"| B["46 m · none"]
 A -->|"Escape"| C
 B -->|"Escape"| C
```

For **Change**, either choice takes four steps. Try one and press Escape to return to the start.

1. Select **Try 46 m**. Read **Start** and **Preview** together. The red marker moves right and the caption gives the new ribbon height. No possible height at the park reaches 46 m.
2. Choose **Return to 42 m** or press Escape once. The viewer restores your starting setting, keeps the record and question, and offers both choices again. Select **Try 38 m** to see every possible height qualify, then return.
3. Choose **All**. Only **Try 38 m** remains. Choose **None** for **Try 46 m** alone. At 47 m none qualify either, but that takes five steps.
4. Select **yard** and choose **None** again. The upper bound is 46 m, so a kite at exactly that height still reaches a 46 m ribbon. This time the nearest answer is **47 m**.

In the dark preview at 46 m, **Start** still reads 42 m. **Return** restores that setting.

[Print the complete grid](compare-settings.md) to compare the viewer with every setting, including the ones that are farther away.

## Move between the controls

Use Tab or Shift+Tab to reach a button and Enter or Space to choose it. Page Down and Page Up scroll the reading and drawing. During a preview, the **Try** buttons give way to **Return**. Returning puts keyboard focus back on the chosen goal. If the row or answer changes while a comparison button is held, release it and press again. The earlier press cannot choose for the new row or answer.

### Why the choices come first

A long reading can push buttons below a short window. Keep **Try** and **Return** above the explanation, close to the question. At 320 × 320 both tied choices fit, even when long numbers stack the buttons. The value beside the picture follows the preview. The controls at the top still adjust the start.

If you page down and focus a record while the search runs, the answer can move it below the window. The viewer measures the record again and scrolls just enough to keep it in reach. The same check keeps the record in view if you shorten the window. Enter still selects that record. When **Try** buttons switch between a stack and a row, keyboard focus stays on the same setting. If a button was in view before the switch, the viewer scrolls just enough to show it again. After a resize, start any pointer press again. If a comparison is complete, switching away from the window leaves the scroll position alone.

Returning to the start discards a page key that was waiting in the preview. A new page key works immediately.

The viewer shows **Stop** before checking the first candidate. Even an immediate failure leaves focus on the question you chose. The [focus tests](../cmd/view/question_focus_tests.blood) cover timing and scrolling. The [keyboard test](../cmd/view/question_tests.blood) checks both choices and **Return**. The design follows [W3C guidance on visible focus](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html).

When a button goes away, focus needs a destination. Compare dropping **Try** without restoring focus with returning it to the chosen goal. At 320 points the first approach can leave the next Tab press at the start of the window. We keep a named destination, following [keyboard focus guidance](https://www.w3.org/WAI/ARIA/apg/practices/keyboard-interface/). A [status message](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html) reports the outcome separately. These are design checks. A person using a screen reader still needs to test the announcement.

The [model controls](viewer.md#step-through-a-model) adjust **Start**. For example, while previewing 38 m from 42 m, **More** or **+** moves the start to 43 m. Changing the input or record clears both the preview and the question. Ask again from the new start.

| When you press Escape | What happens |
|---|---|
| The comparison is running | The search stops. The **Stop** button names the current question and also stops it. |
| A preview is open | You return to the setting you had before the preview. |
| A comparison result or its error is visible | The viewer dismisses it and keeps your record and starting value. |
| No comparison is active | The viewer resets both the record and the input to the file defaults. |

## Open a particular question

```sh
glideview examples/composition/kite.glide --question coverage change
glideview examples/composition/kite.glide --question coverage change --try 46 --theme dark
glideview examples/composition/kite.glide --sample ribbon 45 --question coverage all --try 38
glideview examples/composition/kite.glide --pick view fog
```

The third command starts at **45 m**. The preview is seven steps away at 38 m. Return restores 45 m even though the file says 42 m.

Use `--question NAME GOAL` in `glideview`. Take `NAME` from `classification.name` in `glide inspect` and choose [`change`, `all` or `none`](classification.md#compare-settings). Supply `--try VALUE` without a unit. It requires a question and accepts only a nearest setting for that record, start and goal. At the park from 42 m, `--question coverage none --try 47` is refused.

To read the second example as text, ask `glide inspect` for the full grid with `--compare NAME GOAL`, then inspect the previewed value. Omit `--text` for JSON and read `comparison.nearest` from the first result. The viewer's separate `--compare` switch belongs to the scene reader.

```sh
glide inspect examples/composition/kite.glide --compare coverage change --text
glide inspect examples/composition/kite.glide --sample ribbon 46 --text
```

The viewer keeps the original request separate from button events. **Return** reuses the completed answer. A delayed press from the previous set of **Try** buttons has no effect. The viewer checks the original drawing once for each displayed pair of choices and heading. It checks again on an action. The [printed table](compare-settings.md) and the heading use the same wording for ties, a zero-step answer and a complete search with no match. A previously shown label cannot authorize another action.

The viewer leaves the file unchanged and reads a snapshot. Reopen after editing the file.

## When there is no suggestion

An interactive search advances at most one grid setting per event-loop turn. Resizing the window or switching away can interrupt the search. Choose the goal again to restart. A startup question finishes before the window opens.

- A complete search with no match shows **No setting matches** and keeps the starting drawing.
- At **fog** the low endpoint is missing. You can open the record and read the known bound. Asking for a nearest setting fails.
- Exceeding the [comparison limits](classification.md#use-the-blood-library) or failing at any setting, even the last, withholds every suggestion. A requested startup question must succeed before the viewer can capture a PNG. A capture covers the visible area, which can omit content below the window.

[Simulated input](../cmd/view/question_tests.blood) checks focus, interruption, changing questions and returning to the starting value. The [native image checks](../tools/check_question_view.py) compare the marker with the [command's table](compare-settings.md). Physical keyboard, pointer and assistive technology checks remain open in [#25](https://github.com/hmdfrds/glideboard/issues/25).
