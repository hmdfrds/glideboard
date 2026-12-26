# What must survive a new language

Design check for [Glideboard #3](https://github.com/hmdfrds/glideboard/issues/3) · 26 December 2026

Firda asked for a way to explain anything visually, gave the council freedom to invent examples, and chose Blood. All examples in this proposal are fictional. The old board is a useful compatibility test. Its list of shapes does not set the scope.

## What we can borrow

Read on 26 December 2026. Each link establishes a precedent. None proves this design runs in Blood.

| Job | Existing approach | What to try here |
|---|---|---|
| Change a diagram in a few words | [D2](https://d2lang.com/tour/composition/) has independent layers, scenarios based on the root and steps based on the preceding step. | Keep the existing short notation and give changes a named scope. |
| Draw several views from one set of facts | [Vega-Lite](https://vega.github.io/vega-lite/docs/composition.html) composes layers, repeated views and facets. [Vega](https://vega.github.io/vega/docs/signals/) binds properties to reactive variables. | Let the same value move a mark and update its words. Check units before sharing a scale. |
| Explain through words and pictures | [Idyll](https://idyll-lang.org/docs/syntax) connects prose to variables and components. [Penrose](https://penrose.cs.cmu.edu/docs/ref) separates subject matter from visual rules. | Let a person change the illustration without restating the facts. |
| Edit the picture through its source | [Sketch-n-Sketch, UIST 2019](https://arxiv.org/abs/1907.10699) investigates changing programs through SVG output. [Data Illustrator, CHI 2018](https://data-illustrator.cs.umd.edu/papers/DataIllustratorCHI18.pdf) distinguishes bound and free properties. | Give an editable handle one declared target. Let a label move without changing a reading. |
| Reuse artwork and supply a reading order | [SVG 2, chapter 5](https://www.w3.org/TR/SVG2/struct.html) defines groups, symbols, instances, titles and descriptions. [WAI complex images](https://www.w3.org/WAI/tutorials/images/complex/) gives examples of short and detailed equivalents. | Reuse named parts. Preserve the conclusion and values when the drawing is unavailable. |
| Draw on the chosen platform | Blood 0.0.21 [Mermaid](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/mermaid/mermaid.blood#L17-L61) separates parsing, measurement, layout and SVG. Its [UI canvas](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/ui/view.blood#L2756-L2772) accepts drawing instructions with finite capacity. | Supply metrics and style as values. Check actual emitted geometry, including overflow. |

## Seven questions

1. **What is the underlying problem?** Keep several explanations of the same thing in agreement while the author, an agent and the reader can each change something. This combines document editing, data binding and drawing.
2. **What cannot move?** The text owns the authored facts and presentation. A common edit should touch one line. Draw, measure and interact through the existing host boundary. Respect reduced motion, comparisons, nested boards and diagnostics. Keep the core independent of files and windows. Use Blood 0.0.21 on Windows. See the [handoff](../../HANDOFF.md#what-must-not-break).
3. **What should we rethink?** A growing list of box types forces the renderer to know what a pump or a wetland is. The current [node types](https://github.com/hmdfrds/workspace/blob/1e1dbf57dbcfc6dee6b153b205dea68ef4faac7e/pkg/board/read.blood#L6-L29) are useful for diagrams. Try composing drawings from smaller parts. Also keep the source of a value through evaluation. Today [scope depends on value equality](https://github.com/hmdfrds/workspace/blob/1e1dbf57dbcfc6dee6b153b205dea68ef4faac7e/pkg/boardview/boardview.blood#L184-L196).
4. **What breaks first?** Set a base reading to 2, a named scene to 5. Edit that scene to 2, reload, then edit it to 4 while an agent changes another reading. Require base 2, scene 4, the agent's edit, and the same number in the picture, caption and accessible reading. Change the same field concurrently and require a conflict. This catches a writer that infers the owner from differing values or saves its old copy.
5. **What can disappear?** If an illustration, a chart and a sentence use the same named input, there is no need to synchronize three editable copies. If only authors and agents can save, exploring a picture needs no undo log on disk.
6. **Where is the hidden state?** A document moves from bytes to checked values or errors. A view moves from a chosen scene to a preview, then resets or settles. A gesture moves from a press to a tentative value, then cancels or requests a patch. The host checks the latest revision before saving or reporting a conflict. A stale frame must never authorize a write.
7. **What is the smallest useful design?** Keep old boards working. Try one named input, one custom drawing, one linked sentence, a temporary control and one checked source edit. A general solver, arbitrary embedded programs and a new server each need a case this cannot handle before earning a place.

**Decision before the trials.** Preserve the old host and file path. Compare ways to expose a new language separately. Test the equal-value edit first, then deletion during a drag, a stale preview, a duplicate key, a malformed formula, a missing value and an overfull canvas. Track what actually ran in [the evidence](evidence.md).

The council first inspected Workspace revision [1e1dbf5](https://github.com/hmdfrds/workspace/tree/1e1dbf57dbcfc6dee6b153b205dea68ef4faac7e). [The comment in #4](https://github.com/hmdfrds/glideboard/issues/4#issuecomment-8087499806) has since named `dd6e84b` for extraction. The [source comparison](evidence.md#risks-found-by-reading-workspace) records the difference.
