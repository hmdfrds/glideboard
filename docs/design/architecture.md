# Building Glideboard in Blood

[Gallery](README.md) · [Language](language.md) · [Test and rollout plan](plan.md) · [What ran](evidence.md)

**Decision to test.** Keep a small, deterministic reader and evaluator in Blood. The [workspace](../../workspace.blood) pins Blood 0.0.28. Let the view measure and draw through Blood UI. The host owns storage, access and undo. The first target is Windows. Measurements and links for Blood 0.0.21 below describe the earlier experiment. Recheck those limits on the current version before relying on them.

[The agreed direction](https://github.com/hmdfrds/glideboard/issues/182) is one editable `.glide` language. A grammar or API can change. Before retiring `.board`, demonstrate editing and host adoption, compare the meaning of each converted drawing, leave the original recoverable and test rollback. Conversion requires an explicit choice. Keep the [Glide](../glide.md) and [board](../board.md) readers separate in the meantime. The architecture below is a proposal. The [two-copy experiment](../edit-openings.md) tests one part of it.

## Where things live

```mermaid
flowchart TD
  H["Host · bytes, revision, permissions"] --> K{Document kind}
  K -->|Existing board| L["Existing reader → place → route"]
  K -->|Explicit experiment| R["Read tokens and original byte spans"]
  R --> V["Check names, types, units and bounds"]
  V --> E["Evaluate values and origins"]
  S["Scene, selected key, trial values"] --> E
  E --> M["Measure text and arrange drawings"]
  T["Width, theme, fonts and calm"] --> M
  M --> F["Prepared view · geometry, order, words and targets"]
  F --> P["Present or report a reason"]
  F --> O["Still and reading order"]
  P -->|Explore| S
  P -->|Edit request| C["Resolve against current text and validate one patch"]
  H -->|Current bytes| C
  C -->|Conditional request| H
  L --> Y["Existing board view"]
```

| Boundary | Owns | Kept outside |
|---|---|---|
| `board` | Explicit new entry point, lossless source spans, diagnostics, checked values, origin lookup, drawing data, pure layout using supplied measurements and creation of proposed patches. Keep the old path intact. | Files, network, clock, fonts on disk, UI objects and changes to host state. |
| `boardview` → `board` and Blood `ui` | Host-supplied style, metric adapter, local scene and selection state, input, view lifecycle, accessibility, canvas submission and acknowledgement handling. | Deciding which file may be edited or treating a preview as saved. |
| Host, including Workspace | Choose file kind, revision source, links and allowed assets, real measurement provider, access checks, persistence, undo, review and error recovery. | Guessing what a mark means or editing text by appending an override to the new format. |

Keep these boundaries inside the proposed two packages until measured build cost or the private package test requires a change. A single in-process evaluator suffices for a local document. No database of positions. No hidden generated source. A saved document must reconstruct itself after deleting all derived caches.

### File boundary

- First candidate for a trial is a distinct `.glide` file opened explicitly as Glideboard with a version line such as `glide 1`. Require the host's opt-in and a supported header. The identifier and extension remain open. Do not detect a language from a comment, a familiar class, a code fence or permissive token matching.
- `.board` still goes to the legacy reader, even when it contains those strings. Keep old nested boards, diagnostics, compare and chat previews. A new document inside an unsupported host opens as text. A wrong kind, unknown version or unsupported feature yields a diagnostic and a way to keep the original bytes. No silent conversion, downgrade or fall-through.
- A later importer can propose **a new document** with a report of unsupported constructs and a comparison. Keep the old source. Do not promise round trips into arbitrary D2. Test this boundary against the [other options](plan.md#choices-to-measure).

## The data that must survive

Use ordinary Blood records, tagged alternatives and checked indexes into vectors. These names are working descriptions. The public interface remains open. Short-lived indexes are valid only within one immutable snapshot.

| Value | Minimum information | Invariant |
|---|---|---|
| Source | Document identity, host revision and raw UTF-8 bytes, BOM, line index and tokens with half-open byte spans | Rejoining original token and trivia ranges yields identical bytes. Reject invalid UTF-8 for editing. |
| Declaration | Scope, name, type, unit and reference frame where relevant, exact expression and literal spans, dependencies | Two equal literals remain two declarations. Ambiguous names cannot own a handle. |
| Resolved value | Known value, missing field or invalid dependency, plus contributing declarations and chosen scene | A derived result is inspectable. Mutation needs a unique permitted literal. |
| Occurrence | Named instance path, local mark, optional stable row key, source declaration, argument bindings | Separate repeated appearances of one definition. Editing a shared definition discloses the affected uses. |
| Measurement | Wrapped runs, metrics identity, intrinsic bounds, outer placement, route ports, local-to-view transform and clip | The view height and its drawing use the same measurements. |
| Prepared view | Source and view generations, ordered marks, readings, focus order, visible hit regions and complete or fallback status | A target is eligible only for the displayed generation and a successfully presented result. |
| Intent | Operation ID, document, expected revision, semantic address, old token, proposed value, press context and mapping dependencies | A byte offset from another revision is never a write address. |
| Patch | Latest verified revision, expected original byte slice, current replacement span, replacement bytes, target, inverse and postcondition | One scalar edit changes only one token on one physical line. A compound edit is a separate operation. |

**Example trace.** In the gauge, the left surface is `later → east → 4 m → y(4 m) → 32`. The handle can resolve to `scene later`'s explicit literal. The caption and surface both point back to that input. The chart's own y position is a result. In the lock, `now` chooses the key `wait`. `lock.wait.level` owns its reading even if another row has the same minute or height. A free label offset belongs to the named occurrence. A repeat counter alone is inadequate identity for mutable data.

### Read and evaluate

1. Tokenize without rewriting. Preserve comments and raw spelling. Diagnose a missing block end at its opener. Recover only at an unambiguous line or balanced block boundary. Reject edits while structure or binding is invalid. Cap cascaded errors.
2. Resolve names and scene inheritance. Type-check expressions and both branches of conditions. Detect dependency and part-call cycles with a path back to the source. Evaluate only the selected branch after checking. A missing guard withholds the conclusion. Do not substitute zero or an empty string.
3. Evaluate finite inputs in dependency order with a stable source-order tie break. Preserve exact scaled integers for step values and equality within the declared precision. Define precision, overflow and unit rules before shipping arithmetic. Check real functions for domain and finiteness. Use declared display rounding only at the final formatting boundary. For comparisons of fitted or simulated quantities require an explicit tolerance, unit and datum.
4. Expand local parts into simple marks and named points. Budget before expanding. Track the argument and definition behind each property. First offer editing only for named literal inputs and unambiguous free properties. Where a call inherits the same definition, offer **Inspect uses**. Never backsolve a general formula.
5. Produce a single ordered set of facts for visual labels, text alternatives, comparison and print. Save the input and the decision behind a conditional conclusion for inspection. Keep the *reason* for a missing result. For a hypothetical view, include the changed assumptions in the accessible heading and still.

## A write is a request to the host

The handoff records lost changes in an earlier trial. [The inspected Workspace snapshot](evidence.md#risks-found-by-reading-workspace) shows several relevant risks. The reader and writer accept different forms. Scene targeting can depend on displayed equality. The view applies edits before a reply. File reading can normalize line endings. A new writer needs an end-to-end test before the first persistent handle ships.

### Lifecycle

| Owner | Normal path | Stop or recovery |
|---|---|---|
| Reader | Bytes → checked document → measured view → published generation | A parse failure yields a location and preserved source. Any last good picture is labelled stale and inert. |
| Reader's session | Base or named scene → chosen row or trial value → reset | Selection, play, comparison and chat cannot author a write. Lost key clears selection. Losing an active scene shows the loss. |
| Gesture | Idle → press on displayed handle → tentative value → cancel or submit | Reject an obscured, disabled or stale handle. Escape, lost capture, focus loss, change of scope or mapping, and unmount cancel before submit. |
| Persistence | Submitted → accepted and reread, refused, or outcome unknown | At most one in flight per document initially. A late response cannot bless a newer operation. A timeout requires reconciliation. |
| Playback | Paused → sample driver → evaluate → present → next sample | Calm, focus loss, a bad domain or live edit stops automatic playback. Explicit steps remain available. Playback cannot reach persistence. |

### One edit, in detail

1. **Press.** Validate the actually shown generation and topmost eligible target in Edit. Record the pointer and gesture identities, press offset, document identity, target path and owner, original literal and unit, mode, constraints, selection, scale, coordinate transforms, clip and revision. For a free offset use its own declaration. Reject a missing, inherited or multiply resolved owner until the user has chosen an explicit operation.
2. **Preview.** Freeze the mapping at press. Compute the local value from that transform. Update preview geometry and words together. Never make a transient preview the saved document. Keep a visible cancel path. Stop if a new layout, selection or generation changes the meaning of the gesture.
3. **Release.** Take the matching release position and original grab offset, even if the last movement report differed. A cancel or a lost gesture ends without a request. Ignore duplicate releases. A terminal event lacking trustworthy coordinates cannot authorize a value change. Obtain the host's latest authoritative snapshot. Require a valid binding and the same live identity. Resolve the address again. Check the old literal, scope, unit, input bounds, step, scale, referenced inputs and transforms used to infer intent. Re-evaluate what the release would mean. If a dependency changed, is unavailable or cannot be compared, refuse. A strict version check and explicit retry is the first safe control. Consider a narrower retry only with complete dependency and continuity evidence.
4. **Propose.** Splice the current literal's byte span. Parse and resolve the candidate again. Require the same owner, desired typed value, affected readings and unchanged unrelated declarations. Compare the prefix and suffix byte-for-byte. Check physical line count. A multi-property patch needs an explicit transaction and a review of all ranges.
5. **Commit.** The host accepts a unique operation only against the exact revision checked at step 3. Permission and document identity must still hold inside that operation. A check followed later by an unguarded write is insufficient. If the condition fails, do not force the patch through. Offer fresh text and an explicit retry. A saved result carries operation, document, revision and resulting bytes or a verifiable reread.
6. **Reconcile.** Clear preview only against the matching operation. Re-read and reconstruct. A later host revision takes precedence and must be shown as such. On refusal restore current truth and explain what changed. On unknown outcome, block further edits until the host gives a definitive result or supplies the barrier described below, followed by a reload. Undo is a fresh conditional inverse against the resulting value and its dependencies. Never roll back an unrelated edit by restoring a stale whole file.

A re-created key and a sequence such as 2 → 8 → 2 can leave identical final text. Distinguish them using a host revision and continuity information, for example a trusted sequence of edits covering the whole interval. If a host has only snapshots, require the same non-reused revision or stop and let the user try again on the new revision. An unchanged name, timestamp or hash cannot prove continuous identity.

### Host levels

| Capability actually tested | Permitted action |
|---|---|
| Text display or preview only | Inspect and explore. Produce an explicit patch for review. No saved state. |
| Authoritative versioned editor buffer with conditional patch and result | Apply to that buffer only. Say **Applied to editor** until disk persistence is known. |
| Controlled persistent store with verified exclusion or conditional commit, crash recovery and reread | Enable **Saved** only for the covered writer model. Uncontrolled locations remain in proposal mode. |

A single coordinator can serialize participating writers. An outside writer can still race it. On Windows [CreateFileW sharing modes](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew) constrain opens. [ReplaceFileW](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-replacefilew) takes file names and flags, with no expected document revision. Do not assume that composing these two calls supplies conditional replacement. Prove the chosen host protocol under rename, alias, late external write, permission loss, failed replacement, process interruption and crash recovery. If that cannot be shown, keep writes disabled for that location. Review patches still have to use the host's normal conflict checks.

**After a timeout.** A late operation may still commit. Before retry, require a definitive result or a host barrier that prevents the old request from committing. Reload after the barrier. Where it is unavailable, leave persistence disabled for that document until the outcome is resolved. Never infer failure from a missing callback. [Blood's file APIs](https://github.com/anomalyco/blood/blob/v0.0.21/std/sys/fs.blood#L1374-L1398) distinguish replacement and durability. A directory flush can fail after replacement and leave the new file in place. Neither API takes an expected revision. Test this outcome separately from a failure before replacement.

## One view for pixels, targets and words

- **Metrics.** Supply actual text measurement and font identity. Wrap before height is reported. Keep layout order explicit. Measure the frame and its labels, place the outer node, then route to its boundary. Fit the local drawing with a uniform transform and an explicit clip. For narrow widths, reflow panels and move labels to a keyed list before sacrificing necessary text. One coherent fallback handles a failed measure.
- **Ordering.** Produce a stable list with paint order, transform, clip, layer and occurrence for each primitive. Test the order actually submitted to Blood. A native canvas can retain fewer records than requested. Check visibility, per-context limits and frame limits after lowering curves, fills and repeats. Preflight counts and detect any actual dropped records. Separate canvases need proof that they preserve clipping and order across groups.
- **Interaction.** Associate interaction with visible items in the same view. Map screen input through the inverse presented transform. Apply clip and occlusion before testing in reverse paint order. A singular transform or incomplete paint cannot produce a valid target. Provide step buttons and keyboard alternatives. Keep reading and focus order meaningful even when paint order changes.
- **Time.** Accept an explicit sample value from the host. A deterministic view has no hidden wall clock. Hold measured rows as steps. For a simulated movement recompute from the driver. Coalesce obsolete preview work only. Never drop an edit, acknowledgement or diagnosis. Avoid a decorative transition that would temporarily make an explanatory mark disagree with its caption.
- **Comparison.** Compare scene, declaration and occurrence identity in two independently checked sources. Show old and new values, changed bindings, locations, added and removed items, and presentation-only changes. Give changes text and signs. Reserve red for gone and green for new. Suppress authored palette interference. Freeze both sides at equivalent inputs and scales or label them incomparable. Treat a rename as remove and add unless there is explicit identity evidence.
- **Reuse.** Start with full recomputation as the oracle. If measurements require caching, include source and evaluator versions, scene, key, driver, preview, width, DPI, assets, theme, font metrics, locale, motion setting and output mode when relevant. Bound caches and scope them to one access context. Discard stale generations and compare warm results to a clean run. Do not make a background scheduler a prerequisite for the first picture.

### Which colours follow the viewer

Use [the two palette studies](appearance.md) as a test of the boundary. The host resolves Auto, Light or Dark to one base scheme, with an optional local palette and the user's accessibility preferences. Keep a plain value for the renderer. Preserve the [legacy palette obligations](../../HANDOFF.md#what-ties-it-to-workspace) independently.

| At this point | Representation to try | Responsibility |
|---|---|---|
| Document | A reference to a named ink or, in a later trial, a literal opaque sRGB swatch. Test a named two-colour choice separately. | No host theme names, file paths or callbacks in the drawing. Paint cannot change data or actions. |
| Host | Resolved base, revision of supplied roles, concrete palette, output mode, legibility policy, type metrics and motion preference | An author cannot restyle edit controls, a trust decision, comparison meanings or focus. |
| Prepared view | Resolve the authored paint against this host and actual background. Keep its origin, resolved colour and any declared meaning. Record substitutions in an accessible presentation. | No paint-only change rewrites source, changes a quantity or moves a measured feature. A fallback that changes layout needs new measurement and interaction regions. |

Check default labels against both stock palettes before reporting height. Use a shared location or reserve reading space in both. With a single supplied palette keep the verified sheet for any unresolved alternatives. A different host palette may require new measurement. Apply the existing contrast check to the [colours used by that path](evidence.md#check-the-colours-that-reach-the-view). Preserve authored sRGB separately for comparison.

Redraw together with the same scene and key. Invalidate the old targets. Cancel an active drag if presentation cannot be verified across the switch or the pointer is released before the replacement frame is ready. A plain display preference must not create an edit or history entry. For a saved still resolve and record the palette explicitly. Retain authored swatch values in the reading even if the accessible output looks different.

### What the native view can actually tell us

The [overlap trial](evidence.md#drawing-order-on-windows) rules out relying on call order within one mixed canvas. Try splitting into ordered nodes only at an overlapping order reversal, then compare with a uniform triangle mesh for the supported filled geometry. Mark interior shared edges consistently and keep outside antialiasing. Require exact interior pixels and test outer edges separately. Put a zero-height gauge's handle on the track independently of the bar. Keep its keyboard control visible and its current value explicit.

On the Blood 0.0.21 Windows path, budget for the **whole host frame**, including neighbours. [The limits](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/ui/win/d3d12_win.c#L43-L51) include 4,096 strokes and 4,096 triangles. The encoder uses [ordered bands](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/ui/gpu/encode.blood#L518-L524) for overlapping geometry. [Band increments stop](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/ui/gpu/encode.blood#L568-L585) at [255](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/ui/gpu/abi.blood#L224-L225). Test 255 and 256 overlapping stroke-to-triangle reversals in one layer. A cap on primitive count cannot by itself enforce order. The [two host layouts](evidence.md#challenge-the-new-ideas) even had the same record counts and last band before the picture. The encoder can merge retained bounds and spend the final band differently. Check actual composed assignments for each frame, including earlier host records and later overlays. A remaining count alone is insufficient. Without that evidence use a verified isolated presentation or an explicit fallback.

[The shell](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/ui/window/shell.blood#L1301-L1329) records submitted counts and timing. [The Windows presentation path](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/ui/win/d3d12_win.c#L1694-L1734) can fail during presentation. No generation-specific display confirmation was established. Require a demonstrated host handoff between a complete frame and its input generation before authorizing a canvas action. Test device loss, stale redraw, resize between display and click, and a failed frame. Where this is unavailable, keep marks inert and expose the independently verified reading and ordinary named controls.

## Operating limits and access

Treat a picture received in a chat, package or file as untrusted data. The first version can be useful with no imports. Keep network, script execution, file access and native plugins out of the evaluator. An existing host may resolve an approved image or board into a bounded, typed snapshot. A document cannot grant itself access. Deny unresolved, out-of-scope, recursively linked or unsupported resources. Opening an external destination must be a separate, visible user action under host policy.

**Change of access.** Bind each view, comparison, queued action and pending output to the current access context. Recheck on dispatch and before publication. On revocation, invalidate that context first, remove stale content and readings from display and accessibility, clear associated caches and pins, and cancel unsubmitted work. Never display a last good frame from a revoked context. The responsible host still has to reconcile any submitted operation without revealing its contents to the new session.

Before enabling external examples, set finite limits for each profile. The numbers below are **starting inputs to a trial**. They convey no measured capacity or promise to support a file of that size.

| Trial limit | Where it is enforced | Failure |
|---|---|---|
| 256 KiB per source, 32 levels of nesting, 64 diagnostics | Before scanning, descending or adding another diagnostic | Stop with location and reason. Preserve original bytes. |
| 4,096 declarations or rows, 65,536 evaluation operations, 8,192 expanded marks | Checked counts across the entire selected view, including nested calls | Refuse the expansion before allocating it. Include a bounded call path. |
| 16,384 lowered geometric elements, 16,384 shaped text units | During subdivision, shaping and preparation | Stop the affected drawing. Show a bounded text alternative if possible. |
| 256 strokes, 128 triangles **per canvas context** in Blood 0.0.21 | [Measured on this build](evidence.md#round-1-on-windows). Also check tighter host limits. | Use only a verified complete representation or show a diagnostic. No clipped-away edit controls. |
| Host memory, file count, decoded asset area and maximum output bytes | Explicit lower limits supplied before accepting content | Deny assets and export while their budgets are unknown. Stop before any overflowing allocation. |

Count nesting products with checked arithmetic. Charge text expansion, hit regions, generated alternatives, diagnostics, trace construction, expression fan-out, host links, repeated samples, comparison sides and all print panels to aggregate budgets. Reserve room for one fixed failure message. A host can cancel work and grant a smaller budget. Test exact limits, one past each, huge declared counts and very small inputs that cause large output. Define operation counts so independent runs give the same decision. Timeouts remain a second defence.

In Blood, ordinary overflow and exceeding `@budget` can [trap the process](https://github.com/anomalyco/blood/blob/v0.0.21/docs/guide/traps.md#L17-L23). Use recoverable [checked arithmetic](https://github.com/anomalyco/blood/blob/v0.0.21/std/num.blood#L715-L732), guard division and conversions before evaluating them, charge operations with explicit counters and turn exhaustion into diagnostics. Bound key lengths, lookup cost and dependency depth. Use stable output order independent of hash iteration. Exercise extreme signed values, oversized decimals, repeat products, deep chains and invalid bit or vector indexes.

## Access without the drawing

Controls need a name, role, current value, bounds where relevant, units, origin and explicit action. Present selection and supported alternatives in source reading order. Preserve focus by stable identity when possible. If an item disappears, move focus to its containing control and say why. Use a short description and a detailed reading or table. Never rely on colour, drag or motion alone. Announce settled changes and errors instead of every animation sample. Verify with Windows UI Automation and Narrator. The [reference checks](checks.md#established-designs) establish precedents only.

In Blood 0.0.21 [Windows UI Automation](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/ui/win/uia_win.c#L379-L415) exposes invokable buttons but reports a read-only Value pattern for text fields. Test separately named **Increase east** and **Decrease east** buttons with Narrator, keyboard operation, focus distinct from selection, and announcements after a step. Do not count a text field alone as evidence of editable access.

A static copy names its scene and selected row or driver, marks any trial values and includes the relevant assumptions. For observation-dependent claims include the named observations. For movement show enough poses to explain the change. A still must not imply a saved fact when it came from Explore. Treat a raster image with a companion reading and a constrained SVG as competing options. For SVG generate only supported geometry, paint and escaped text. Reject raw XML, events, scripts, external references, unsafe styles and foreign content. Validate the produced file independently. An [SVG processing mode](https://www.w3.org/TR/SVG2/conform.html#secure-static-mode) used by one embedding host cannot protect every viewer. Leave export disabled until its checks pass.

## Why this much engineering

The strongest behaviour would let the reader touch a mark, see why it is there, ask what would move it and save one intended change. The same origin and dependency information serves inspection, selection, conflict checking and comparison. Removing persistence leaves useful read-only explanations. Removing a renderer leaves the reading and source. Adding a new subject uses a named drawing and explicit arguments. Each further subsystem needs a failing example and a comparison with the existing Blood facilities. The [plan](plan.md) records what would change this design.
