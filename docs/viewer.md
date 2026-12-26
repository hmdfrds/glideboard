# Explore a drawing

The native viewer reads a `.glide` file once. Drag a ring or use the step buttons to try a value. Compare it with the source, then reset. Your changes stay in memory.

![Gull Point at high water. The tide reads 4.5 m, 2.5 m higher than the source.](design/pictures/harbour-dark.png)

The [source for Gull Point](../examples/harbour.glide) gives the water, the grip and the caption the same name, `tide`. At 2 m the surface is at y = 108. At 4.5 m it is at y = 88. The pier disappears beneath the water because the sea is drawn later in the frame. Both readings are fictional.

## Build and run

Use Blood 0.0.21 from the root of the repository. The native UI needs a supported desktop backend, Clang and a native linker. Windows is the platform checked here. On the shared machine use the [one-core queue](../HANDOFF.md#working-on-this-pc) for each compiler or rendering command.

```sh
blood pkg fetch
blood build glideview.main -o ./glideview.exe
./glideview.exe examples/harbour.glide
./glideview.exe examples/harbour.glide --preview tide 4.5 --theme dark
./glideview.exe examples/twin-gauges.glide --scene later --preview east 4 --compare
```

Use `glideview --help` for the flags. The default window is 960 × 720. The initial `--width` and `--height` accept whole numbers from 320 to 1600.

## Controls

| Action | What happens |
|---|---|
| Scene button | Cycle through the base and the named scenes. A new scene starts from its own source values. |
| Compare | Pin the selected source next to the trial or above it on a narrow page. Unpin keeps the trial. |
| Minus or plus | Change one input by its declared step. Trying a different input replaces the previous trial. |
| Drag a ring | Start within 14 points of a single grip. The original grab offset is preserved. Releasing keeps a trial. Overlapping hits are ignored. |
| Reset | Clear the trial and unpin. The selected scene stays open. |
| Theme | Cycle through Auto, Light and Dark. The document bytes stay unchanged. |

Tab and Shift+Tab move among visible controls. Enter or Space activates a button. On a step control, use the Left and Right arrows. Page Up and Page Down scroll to controls outside the viewport. Escape during a drag restores the value from before the press. Otherwise Escape clears the trial. A cancelled pointer, lost focus or resize interrupts an active drag.

![A pinned source beside a trial. Only east changes from 5 m to 4 m.](design/pictures/gauges-compare.png)

For a text reading, use `glide inspect examples/twin-gauges.glide --scene later --preview east 4 --text`. For structured data, drop `--text`. The [agent guide](../AGENTS.md) shows how to propose a precise source change.

## Themes and stills

`--theme auto` follows the caller’s `GLIDE_THEME=light` or `GLIDE_THEME=dark` hint. Without a recognized hint it chooses Light. The tested Windows backend does not supply an operating system preference. Both renderers share six [colour roles](../pkg/glide/theme.blood). The source and trial have words, numbers and explicit differences as well as colour. The viewer uses immediate transitions.

Use [`glide render`](cli.md#render-one-scene) for a labelled SVG of one state with selectable text. To capture the full viewer instead, choose a new PNG path.

```sh
./glideview.exe examples/twin-gauges.glide --scene later --preview east 4 --compare --theme light --width 1120 --height 784 --headless-render comparison.png --frames 2
```

Capture uses a 1× surface. It presents one frame by default or up to ten with `--frames`. It does not poll scripted input. An existing file, including another writer’s new file, is never opened for replacement. An I/O failure after exclusive creation can leave an incomplete new file. Check the exit status before using a capture.

## Scope

The viewer accepts at most 16 panels, six drawing frames, 32 bindings, 32 graph links and 4,096 bytes of expanded captions per state. A canvas allows 256 strokes. A grip needs three. The viewer refuses a drawing it cannot fit and offers a text or SVG alternative. An unavailable frame has no interactive target. Complex chains fall back to one readable row per edge.

The [visual checks](visual-checks.md) cover the native renderer and exports. Simulated input and an accessibility tree cannot establish how a physical mouse or screen reader behaves. Loading a document grants no network access, model calls, save privileges or background file monitoring.
