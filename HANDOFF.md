# Handoff: the board moves here

## Current work · 27 December 2026

Firda approved implementation in Blood. Make the tools usable by agents and people from one source. The [implementation tracker](https://github.com/hmdfrds/glideboard/issues/11) separates the experimental [Glide 1 reader](docs/glide.md) from the existing board. The design record in [#10](https://github.com/hmdfrds/glideboard/pull/10) remains a proposal for features outside this subset.

The [reader](docs/glide.md) and [CLI](docs/cli.md) now cover check, inspect, preview and a one-token proposal. Run `glide schema` to [discover commands](docs/cli.md#discover-commands). Inspect `previewable`, `inherited` and `owner` before changing a value. Review `read_by` on each proposal. The editor tests use a revisioned in-memory buffer. The optional [private session](docs/store.md) in [#15](https://github.com/hmdfrds/glideboard/issues/15) can save and undo one reviewed change to an imported drawing. If a reader update refuses a saved drawing, [check the session and export the original](docs/store.md#when-the-drawing-needs-a-correction) before replacing it. Keep ordinary files in proposal mode. Interrupted creation needs an operator decision. A missing receipt alone cannot exclude a delayed write. Follow [the contributor guide](CONTRIBUTING.md) for the native verification and review process.

The [native viewer](docs/viewer.md) and [SVG export](docs/cli.md#render-one-scene) both draw the evaluated panels. Use [these captures and checks](docs/visual-checks.md) to distinguish the running program from the design studies. The [agent instructions](AGENTS.md) cover source changes. Run `python tools/verify.py` through the guard for the full check. The viewer can write only an explicitly requested new PNG. It cannot save the document.

[Named observations](docs/observations.md) have a separate `glide rows 1` header. The read-only Blood library accepts a typed table, a temporary pick by key, drawing frames, a plot and a reading. [Check, inspect or render](docs/read-observations.md) these files with `glide`. Discover the format and its commands under `glide schema` → `rows`. Keep selection by identity even when values match. [Use the viewer](docs/viewer.md#choose-a-reading) to choose a key by name or step through the rows. Marks have no hit targets. Reset returns to the declared key.

The read-only [composition reader](docs/composition.md) evaluates local parts, anchors, exact swatches and bounded repetition in `glide trial 1`. [Inspect the selected expansion or print the series](docs/inspect-composition.md) with `glide`. [Open the same series](docs/viewer.md#compare-prints) in the viewer. [Show a value in a label](docs/label-values.md). [Compare fixed swatches and real gaps](docs/weave.md). [Check the host boundary](docs/host-order.md) before embedding the viewer or interleaving other drawing commands. Keep this experiment out of the session store.

[Sample a drawing](docs/models.md) with the read-only Blood library. Keep observed records discrete. A composition can use [optional fields and explicit text choices](docs/missing.md) and [a single test for paint and words](docs/conditions.md). [Trace and export a pose](docs/inspect-models.md). [Step through it in the viewer](docs/viewer.md#step-through-a-model) with a deliberate input.

The [private dependency trial](https://github.com/hmdfrds/glideboard/issues/2) and [package transfer](https://github.com/hmdfrds/glideboard/issues/4) produced [`board` and `boardview` v0.1.0](docs/board.md#original-transfer). Both point to [`271d425`](https://github.com/hmdfrds/glideboard/commit/271d425da746230e1de567723644f070d595e70a). [#20](https://github.com/hmdfrds/glideboard/issues/20) separates cancellation and release. Use the [external consumer](docs/board.md#check-a-pinned-consumer) to check the tag. The application owner handles [adoption in #5](https://github.com/hmdfrds/glideboard/issues/5).

The `0.1.1` patch for [#72](https://github.com/hmdfrds/glideboard/issues/72) adapts the [table heading fix](docs/table-headings.md) to `Held.style`. [Workspace #335](https://github.com/hmdfrds/workspace/issues/335) owns the original application migration.

For Blood 0.0.25, use the [paired package guide](docs/board.md#use-the-released-packages). [#138](https://github.com/hmdfrds/glideboard/issues/138) tracks the v0.1.2 tag, full commit, package hashes and fresh installation. For v0.1.3, check [#174](https://github.com/hmdfrds/glideboard/issues/174) for the verified commit, hashes, fresh installs and published tag before adopting it. Read the [caller changes](docs/board.md#upgrade-from-v012) first.

## Board transfer

Keep `pkg/board` and `pkg/boardview` here. Use a new tag for later changes. The experimental `.glide` programs have a separate lifecycle.

```mermaid
flowchart LR
  T["#2: two tiny packages from a private repository"] --> F["#4: take the code, free it from look and desk"]
  F --> V["tag v0.1.0"]
  V --> P["#72 · 0.1.1 table headings"]
  P --> R["#138 · 0.1.2 on Blood 0.0.25"]
  R --> S174["#174 · 0.1.3 paired caller checks"]
  S174 --> W["#5 · Host adoption"]
  V --> A["#6 own window, #7 large boards, #8 does an AI change it with one line"]
  I["#3: visual language, illustrated proposal and trials"]
```

## The transfer commit is known

On 26 December 2026 [the comment in #4](https://github.com/hmdfrds/glideboard/issues/4#issuecomment-8087499806) named
[`dd6e84b` of Workspace](https://github.com/hmdfrds/workspace/commit/dd6e84bf7733117fc01f2c9ec1a654031a5613b6), the merge of `94-answer`.
Use that exact commit for `pkg/board` and `pkg/boardview`. Further board fixes belong in Glideboard.

The private package trial in #2 and design in #3 are complete. All ten files of the original reader transferred intact before the package version and description changed. The nine source and test files are unchanged.

### Design update · 26 December 2026

Firda asked for a new visual language beyond software and diagrams, approved invented examples and confirmed Blood.
Start with the [illustrated proposal](docs/design/README.md), the [council record](docs/design/council.md) and
[the proof and limits](docs/design/evidence.md). These cover the design part of #3. The earlier examples request is settled.
The [light and dark study](docs/design/appearance.md) records the proposals. The native viewer and CLI implement Light and Dark, with Auto reading a caller hint. The [review record](docs/design/review.md) lists completed work and checks that still need a run.
Four council rounds concluded. The [five final reviews](docs/design/review.md#final-review-after-round-4) supported the [in-memory gauge](docs/design/plan.md#first-test-in-memory-then-in-a-host), now covered by the [Blood editor tests](pkg/glide/edit_tests.blood).
The [delivery plan](docs/design/plan.md) separates this work from the package move.
No syntax change is required for the v0.1.0 extraction.

## What you get

| Package | What | Stands on |
|---|---|---|
| `pkg/board` | the text into boxes, arrows and scenes (`read`), their places (`place`), the curves (`route`), one line changed (`write`), two texts as one picture (`compare`) | Blood's `diff` only |
| `pkg/boardview` | draws it small and large, glides, answers the mouse, gives out edits | `board` and Blood's `ui` |

It can do more than the issues say, for they were written on 2026-12-25. New since then: old and new in one picture, a click on a name lights its box, a box handed to the chat, lines that cannot be read with their reason, a board inside of a box, less movement, a picture in an answer.

## What ties it to Workspace

The source previously relied on these parts of Workspace.

- **Colours:** `look.Theme.palette()` with `ink: Tones` (page, raised, side, active, line, quiet, soft, ink, accent, red, green, cyan, pink, yellow, orange, blue) and `calm` (nothing moves by itself).
- **Letter sizes:** `look.CODE`, `look.SMALL`.
- **Four functions:** `button`, `say`, `in_rows`, `icon`. The 29 signs of a card are in `colors.blood` already.
- `code_words` previously took `look.Tones`. The editor uses it to colour code.
- `small` and `large` previously required `look.Theme`.

Callers now pass `Held.style` for colours, sizes and `calm`. Use `style.ink` for `code_words`. [The board guide](docs/board.md) shows the mapping and the two matching captures.

## What must not break

Workspace calls these. Change one only together with #5:

- `State.of`, `State.both`, `State.take`, `State.stay`, `State.light`, `State.grown`, `State.photos`, `State.links`, `State.on` (gives `Out`)
- `State.high` (how high at this width), `small`, `large`
- Forward `Msg.Cancel` and `Msg.Escape` to `State.on`. See [cancellation and release](docs/board.md#cancellation-and-release) before adopting the packages.
- `Photo`, `Held`, `Msg`, `Out`, and of `board`: `read`, `edited`, `both`, `differs`, `Board.names`, `Board.find`

Who calls them, without tests: in `app` `boards`, `links` and `window`, in `pkg/editor` `blocks`, `album`, `editor` and `sheet`, in `pkg/wiki` `boards` and `seen`, and `pkg/chat/chat.blood`.

Rules that cost something to find out:
- **The text is the only truth.** The window writes one line into the newest text of the file, never its whole text over it. The trial did, and lost what an AI wrote in the same moment.
- **Routes:** `near_dots` in `pkg/board/route.blood` took 100 boxes and 200 arrows from 163 ms to 5.6 ms (release build, no window, no real letters). Keep a test of that size.
- **Red and green mean gone and new** in a compared board, so all boxes lose their own colours there.

## What is not known

- Appearance and interaction inside the adopted application (#5). The isolated caller built and passed 199 tests after the style conversion and the [Escape test update](docs/board.md#adapt-an-existing-host). The fictional Light and Dark captures matched the originals.
- Whether an AI really changes a board with one line (#8). Workspace's #94 had the same trial as "part D". It is yours now, so that it is not done twice. What the AI is told today stands in `app/assistant.blood` of Workspace (`ABOUT_FILES`, the part about `login.board`). It costs many small AI runs: tell Firda the number first.
- A real mouse, and a large board in a real window (#7).
- Screenshots in an inner board are only seen from inside it. Nothing glides from a box into its room. Closed group names now shrink to 8 points before clipping. [#9](https://github.com/hmdfrds/glideboard/issues/9) tracks wrapping a long name to two lines.

## Where to read

In Workspace, branch `records` (on this PC: `C:/Users/Firda/Projects/my-enterprise-production-workspace`):
- `docs/design/modules/wiki-board.md`: the design, the options, the states, the tests that would break it. **Read this first.**
- `docs/design/modules/page-blocks.md`: how a page shows a board.
- `docs/design/modules/diagram-repo.md`: who does what.
- `docs/design/trials/wiki-board`: a window to try, `Open the board.cmd`. Its source, `boardapp`, is on the branch `trial-board` (59620e5): the begin of #6.

For comparisons use the [named commit](#the-transfer-commit-is-known). Follow the other repository's worktree rules. Keep its existing checkouts with their owners.

## Working on this PC

- Put [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) first on the command path for the queued process. Keep the older installation for historical comparisons.
- **Every run of the compiler goes through the line of this PC**, one core, 30 minutes at most:
  `python C:/Users/Firda/Projects/games/.wt/salt-of-the-house-83-cool/tools/cool.py --desk --minutes 10 --memory 3 -- blood test`
  with `BLOOD_JOBS=1`, `BLOOD_THREADS=1` and `BLOOD_CC=C:/Users/Firda/Projects/games/tools/LLVM-20.1.8/bin/clang.exe`, and the `bin` of Blood in `PATH`.
- Blood on Windows also needs `lld-link.exe`. The [design probes](docs/design/evidence.md#running-blood-on-this-pc) list the process-local setup that worked on this PC. Finding Visual Studio's `link.exe` alone left all native tests unexecuted.
- Pictures without a window: `<program>.exe --headless-render out.png --frames N`.
- The house rules are those of Workspace's `AGENTS.md`: one branch for one piece of work, merged and cleaned up when its tests pass; a picture in every pull request and issue; proof for claims; no attribution lines; made-up samples only; plain and short words.
- Every idea, to-do and result that was accepted is a line in an open issue here, ticked when it is done.
