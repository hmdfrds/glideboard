# Styling and fitting decisions

The [source index](https://github.com/hmdfrds/glideboard/issues/124#issuecomment-8123608251) lists 96 proposals. Match the two-digit ID here to the source and its review there. The ID identifies an idea. A link beginning with # identifies a Glideboard issue.

Use [the study](rulers.md) for the drawing, commands and evidence. A check here accepts only the stated test. The original tool, syntax and broader design have separate limits. The [print palette comparison](rulers.md#fixed-inks) sits outside the 96 entries.

- **Check or arithmetic** (9) links each retained control to [#124](https://github.com/hmdfrds/glideboard/issues/124) and the [executable comparison](../tools/check_rulers.py). Two arithmetic examples test only the calculation. The other checks use outputs of the compiled reader.
- **Open** (37) names the next measurement that could change the decision. Links to other issues show related work. These proposals stay here until the owners agree to take them on.
- **Defer** (50) gives the reason to wait and the condition for another look.

## Start with one common ruler

| ID and idea | Decision | Check or next step |
| --- | --- | --- |
| 11 · Shared label widths | Defer | One aligned plot needs no named group. Revisit when matching columns across plots drift with a single longer label. |
| 61 · Value outside a scale | Open | At 25 min, the 0–24 plot omits a point but retains the reading. Compare that result with an explicit off-scale symbol before choosing a policy. |
| 62 · Fixed category spacing | Defer | No category step is needed for the pair. Reopen if a fourth 24-point slot in 80 must report a 16-point deficit. |
| 85 · Distance per unit | [Check](../tools/rulers/bars.py) · [#124](https://github.com/hmdfrds/glideboard/issues/124) | Measure 90 and 60 page units for 18 and 12 min. Contrast the false tie with a truncated baseline that preserves order but loses the ratio. |
| 86 · Stacked comparisons | Open | [#113](https://github.com/hmdfrds/glideboard/issues/113) needs a constant scale when space runs out. Compare stacked and aligned layouts with the same keys and long labels, then measure added height. |
| 87 · Navigable explanation | Open | In a reader trial related to [#25](https://github.com/hmdfrds/glideboard/issues/25), try reaching the summary and each table header separately. A complete SVG description cannot demonstrate navigation. |

## Give layout a finite box

| ID and idea | Decision | Check or next step |
| --- | --- | --- |
| 01 · Shrinking with minima | Defer | One plot needs no shrink factors. Revisit if two shrinking items in 240 must honour a minimum of 180, leaving 60 for the other. |
| 02 · Shared proportional columns | Defer | No authored column weights in the trial. Revisit when a minimum visibly defeats a requested 1 to 2 split. |
| 03 · Panel queries | Defer | A single measured panel suffices. Revisit when two legends need different layouts at the same viewport width. |
| 12 · Weighted remainder | Defer | No weighted tracks. Reopen when a fixed legend leaves a remainder that authors confuse with the total width. |
| 13 · Label space across scenes | Open | For [#113](https://github.com/hmdfrds/glideboard/issues/113), try a long caption beside a short one. Compare fixed and measured label widths and inspect any change in units per minute. |
| 16 · Padded label background | Defer | There is one backing rule. Reopen if changing the covered padding alone moves a connector. |
| 18 · Outer and inner boxes | Open | [#108](https://github.com/hmdfrds/glideboard/issues/108) needs the requested box and the fitted rectangle at 400 × 236. Compare a centred square with a stretched one and trace both bounds. |
| 19 · Constraint ancestry | Defer | One frame has one enclosing limit. Reopen if removing a centring group changes a label bound without an explanation. |
| 23 · Equal legend columns | Open | Measure the longest name and its actual allocated width on either side of an odd-pixel split. Equal nominal shares do not prove fit. |
| 38 · Fit a label and its padding | Defer | Text metrics vary across hosts. Reopen on a task that needs an unconstrained label to size its parent consistently in both outputs. |
| 39 · Percentage basis | Defer | No percentage track is requested. Revisit if a fixed 50 plus two halves of 100 conceals a 50-unit overflow. |
| 40 · Equal remaining shares | Defer | A common ruler leaves extra space outside the plots. Revisit when panels need the remainder divided by a changing count. |
| 52 · Weighted gaps | Defer | The trial uses one gap. Revisit if two gaps must absorb 12 as 4 and 8 while both swatches keep their widths. |
| 57 · Numeric overflow | Open | Check a complete number at the last fitting width and one less. Compare wrapping or refusal against losing a leading digit. |
| 91 · Widths before wrapping | Open | Measure the same long caption under two break policies. A recorded width cannot show whether a cached line became stale. |
| 92 · Circular sizing | Defer | The host supplies definite bounds. Reopen if an automatic parent depends on a child sized as a fraction of that parent. |
| 93 · Deriving a dimension | Open | [#108](https://github.com/hmdfrds/glideboard/issues/108) covers aspect-preserving fit. Compare one unspecified dimension with two explicit dimensions before adding percentage annotations. |

## Keep paint ownership visible

| ID and idea | Decision | Check or next step |
| --- | --- | --- |
| 10 · Explicit override | Open | [#64](https://github.com/hmdfrds/glideboard/issues/64) proposes tracing a mark and its paint argument. Before adopting inheritance, compare the owners after a parent edit with and without an equal override. |
| 21 · Three station colours | Defer | Neither trip uses a marker with a letter and an adjacent name. Reopen when all three must stay legible together in both themes. |
| 22 · Local ink stack | Defer | Explicit arguments have lexical scope. Revisit when a nested override is needed and can leak onto the next label. |
| 24 · Inherited label width | Defer | Only paint is forwarded here. Reopen for a parent width change that must spare a locally sized inset. |
| 28 · Local palette scope | Defer | The examples have one palette. Reopen when moving a mark between groups must change its binding. |
| 31 · Removing an override | Open | Compare removing a local paint with explicitly restoring the parent argument. Require the original source owner as well as the colour. |
| 32 · Style boundaries | Defer | Groups do not carry implicit styles. Reopen when inserting an ordinary group changes a label’s appearance. |
| 33 · Theme alias chains | Defer | One forwarded paint already has a span. Reopen when several mode-dependent aliases hide the winning declaration. |
| 34 · Equal colour, distinct reference | [Check](../tools/rulers/ink.py) · [#124](https://github.com/hmdfrds/glideboard/issues/124) | Reuse one name, then supply an equal second swatch. Change the first declaration and trace which strokes change. |
| 35 · Several token sets | Defer | There is no ordered set of conflicting palettes. Reopen when swapping two sets should change both the paint and its source. |
| 36 · Theme roles and literal labels | Open | Check two readable labels in both themes with matching bounds. A stroke case alone cannot establish label paint or legibility. |
| 37 · Unknown paint | [Check](../tools/rulers/ink.py) · [#124](https://github.com/hmdfrds/glideboard/issues/124) | Change the outer argument to `rosy`. Expect `unknown_paint`, the precise argument span and empty output. |
| 43 · Qualified global colour | Defer | One namespace rejects ambiguity. Reopen when a local colour must coexist with a global one of the same name. |
| 55 · Independent label state | Open | Reverse a warning and a plain label. Compare each paint and backing with the original without relying on their drawing order. |
| 56 · Inherited, disabled or default | Defer | The command writes no style settings. Reopen when an editor must preserve all three states through save and reload. |
| 58 · Paint-only reuse | Defer | The examples already separate wording and ink. Revisit if reordering reusable paint styles changes the reading. |

## Measure what the reader sees

| ID and idea | Decision | Check or next step |
| --- | --- | --- |
| 54 · Nested emphasis | Defer | Current labels are plain text. Revisit when removing outer emphasis should preserve an inner strong span. |
| 65 · Bidirectional wrapping | Open | Check four right-to-left letters on two lines and keep logical offsets. A whole-string reversal would change line order. |
| 66 · Break opportunities | Open | Compare a zero-width space with a word joiner using the same neighbouring letters. Measure actual line boundaries on both outputs. |
| 76 · Glyph overhang | Open | [#81](https://github.com/hmdfrds/glideboard/issues/81) measures backing boxes. Use a known font with overhang on both sides to measure the ink crossing an 18-pixel box. |
| 77 · Line height and ink | Open | Measure a tight span, its baseline and adjacent line boxes. Check edge ink separately from the parent line minimum. |
| 78 · Font fallback | Open | Repeat one missing and one private-use character on two hosts. Identify the chosen face or unresolved character before comparing geometry. |
| 88 · Writing axes | Defer | The studied examples use horizontal labels. Reopen when a vertical label must swap dimensions without moving its anchor. |

## Preserve interaction under reflow

| ID and idea | Decision | Check or next step |
| --- | --- | --- |
| 14 · Symbol fill on selection | Open | A parameter can identify paint. Check selection on the same symbol with an explicit fill before claiming that the choice survives. |
| 15 · Selected subpart | Defer | Row selection already names a key. Reopen if a state must affect one matching part of only one instance. |
| 17 · Reused preview | Open | Compare a reused view after a theme change with a fresh export. Two invocations in fresh processes cannot detect a stale cache. |
| 25 · Selection footprint | [Check](../tools/rulers/readings.py) · [#124](https://github.com/hmdfrds/glideboard/issues/124) | Switch between two Market keys in both themes. The ring must follow the key while every dot and both axes stay fixed. |
| 26 · Disjoint severity roles | Defer | No severity bands are requested. Reopen when overlapping declarations could assign two warnings to a single value. |
| 27 · Warning and selection | Open | [#80](https://github.com/hmdfrds/glideboard/issues/80) covers point outlines. Compare a selected warning with an ordinary point and inspect the warning fill separately from the ring. |
| 64 · Reflowing explanation | Open | Check a complete reading at 320 CSS pixels and actual zoom. An SVG viewBox alone cannot establish access without sideways scrolling. |
| 79 · Text contrast rounding | [Check](../tools/rulers/contrast.py) · [#124](https://github.com/hmdfrds/glideboard/issues/124) | Flag a label ratio just below 4.5 even though it displays as 4.50. Inspect both inputs and export the passing neighbour. |
| 80 · Contrast beside an arrow | [Check](../tools/rulers/contrast.py) · [#124](https://github.com/hmdfrds/glideboard/issues/124) | Evaluate three arrow strokes against the band beneath them. Catch a missing or narrower band. Other marks still need separate checks. |
| 81 · Forced colours | Open | Compare the [#25](https://github.com/hmdfrds/glideboard/issues/25) device checks with a forced-colour run. Check that the selected key remains visible after removing decoration. Two authored palettes cannot stand in for that mode. |
| 83 · Keyboard focus | Open | Try Tab and Shift+Tab from [#25](https://github.com/hmdfrds/glideboard/issues/25) at several zoom levels with a fixed toolbar. Check both the focused target and its indicator. |
| 84 · Pointer bounds | Open | Alongside the [#25](https://github.com/hmdfrds/glideboard/issues/25) pointer checks, measure click regions and adjacent actions at different zoom levels. A large drawing alone cannot establish pointer access. |
| 89 · Pan or crop | Open | Compare a 30-unit pan in a preview with a fixed export. Vertical reading scroll cannot establish that a drawing is pannable. |

## Keep drawing bounds honest

| ID and idea | Decision | Check or next step |
| --- | --- | --- |
| 59 · Shape and text clearance | Open | Try a longer label near a sibling in [#96](https://github.com/hmdfrds/glideboard/issues/96). Check the text box and arrow contact before inferring clearance from the shape alone. |
| 67 · Dash cycles | Defer | The examples use continuous lines. Reopen for a route that needs an odd-length dash pattern and test both halves of its cycle. |
| 68 · Arrowhead units | Defer | A fixed head is sufficient for the trial. Reopen if one stroke edit must scale some heads while leaving others fixed. |
| 69 · Constant strokes | Open | [#80](https://github.com/hmdfrds/glideboard/issues/80) checks a point outline in page units. Test a transformed route with moving endpoints and preserved stroke width independently. |
| 70 · Gradient coordinates | Defer | The comparison uses flat fills. Revisit if moving a bar must keep a stop aligned to the plot. |
| 71 · Pattern spacing | Defer | The thread example uses explicit lines. Reopen when 12 motifs must become six in 120 units while each motif stays the same size. |
| 72 · Paint order | Defer | Labels have a solid backing. Reopen for a single text halo that must preserve its interior and its one accessible reading. |
| 73 · Group opacity | Defer | The studied marks are opaque. Reopen if fading a group makes its crossing darker than the arms. |
| 74 · Clip and anchor | Open | Narrow the visible clip while retaining the same source anchor. [#123](https://github.com/hmdfrds/glideboard/issues/123) establishes a minimum frame extent only. |
| 75 · Filter edges | Defer | No study case needs a filter. Reopen if a 100-unit image shifted by 25 clips at 110 and needs the full 125. |

## Avoid implicit cascade surprises

| ID and idea | Decision | Check or next step |
| --- | --- | --- |
| 04 · Style precedence | Defer | Explicit paint resolves the two paths. Reopen when a single property genuinely needs several competing rules. |
| 05 · Host style isolation | Defer | The evidence covers standalone SVGs. Reopen when a supported embedding host overrides a required stroke through its own rules. |
| 06 · Two palettes | Defer | Authors can give the two paints distinct names. Revisit when separately supplied palettes must each retain a local name. |
| 07 · Repeated styling | Open | Apply one generated outline twice and verify one attached outline. Identical fresh exports cannot establish that a second transformation is safe. |
| 08 · Inactive states | Open | Misspell one paint only in a dormant state. Compare fresh checks of both states and require the same source error without partial output. |
| 09 · Replacing a formula | Defer | A source edit is explicit today. Reopen if an editor can sever a dimension’s dependency without showing the lost binding. |
| 20 · Named part selector | Defer | The example uses direct paint arguments. Revisit if inserting a group changes which needle a rule targets. |
| 29 · Predicted paint | Open | Use a prompt in [#70](https://github.com/hmdfrds/glideboard/issues/70) for a reader trial in [#17](https://github.com/hmdfrds/glideboard/issues/17). Predict two colours before and after reordering declarations. Compare named roles with selectors. |
| 30 · Same colour, separate owners | [Check](../tools/rulers/ink.py) · [#124](https://github.com/hmdfrds/glideboard/issues/124) | Forward a paint through two calls. Compare the origin of each token and detect an owner swap even when both strokes still match. |

## Choose a solver only after a failure

| ID and idea | Decision | Check or next step |
| --- | --- | --- |
| 45 · Redistributing space | [Arithmetic](../tools/rulers/limits.py) · [#124](https://github.com/hmdfrds/glideboard/issues/124) | For three 100-unit bases with minima 70, 78 and 90, reject 75, 78, 90 in 240. Check the feasible 72, 78, 90. Yoga was not run. |
| 46 · Remeasuring text | Open | Compare fresh and cached line breaks after redistributing width. Vary text, font, style and final width independently. |
| 47 · General solver | Defer | The bounded allocation has an explicit solution. Reopen when two independent cross-group constraints defeat it and require deterministic conflict reports. |
| 63 · Nested radii | [Arithmetic](../tools/rulers/limits.py) · [#124](https://github.com/hmdfrds/glideboard/issues/124) | An inner radius of at least 25 and two margins of five need diameter 70. Compare the strict reading, which needs more than 70. |

## Make collisions and routes inspectable

| ID and idea | Decision | Check or next step |
| --- | --- | --- |
| 48 · Membership paint | Defer | No pier belongs to two routes in the study. Reopen when switching a membership must remove a transfer ring. |
| 49 · Effective zoom | Defer | There is no map-scale input and source decimals stop at thousandths. Reopen with a required distinction between 25000 and 25000.000002. |
| 50 · Detail boundary | Defer | The comparison keeps one detail level. Reopen when two levels must share a cutoff and exactly one must own equality. |
| 60 · Layout direction | Defer | No layout engine changes route direction in the example. Reopen when an outside edge forces a different order and its removal must restore it. |
| 94 · Threshold paint | Open | Compare 79.99 and 80 in a rounded reading. Both may print as 80. Check the precise value, test and paint separately. |
| 95 · Collision explanation | Open | Swap label priorities. Check which record remains visible, verify the blocker and retain both source records in inspection. |
| 96 · Travel-relative lanes | Defer | Study lines have no offset lanes. Reopen when reversing travel must move a lane to the opposite screen side while retaining its anchors. |

## Offer static states for motion

| ID and idea | Decision | Check or next step |
| --- | --- | --- |
| 41 · Competing bindings | Defer | The trial forwards one paint per property. Reopen if two live sources can target the same property and both spans must be reported. |
| 42 · History-independent threshold | Open | Compare a fresh 201 with a return from 202 on a live threshold. Navigating between two keys alone cannot establish threshold behaviour. |
| 44 · Ordered style changes | Defer | The proposed sheet in [#113](https://github.com/hmdfrds/glideboard/issues/113) compares independent samples. Revisit with [#114](https://github.com/hmdfrds/glideboard/issues/114) when a sequence needs holding periods and exact change positions. |
| 82 · Reduced motion | Open | Try one requested step in [#114](https://github.com/hmdfrds/glideboard/issues/114) with and without reduced motion. Check that the immediate result preserves the same words, key and geometry. |

## Preserve context across pages

| ID and idea | Decision | Check or next step |
| --- | --- | --- |
| 51 · Gap precedence | Defer | One explicit gap suffices. Reopen when a smaller competing gap must win and explain its priority. |
| 53 · Leading gaps | Defer | The current legend has fixed spacing. Reopen if moving an item from the edge must restore a gap while preserving panel padding. |
| 90 · Facing pages | Defer | The study exports single pages. Reopen when a real spread requires an inserted page and its requester must be identified. |

When a proposal changes, update its row with the evidence and issue that own the change. Keep the original review available so a later reader can see which assumption changed.
