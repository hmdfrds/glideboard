# Embedding the existing board

Use [`pkg/board`](../pkg/board/) for `.board` text, layout, routing, comparisons and edits. [`pkg/boardview`](../pkg/boardview/) measures and draws a board and converts input into messages. Neither package reads a file. The [Glide 1 programs](cli.md) use a separate reader.

## Pass the same style to layout and drawing

```blood
let s = boardview.State.of(text)
let style = boardview.LIGHT.style()
style.calm = true
let held = boardview.Held { style }
let h = s.high(mut v, wide, tall, held)
boardview.small(mut v, s, wide, h, held)
```

Use this inside a draw function with a `ui.View<boardview.Msg>`. For an ongoing session store `s` in the host and pass it to the view each frame. The [caller fixture](../tools/board_consumer/capture.blood) demonstrates a complete headless draw.

- `Held {}` defaults to the adjusted dark colours, 14-point labels and notes and 13-point small text. `DARK.style()` and `LIGHT.style()` resolve the two palettes. For a host theme pass its **already adjusted** colours directly as `Style.ink`, set `code` and `small` in points and propagate `calm`. Pass `style.ink` to `code_words`. Keep sizes consistent between measurement, layout and nested previews.
- [`Tones`](../pkg/boardview/style.blood) holds 16 RGB values. Map page, raised, side, active, line, quiet, soft, ink, accent, red, green, cyan, pink, yellow, orange and blue by name. The host owns the preference and the scene's motion policy. For reduced motion set `calm` and request `ui.MotionPref.Reduced`.
- Use `s.photos()` and `s.links()` to discover local references. A host must decide which resources it may load. Supply the allowed results via `Held.photos` and `Held.boards`. A nested preview stops after one level.

## Route input and review edits

```mermaid
flowchart LR
 A[Latest board text] --> S[State]
 S --> M[Measure and draw]
 M --> I[Input message]
 I --> H[State.on]
 H --> N[Selection or view change]
 H --> E[Write request]
 E --> R[Host checks the current source]
 R -->|Conflict| A
 R -->|Accepted| C[Conditional commit and read back]
 C --> A
```

The [three host calls](../README.md#embed-a-board-in-a-blood-application) stay the same. `s.on(move msg)` can return no outward action, `Open`, `Close`, `Ask`, `Enter` or `Write`. An edit may already be visible in `s.text` before it is saved. Treat `Write` as intent. A host with the required permissions can use `board.edited` on verified current text, then commit conditionally. On a conflict show the latest content and require a fresh decision. Never replace a file with an old copy of `s.text`. [#6](https://github.com/hmdfrds/glideboard/issues/6) tracks a separate window and real concurrent edits.

## What moved

The source is [Workspace at dd6e84b](https://github.com/hmdfrds/workspace/commit/dd6e84bf7733117fc01f2c9ec1a654031a5613b6). The nine reader source and test files are unchanged. The manifest adds a version and updates the description. The view replaces the previous theme service, four view helpers and test harness with local code and Blood's UI. No host pages, projects, data or application services moved.

![Light. Seed, Nursery tray and First leaf joined by arrows labelled plant and grow.](design/pictures/board-light.png)

![The same board on dark surfaces with identical card and arrow positions.](design/pictures/board-dark.png)

These are the transferred view's **Now** scene, 880 × 472 at 1× on Windows. We also rendered the same source in the pinned original with its own theme service. Each pair of PNGs was byte-identical, so the gallery stores one copy per pair. A separate negative control hardwired the dark fills. The assertion expecting two caller-coloured cards failed with `0 != 2`.

| Theme | SHA-256 before and after |
|---|---|
| Light | `20508cc7f05fffef6c22dc2a6b5673374d8f62d5159e45d8b36bc016f308f2b4` |
| Dark | `dd3eb7ac81589197b497ee8d8eeacfa6d60d6ef000b8246c2169ec5db62b68c0` |

## Check a pinned consumer

Use Blood 0.0.21, a configured Git client with read access, Clang and a native linker. On the shared PC place the following command inside the [one-core queue](../HANDOFF.md#working-on-this-pc). Replace `COMMIT` with the complete 40-character candidate commit already pushed to GitHub. Use only a reviewed commit you trust. The check builds and runs its code.

```sh
python tools/check_consumer.py COMMIT
```

The check starts outside the workspace with an empty package cache. [Its manifest](../tools/board_consumer/package.blood.in) names only `boardview` from Glideboard. The sibling `board` must resolve at the same commit, together with Blood's `ui` and `diff` dependencies. The exercise checks the lock before building, runs an external edit and scene test, compares both PNGs and checks the lock again offline. Different fonts or rendering backends can affect the byte comparison. Investigate a mismatch before replacing a reference.

Once the tag exists, append `--tag` and keep the expected commit unchanged. This also checks the requested tag and resolved revision. A host naming both packages directly should pin both to the same reference. Its direct `board` edge needs no `allow_ffi`. Use explicit allowances only where required by the dependency paths in that host.

Follow [#4](https://github.com/hmdfrds/glideboard/issues/4) for the release, [#20](https://github.com/hmdfrds/glideboard/issues/20) for cancellation and [#5](https://github.com/hmdfrds/glideboard/issues/5) for the separate application migration.
