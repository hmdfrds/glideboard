# What can one picture explain?

**Glideboard would let someone describe a subject once, draw it in their own style and let the reader change it to see what follows.** The same facts can supply the words, a chart, a printed page and an accessible reading.

[Proposed syntax](language.md) · [Light and dark](appearance.md) · [Blood design](architecture.md) · [Trials](evidence.md) · [Delivery plan](plan.md)

This is a design for [#3](https://github.com/hmdfrds/glideboard/issues/3). Firda chose Blood and invited the council to invent examples across fields. The subjects here are fictional. The first four illustrations and the light and dark comparison show the intended result. The sheet of sixteen woven samples comes from a native Blood drawing experiment. The [implemented subset](../glide.md) now has a [native viewer and exports](../visual-checks.md). The [existing board](../board.md) has a separate reader and view. The remaining notation is a proposal.

**Review result.** After [four council rounds](council.md), [five independent panels](review.md#final-review-after-round-4) approved a small Blood prototype. The first engineering test is [the edit shown below](#4--which-line-changes-when-i-drag). The [plan](plan.md) keeps real saves and release behind separate tests.

## A few words should be enough

```text
glide 1
seed -> sprout -> tree
```

Give this a sensible layout and type by default. Now let a teacher replace the word *sprout* with an illustration, grow it from a reading and print yesterday and today side by side. The author should be able to go all that way in the same document.

## 1 · Why is the boat waiting?

![Lock at minute 4. The chamber and upper canal both read 4 m. Both gates are shut. Four separate observations appear beside the drawing.](pictures/lock.svg)

Pick either of the two high points. At minute 4 the upper gate is shut. At minute 5 it is open. Height alone cannot tell you which moment you picked.

Here is the important part of the proposed source. The first word on each row is its permanent name.

```text
rows lock(time, level, gates) {
  enter  0 min  1 m  "Lower open"
  shut   1 min  1 m  "Both shut"
  wait   4 min  4 m  "Both shut"
  go     5 min  4 m  "Upper open"
}
pick now from lock at wait
say "At {now.time} the chamber reads {now.level}. Gates — {now.gates}."
```

**Try changing one fact.** Edit the `wait` reading to 3.5 m. The boat lowers, only the third dot moves, and the statement about equal readings must disappear. A reader can ask *why* by picking the waterline. The view should point to `lock.wait.level`, show the scale, and highlight every other place that reading appears. The [worked example](language.md#observations) describes the link.

## 2 · Why do equal turns move the piston different distances?

![The same crank turns from zero to 90 to 180 degrees. The slider moves from position 8 to 4 to 2.](pictures/crank.svg)

Move the angle by two equal amounts. The piston travels four units, then two. A straight slide between the end pictures puts it at 5 halfway through and stretches the rod. **Move the angle and draw again.** The same idea lets a maker try a fold, a choreographer vary a spacing or a teacher demonstrate a shadow. A paper explanation can show the decisive positions.

## 3 · What if this is simply art?

![Three Night Garden posters use six, ten and sixteen copies of one curved petal in three colour palettes.](pictures/garden.svg)

A printmaker designs one petal and repeats it. The count controls rotation and width. Change one curve for the whole series or change only the ink of the last print. Type, spacing, layers and precise curves belong to the language. A piece can be complete without a data table or an interaction.

## 4 · Which line changes when I drag?

![A later reading changes from five to two to four. A second writer changes west from one to three. The base east reading remains two.](pictures/edit.svg)

This is the **first engineering test**. In `later`, set east to 2, the same as the base, and reopen. Set it to 4 while another writer sets west to 3. The editor must still know which east you meant. It must preserve the other writer's change or show a conflict before saving. The names under the drawings show the owners of the values.

## 5 · Can each thread go over and under?

![Sixteen two-by-two weaves from a native Blood drawing experiment. The two central checkerboard patterns make each strip pass over one neighbour and under the next.](pictures/weave.png)

Follow the top blue strip in the third sample of the second row. It passes under the first orange strip and over the second. The other blue strip does the reverse. A single stacking order for four whole ribbons makes this impossible. **Let each crossing have its own answer.** That idea also works for a knot, a map of overpasses or a cutaway illustration.

This page of sixteen patterns came from a small [Blood experiment](evidence.md#a-woven-page-drawn-by-blood) using ordinary strokes. We compared every pair that differs at just one crossing. All 64 directed comparisons changed only the intended area. The authoring and interaction proposals still need trials.

### Which colours should follow the reader?

![The same fixed fabric beside an explanation that changes ink on light and dark pages. The gaps make the crossing order visible without colour.](pictures/appearance.svg)

Choose **Auto**, **Light** or **Dark**. Auto follows the host. Leave the colours out of a simple diagram entirely. Use names like `ink` and `teal` where the picture should adapt. Keep the precise yarn colours on a fixed sheet because they are part of the subject. The illustration above shows the idea. The [palette study](appearance.md) shows how changing one line would flip a single crossing in both views.

## 6 · What if the story is disputed?

Two people arrive back at the same quay. They disagree about taking the ferry out. Only one describes returning. Keep the selected question when switching speakers and show each account with its source. A denial is different from silence. The [journey sketch](language.md#two-accounts-of-the-same-journey) uses the same selection method as the lock.

## Where to take it

| First | Next | Longer experiments |
|---|---|---|
| One shared input, local drawing, sentence, temporary exploration and exact edit. Preserve old diagrams. | Named observations, reusable drawings, anchors, custom styles and side-by-side stills. Retain keyboard access and text equivalents. | Driven mechanisms, ranges, responsive print designs and stories where the reader can test an assumption. |
| Test with both gauges. | Test with the lock, prints and an illustrated field guide. | Try a folding concert poster, dye reaching a seam and rival accounts of a journey. |

**What is the smallest change that would alter this answer?** At noon a kite was between 42 and 46 m high. Every possible height reaches a ribbon at 42 m. Raising it to 43 m changes the answer to “some”. At a height of 42 m the kite would fall short. A reader could pin the original, ask for the nearest different result and see the two answers side by side. Mark the new setting as hypothetical. Try the [two questions on one slider](language.md#what-would-change-this-answer). The [Blood model](evidence.md#after-round-2) checks a finite list of settings. Whether this helps a reader needs a trial.

**What waits.** Start with connected diagrams, measured drawings and linked captions. Leave a full presentation editor, a 3D renderer, live data services and general equation solving outside the first trials. A projected view or a table of observations can still illustrate those subjects. A more powerful tool should earn its place with an example that resists the simple approach.

A lock, flower, family tree or source-code map should be an author's composition. Adding a subject should not require another built-in chart type. A finished product still needs evidence of usability, accuracy, accessibility, safe saves and speed.

[Why these choices](council.md) · [Review and recovery record](review.md) · [Independent checks](checks.md) · [Existing systems and constraints](starting-point.md) · [Experiments in Blood](experiments.md) · [Four computing drawings](lesson-drawings.md) · [Transfer rules](../../HANDOFF.md)
