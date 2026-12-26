# From a design to a release

[Pictures](README.md) · [Notation](language.md) · [Blood design](architecture.md) · [Council](council.md) · [Evidence](evidence.md)

The decision requested now is a design. Use these gates for later engineering. The proposal, pictures and experiments do not change which files Workspace can open. The version line, extension, package layout for new features, limits and interaction details remain candidates.

## Two independent tracks

| Repository work | Exit condition | What can run in parallel |
|---|---|---|
| [#2 · private dependencies](https://github.com/hmdfrds/glideboard/issues/2) | Two tiny packages, one depending on the other. From an outside project use `blood pkg lock`, `blood check` and `blood test` with a populated and an empty cache. Record results before retiring the trial tag and branch. If sibling discovery fails compare explicit Git dependency with one package. | [#3 · visual design](https://github.com/hmdfrds/glideboard/issues/3), invented examples, failure tests and language alternatives. |
| [#4 · transfer](https://github.com/hmdfrds/glideboard/issues/4#issuecomment-8087499806) after #2 | Use exactly [`dd6e84b`](https://github.com/hmdfrds/workspace/commit/dd6e84bf7733117fc01f2c9ec1a654031a5613b6). Reproduce old tests, remove the Workspace dependencies, compare both themes, document measure, draw and click. Tag `v0.1.0` only after compatibility. | Review new examples. Keep all new syntax outside this release. |
| [#5 · host adoption](https://github.com/hmdfrds/glideboard/issues/5) after the tag | The Workspace owner consumes the tag and removes both local copies in one change, accounting for any late difference. Exercise editor, wiki, window, links and chat. | Separate opt-in reader trial after extraction, without host writes. |
| [#6 · window](https://github.com/hmdfrds/glideboard/issues/6), [#7 · real input and timing](https://github.com/hmdfrds/glideboard/issues/7), [#9 · two-line names](https://github.com/hmdfrds/glideboard/issues/9) | Preserve both writers' changes, diagnose a bad line while showing independent content, exercise real input, keep large diagrams readable within a frame and test a long folded name at chat width. | Run the same size, access and save checks against new views as they become available. |
| [#8 · AI edit trial](https://github.com/hmdfrds/glideboard/issues/8) | Freeze changes and scoring first. Tell Firda the run count before spending any runs. Include multiple models and board sizes. | Design the task list now. Run only once in the designated workstream. The council is separate. |

### Transfer checklist

- Record hashes and origin of both packages from an independent checkout of the named revision. Capture before and after renders with the same fixtures, font measurements, time and display settings. Preserve all tests, including the new closed-label check. Recheck the [handoff's ties](../../HANDOFF.md#what-ties-it-to-workspace) against this revision.
- Compare a caller-supplied palette, light and dark mode, code and small text sizes and `calm` with the current theme service. Check every used tone and `code_words` in the editor. Replace the four helper dependencies with the smallest local equivalents that preserve behaviour. Remove `desk` from tests without losing input coverage. Force a supplied colour and size change and show the expected failing control.
- Compile the actual callers against [the listed contract](../../HANDOFF.md#what-must-not-break). Keep state construction and updates, comparisons, height, drawing, events, links, photos, nested boards and code colouring. If the theme boundary needs a signature change, coordinate it with #5. Do not silently alter the public contract to accommodate a new file kind.
- In the transfer baseline, move a card and cancel the grab. Count edit requests and check the bytes. The existing [input path](evidence.md#risks-found-by-reading-workspace) can treat cancel as release. Record what actually happens. Test a correction separately so a change in behaviour is visible. Require no write on cancellation before enabling new gestures.
- Preserve red and green comparison semantics. Keep legacy chat's append preview read-only. A new-document preview resolves a proposed patch over a known revision, names its scope and refuses a stale base. A preview can never request a save.
- Before tagging, point a disposable consumer and an isolated compatibility checkout of Workspace at the exact extracted candidate. Fetch from an empty cache with local packages excluded from resolution. Check the lock file, run the builds and compare tests and screenshots. Repeat against the release tag, require the same tested commit and dependencies, then let #5 remove both copies. If adoption fails, revert that coordinated change and publish any fixes under a new tag. Leave a published tag fixed.

## First test in memory, then in a host

Take [the gauge](language.md#the-first-edit). Prepare two fictional gauges and one named scene. Pin the fixture bytes including CRLF, an original non-ASCII comment containing a decoy `2` and a final line without a newline. Keep an unmodified copy for the control. Use Blood 0.0.21 and the [queue](evidence.md#running-blood-on-this-pc).

1. Prove that the initial base and later values are 2 and 5. Preview a different value, cancel and compare every byte. Show the same values in the picture, keyboard control and reading. Run in light, dark and calm modes at widths 320 and 960.
2. In `later` change east from 5 to 2. Save and reconstruct from source. Both values read 2 and the override is still present. Start a second change to 4. During the gesture an independent writer changes west from 1 to 3 and inserts a second comment containing another `2`. Require base east 2, later east 4, west 3 in both views, with exactly one changed scalar on one physical line relative to the latest text. At the new east surface recover local y = 32. Verify all unrelated bytes.
3. A restricted host may refuse the concurrent change and require a fresh intentional retry. Count the refusal and verify both values after retry. This is a safe fallback. It does **not** satisfy #6's simultaneous-edit success case. Before claiming that case, run a participating writer through the real host and preserve both edits automatically.
4. Repeat with a rival change to east, a moved owner, changed bounds or unit, deletion and recreation, duplicate key, changed mapping, changed access and a write after the final validation. Require no unauthorized persistence, misplaced edit or false acknowledgement. Inject a late reply and a lost reply. Reopen from the host's current truth.
5. Deliberately choose the target by inequality, save an old snapshot, replace all matching digits and use a stale transform. Each wrong variant must fail a check. If any passes, fix the test first. An unsupported nested override or malformed statement in the trial grammar must produce a diagnostic, preserve the source and disable editing. An explicit equal scene override is valid. Keep legacy fixtures on their own reader.

**In stage 1**, “save” above means applying a proposed patch to an in-memory buffer with a monotonic revision and scripted replies. Use an independent expected byte string and a fresh read after each step. Test A on explicit fixture dispatch, B on fact and sentence edits, C on guards in memory and D on a vertical track at two widths. No disk writes or claim of native pointer support. Stage 2 repeats C with the actual host, including delayed commit after timeout and failure after publication. Stage 3 adds the part, free offset and rotation cases of B and D. Retest A in the actual consumer before any new-format rollout.

**Try one reader action early.** Pin the current view of the gauge. Change only east in Explore. Show both states at the same scale, mark the temporary assumption in the reading and prepared still and show why west stayed put. Reset must leave every byte untouched. Compare with a single slider on an unpinned view. Can a reader identify both the changed and unchanged fact without guessing? Stop comparing on source revision change unless the old version is explicitly retained and labelled.

## Choices to measure

Run one change at a time on the same fixtures, with the same visible content and all definitions counted. A wrong number, changed old document, lost edit, silent omission, hidden hit or false saved state disqualifies an option. If evidence is tied or too noisy, retain the simpler working control. No scoring average can offset one of these failures.

| Choice | Candidates | Decide by |
|---|---|---|
| A · Format | Explicit new file with version, new host container with a tagged block, or a version line inside an explicitly selected host type | Replay old names, tags, comments, bad headers, unclosed blocks and chat snippets. Zero takeovers or changed old diagnostics. Count host paths and recovery steps. |
| B · Spelling | Named lines and calls, scoped dotted properties, keyed property map | Change one fact and rewrite the caption. On a second gauge version with reusable parts and offsets, move one label and restyle one instance. Score correct targets, effort, lines and recovery including definition cost. Pair inline and separate facts for translated text. |
| C · Save | Guard the whole revision and retry, or re-resolve the target with complete dependency and continuity checks before a conditional commit | Run the five steps above. Compare safe retries, conflicting saves, latency and final bytes under each host model. |
| D · Control | Number field and step buttons, then add a directly draggable guide | Accuracy, time and wrong writes for bounds, fractions, rotated or shifted views and changed selection. Require keyboard and click alternatives. |
| E · History | Named scenes, keyed observations, time-ordered selection as a control | Compare edit effort and correct selection through reorder, ties, retiming, insertion and deletion. Check agreement across art, graph, words and still. |
| F · Reuse | Explicit marks, named parts with arguments, preset built from the same marks | First and third use including definitions. Edit a shared curve and one local colour. Transfer to a bloom and an illustrated node without a new renderer case. |
| G · Movement | Direct formula or two geometric intersections with one root selected explicitly | Sample 361 integer angles on a full-turn version. Count domain errors and editing effort. Check each length within 0.001 model units and correct branch. Reject pose blending as a control. |
| H · Ranges | A band, two endpoints or repeated art, each with the same words | Try 38–46 cm of indigo against seams at 38, 42, 46 or 47 cm. Repeat with kite heights and a ribbon, in metres. Score all, some, some, none. Check missing input, monochrome, space and a non-monotone counterexample. |
| I · Paint | Ordered native canvases, equivalent filled triangles where justified, a single overflowing canvas as a fault | Test 256/257 lines and 128/129 triangles. Inspect last visible pixels, overlaps, glyphs, clips, keyboard focus and real picking. Count total records, dropped work, memory and latency. |

<details>
<summary>Three ways to spell the same facts</summary>

Give each author the same drawing, a reference card of the same length, and one spelling at a time. These **alternative fragments** each describe the same east input, separate west value and override. Include any extra syntax needed by the rest of the drawing in the final cost.

**Named lines** keep bounds beside a default.

```text
east = input 2 m in 0..5 m step 0.5 m
west = 1 m
scene later { east = 5 m }
```

**Dotted properties** keep the property address explicit at the start of each line.

```text
east.value = 2 m
east.range = 0..5 m
east.step = 0.5 m
west.value = 1 m
later.east.value = 5 m
```

**A keyed map** groups the values separately from the scene.

```text
values {
  east { value 2 m, range 0..5 m, step 0.5 m }
  west { value 1 m }
}
scenes {
  later { east 5 m }
}
```

All three let a text editor replace a single digit in the last value. That is insufficient to select a winner. Make the scene match the base, change it again after reload, then change the step, add an override and recover from one broken line. Record which value the person expected to change. Try a translated caption with a coincident number elsewhere. Companion tests include the actual reader's binding and the one-line write.

For authors coming from the existing board, use the present D2 subset as a control for the common link and label tasks. For the new gauge use a conventional bound slider, two named values and text as the control. An unavailable feature is a limit of task coverage. Never give an author a failed score for using a language that lacks the operation.

</details>

### Four comparisons within those choices

These are separate trials within E, H and I. Change one factor per comparison. Stage 3 can try a plot linked to named rows and plain observations. Add the conditional sentence in stage 4. At that point the kite can still use a table. Stage 5 tests interactive search and the two narrators.

| Keep constant | Change | Check |
|---|---|---|
| E · The two lock readings | Plain observations alone or accompanied by a conditional sentence | Correct reader answers, missing facts, stale statements after either gate changes, visual space and agreement in display, speech and print |
| E · Keyed table and fixed plot | Add an explicit count at ties and a message for points beyond the axis | Access to both keys, false hits, correct identification of the two gate states and added height |
| H · Ten settings, one interval | Plain table or the same table with answers to the chosen question highlighted | Unaided correct answers, mistakes on switching, space on paper and no edits from exploration |
| I · Same drawing inside two host layouts | Inspect actual order or use the conservative fallback where order cannot be verified | Require truthful results. Measure visible errors, correct targets, fallback rate, frame cost and memory separately. |

### Cases that distinguish similar designs

Use [the third-round trials](evidence.md#challenge-the-new-ideas) as controls. Run these again through the actual reader and host when they exist.

- **D · Release.** In `later` at 2 m, press at local y = 80. Move to 40, release at 40. Then restore the original and try 76, 72, 68, 64, 60, 56, 52, 48 before releasing at 40. Each must request 4 m exactly once from the same declaration. With the second path ending in cancel instead, require zero requests. Also vary inward and outward grips near both ends. Give the full handle room to travel. At zero the bar vanishes. At width 320 in each scheme, verify the grip, keyboard focus, step buttons and zero reading remain available. Test the real capture range and step reach at both widths.
- **E · Attribution.** In the [journey](language.md#two-accounts-of-the-same-journey), freeze a key independent of the input table. On the way out Lina says yes and Omar says no. On return Lina says no and Omar has no account. Check both orders. Plant a swap of Lina’s two replies. Require four failures over the eight leg, speaker and order selections. Then [exchange the two denials](evidence.md#who-said-they-walked). Compare the exact quotation, leg, speaker and supported route as well as the ferry answer in the display, spoken reading and print. Require four attribution failures even though the ferry answers still agree.
- **F and I · Woven page.** Use the [ordered opaque example](follow-up.md#ordering-whole-ribbons), with the straightforward painting as the reference. Hold each crossing's name through every one-crossing flip. Test subpixel scaling and different backing first. A transparent duplicate can change the result. No automatic reordering of unrelated art.
- **H · The question.** On the same [38–45 m interval](language.md#what-would-change-this-answer) switch between class and guarantee at 42 m and at 45 m. The answer must change without a source edit. Require exact sets, including ties. A result cached only by slider value must fail. Test complete, unavailable and interrupted searches against a plain table.
- **I · Host.** Insert the same three records after [two host layouts](follow-up.md#the-host-can-change-ordering). Identical counts at band 254 must not allow the first layout to claim an order the encoder cannot assign. Check actual pixels and the active target separately, including late host content. If proof of order is absent the picture must use the safe fallback.

## Product experiments and dependencies

Use stages 0 and 1 to protect the host and test the language separately. Stage 2 depends on both. Read-only experiments 3 → 4 → 5 can start after 1 while the save protocol is in progress. Adding writes anywhere requires stage 2 for that host. Integrating into the current board always requires stage 0. Before saving any experimental file, bind incompatible grammars to distinct trial revisions. `glide 1` in the sketches is illustrative.

| Stage | Deliverable to test | Advance only if |
|---|---|---|
| 0 · Protect the current board | Record the legacy corpus, old API calls, routing timings, themes, comparison states, malformed input and screenshot baselines. | Integration checks survive the transfer. An old document never enters the experimental reader by accident. |
| 1 · Explain one change | Read the gauge, inspect the value behind a mark, adjust it temporarily and review an in-memory patch. Test the stage 1 portions of A–D. Try both endpoints, a stationary press, a half-step tie, an off-grid override, a negative step and a track too short for the domain. | The gauge checks pass without disk access. A stationary press changes no bytes. Both endpoints are reachable. Wrong units, invalid grids, a broken mapping and an equal-value error are detected. |
| 2 · Save in one host | Versioned editor protocol, recovery, permission checks and conditional undo. Start with one cooperating host. | Real concurrency, fault injection, reopen and undo cover that host model. Other hosts keep proposal mode. |
| 3 · Reuse an illustration | Add local parts, named points, constrained transforms, stable observations and temporary selection. Include checked multiplication and division by a positive repeat count for the print transforms. Test E, F and I on the lock, prints, a field guide and a loom shared by two chains. | A second author can add a subject without touching Blood code. Four textile nodes yield three links. Repeat keys, partial data, count changes and labels work at both widths. Test access and static output with each addition. |
| 4 · Explain change over time | Add bounded expressions, a driver, conditional words and comparisons. Test G and H on the crank, the kite and the dye. | Values, marks and statements agree, including during preview, bad input, printing and reduced motion. No inference between observations without a declared model. |
| 5 · Broaden the language | Pilot a narrative, a diagram with custom artwork and a print series. Try responsive composition, typed local libraries, translation and a finite “what would change this?” control. | Authors and readers beat or match the relevant controls on the target tasks. Keep only features whose improvement covers their cost. Revisit format stability with the resulting corpus. |

Start access, error, performance and compatibility checks at stage 0. Each stage reruns the cases from its prerequisites. Experimental syntax may change. Keep an explicit reader version and test fixtures before accepting long-lived documents. Publish the accepted syntax, examples, diagnostics, migration path and an unsupported-version test before calling it stable.

### Theme trials

Keep the two [proposed schemes](appearance.md) available without requiring colour syntax. In stage 1 check the default gauge on each stock paper and on one complete caller palette. Cross light and dark with motion on and off. Check one local override, invalid contrast, visible focus and added or removed values. The user preference must never write to the drawing.

In stage 3 draw two fixed versions of the [paired weave](appearance.md#a-drawing-anyone-could-change) and the [poster](language.md#design-your-own-parts) in a real Blood view. The two weaves differ at one crossing. Switch the host to Dark and back, then compare a saved still. In stage 4 use the conditional marks in the sketch and check that changing the one record reproduces the second weave. Match exact source swatches, verify actual neighbouring colours, and confirm a readable thread order without hue. Change only the fixed yarn from `#1A5971` to `#1B5971`. Even if the pixels coincide, require a changed source swatch and a changed reading. A viewer theme switch changes neither. Test differently coloured regions behind one label. Compare a preset, local literal paint and an optional light/dark pair, counting author decisions, total declarations, edits and wrong readings. Defer the extra notation if ordinary roles and fixed paper suffice.

## Acceptance tests that can say no

**Understanding and authorship.** Give a reader the lock without a walkthrough. Ask at which observation the upper gate is open, what evidence is missing between readings and what changing `wait` changes. Ask a printmaker to restyle one poster and then change all petals. Have another author illustrate a new subject from a blank document. Use a simple table, ordinary diagram, direct slider or still sequence as the appropriate control. Counterbalance the order, withhold answers, log wrong conclusions, unaided completions, workarounds and edit time separately. Include keyboard-only, screen-reader and reduced-motion use. Keep qualitative pilots separate from any comparative performance claim. Define the sample, meaningful difference and analysis before a larger trial.

**AI task list for #8.** Keep two lists. For the current board, add one link, rename one node, add a service after sign-in and show a failure in a named scene. Only when a new reader supports the relevant features, test changing the later east gauge, moving a label without changing its measurement, recolouring one flower and correcting a single observation while a second author changes a different one. Prepare small and large variants, freeze each prompt and expected result, and report the planned run count to Firda separately for each list. Supply the same definitions and instructions across variants. Reparse, check the semantic delta, unchanged ownership, physical lines touched, invalid lines, extraneous rewrites and resulting rendered values. Separate tasks that genuinely need multiple declarations. Keep a no-change and an impossible-request control. No evaluation calls were made for this design.

**Performance and legibility.** Keep the legacy 100 boxes and 200 arrows. The [handoff](../../HANDOFF.md#what-must-not-break) reports route-only 163 ms falling to 5.6 ms under earlier conditions. Use this as history. Measure complete read, place, text shaping, route, prepare, draw and presentation in a release build with actual fonts. Test cold open, steady pan, pull, scene transition, text edit, resize and repeated open/close. Include a lock with many rows and a repeated print near its limit. Record exact revision, command, machine, display refresh and scale, renderer, warm-up, independent runs, sample count, timings by phase, p50, p95, p99, maximum, missed frames, memory high-water and live resources after close. Use the physical display interval `1000 / refresh_Hz` ms and report every overrun. #7 asks for a frame, including during motion. A median alone cannot pass it. Keep contention, instrumented tests and headless software runs separate from that benchmark. Show a real-size image for human legibility review. Exercise pull, zoom, choose, colour and rename with an actual mouse.

**Robustness.** Mutate a synthetic corpus of old and new inputs. Add dangling delimiters, invalid UTF-8, mixed line endings, large numbers, duplicate and reused keys, deep repetitions, bad units, invalid curves and cyclic links. Check bounded failure, stable diagnostics, no crash, no unintended file access and no output from invalid dependencies. Compare clean and incremental runs. For valid edits, apply and invert with no concurrent writer and require exact original bytes. Interrupt every save stage and recover with explicit status. Deny hidden targets at every rendering limit. Test exported files in direct-open and embedded contexts. Review the externally reachable inputs and host capability boundary independently.

**Losing access.** Pin a comparison. Queue a redraw, an export and a keyboard or accessibility action, then revoke read access or change workspaces. Verify that no old action runs or pending output is published. Inspect stale frames, cached readings, the accessibility tree and focus for retained content. Use a different document with the same display name as a control.

## Release, recovery and accountability

- Keep new reading, source editing and export independently controllable. Start on synthetic fixtures. Progress to opt-in documents only after the corresponding gate. A host that cannot honour the protocol stays read-only. Unsupported content remains accessible as source.
- The language owner records the versioned corpus and errors. The view owner verifies placement, clips, picking, access and stills. The host owner verifies permission, revision continuity, recovery and undo. An independent reviewer repeats the blocking tests from a clean setup. Attach before and after pictures, commands, environment, negative controls, failures and unresolved risks to the relevant work item when authorized.
- During a pilot keep local counts of rejected operations, conflict causes, render overflow, fallback frequency, timings and memory. Exclude source, labels, paths, file contents, images, identifiers and user inputs. Diagnostic details stay in the user's session. Do not send usage data by default.
- Any lost work, unauthorized access, silent wrong reading, hidden action, unsupported old-file change or unrecoverable crash blocks release. Disable the affected feature independently. Stop new writes, reconcile pending operations, keep the bytes intact and reopen safely in the last compatible reader or as text. Never “roll back” by overwriting newer content. Capture a minimal fictional reproduction and require it in the regression suite.
- A review can approve a **plan to prototype**. Production approval requires the evidence above for each supported host and feature. No measured editor, export, access, frame-time or large-board claim follows from a design vote.
