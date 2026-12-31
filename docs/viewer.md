# Explore a drawing

The native viewer reads a `.glide` file once. Drag a ring or use the step buttons to try a value. Compare it with the source, then reset. Your changes stay in memory.

![Gull Point at high water. The tide reads 4.5 m, 2.5 m higher than the source.](design/pictures/harbour-dark.png)

The [source for Gull Point](../examples/harbour.glide) gives the water, the grip and the caption the same name, `tide`. At 2 m the surface is at y = 108. At 4.5 m it is at y = 88. The pier disappears beneath the water because the sea is drawn later in the frame. Both readings are fictional.

## Build and run

Use Blood 0.0.28 from the root of the repository. The native UI needs a supported desktop backend, Clang and a native linker. Windows is the platform checked here. On the shared machine use the [one-core queue](../HANDOFF.md#working-on-this-pc) for each compiler or rendering command.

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

While you [drag a gauge](gauge-drag.md), the header shows the current number. The entire active drawing updates. A different grip can replace a previous trial in that drawing. Captions, controls and other panels keep their values from the start of the drag. Release to update them and let the text wrap.

In the accessibility tree a drawing with a ring to drag is a described group. Every other frame is one image with its description as the name. A pinned drawing is always such an image and is described as the pinned source.

Tab and Shift+Tab move among visible controls. Enter or Space activates a button. On a step control, use the Left and Right arrows. Page Up and Page Down scroll to controls outside the viewport. Escape during a drag restores the value from before the press. Otherwise Escape clears the trial. It also lets go of a button that you still hold, so releasing it does nothing. A cancelled pointer, lost focus or resize interrupts an active drag.

![A pinned source beside a trial. Only east changes from 5 m to 4 m.](design/pictures/gauges-compare.png)

For a text reading, use `glide inspect examples/twin-gauges.glide --scene later --preview east 4 --text`. For structured data, drop `--text`. The [agent guide](../AGENTS.md) shows how to propose a precise source change.

## Choose a reading

The [canal lock](../examples/observations/lock.glide) has two rows at the same water level. Pick `wait` to see the boat while both gates are shut. Next selects `go`. The upper gate opens, the clock advances a minute and the ring moves along the plot. The boat stays level.

```sh
./glideview.exe examples/observations/lock.glide --pick now wait
./glideview.exe examples/observations/basil.glide --pick visit last --theme dark
```

![A lock with both gates shut. The four-minute reading is selected and the viewer lists all four keys.](design/pictures/lock-wait-native.png)

Use the list below the drawing to choose by key. Activate **Previous** or **Next** to move in source order. The two buttons wrap at the ends. When either button has focus, Left or Up selects the previous row and Right or Down selects the next. **Reset** or Escape returns to the key declared in the file, even after opening with `--pick`. As in a drawing, Escape lets go of a held button. Page Up and Page Down scroll the reading. Choosing a row brings the drawing back into view.

The [numbers at the ends of the plot](plot-axes.md) give the range of time and level. The ring identifies the chosen point. A shared position can mean exactly equal measurements or different values rounded to the same position. The viewer distinguishes these in words and keeps every key. A point beyond the domain or too close to a frame edge is omitted, with its reading and reason still available. The canvas accepts no input. Each drawing is one image in the accessibility tree, named by its frame number and the reading. The axes and notices are in the name of a plot only. Buttons carry the key, units, fields and any notice. A long key can appear beside a numbered button. A narrow row can show only the numbers until selected.

The [observation format](observations.md) accepts `--pick`, theme and display options. A scene, comparison or value preview is invalid. Use [the CLI](read-observations.md) for a complete text reading or the underlying source spans.

## Compare prints

The [Night Garden source](../examples/composition/garden.glide) draws one petal in three arrangements. It has no table. At a wide size, compare the three prints across a row. At 320 pixels, use Page Down and Page Up to follow the stack. The colour list below the series names each ink and gives its exact RGB value, even when two printed colours look alike.

```sh
glideview examples/composition/garden.glide --width 960 --height 820
glideview examples/composition/garden.glide --theme dark --width 320 --height 800
glideview examples/composition/wheels.glide --pick exhibit dune --theme dark
```

![Three prints in the native viewer. The same petal becomes narrower as the number of petals increases.](design/pictures/garden-native.png)

[Wide in Dark](design/pictures/garden-dark-native.png) · [Stacked at 320 pixels](design/pictures/garden-narrow-native.png) · [Trace one of the tips in the CLI](inspect-composition.md#find-the-second-tip)

The [wind wheels](../examples/composition/wheels.glide) use the same commands with a table. Select `kiln` and `dune` in turn. Both have eight vanes. The location and reach change. Choose `reed` for five vanes and `pier` for twelve. The [observation controls](#choose-a-reading) keep the named choice as the theme changes. Reset restores the authored `kiln` entry. The page and controls follow the theme. Colours specified as RGB keep their written values.

![The South dune wheel on its stand. The selected exhibit has eight vanes and a recorded reach of 52 cm.](design/pictures/wheels-dune-native.png)

[Reed bank](design/pictures/wheels-reed-native.png) · [North pier on a narrow screen](design/pictures/wheels-pier-native.png)

The [host order test](host-order.md) shows where the single stroke stream matters.

A composition is read-only. Each frame has its own clipped canvas. The accessibility tree has it as one image. Its name gives the reading and the words of every label, so the painted labels are not in the tree again. The name of a preview starts with that word. The element around the canvas carries the frame's actual ground colour. This lets the text renderer smooth the edge of a letter against that ground, even when the window theme changes. A stroke or disc uses one slot, and a label uses one slot for its opaque backing. An arrow uses six. The ground needs one too. Up to 255 marks without an arrow fit in a single frame. The viewer checks the shared [label placement and contrast](inspect-composition.md#compare-the-printed-result) and measures text with the native font. If one frame fails, the viewer explains the problem and offers the reading. For a frame with too many marks it names `glide render`, which has no such limit. A requested PNG then fails with the same reason and without writing a partial series. A successful PNG records the viewport. It can omit content farther down a scrollable page.

## Step through a model

For a model with a named interval, [preview a nearest setting](preview-question.md). Press Escape to return to the starting value, even when you chose a different value at startup.

Try [Sable Bay](accounts.md#keep-the-leg-and-switch-speakers) to change speakers while keeping the same leg of a journey selected.

```sh
glideview examples/composition/crank.glide --sample angle 37 --width 960 --height 816 --theme dark
glideview examples/composition/turntable.glide --sample cue 30 --width 320 --height 592 --theme dark
```

![The crank in the native viewer. The pin and the shoe are joined by the same five-unit rod at 37 degrees.](design/pictures/crank-37-native.png)

[Zero degrees on a narrow screen](design/pictures/crank-0-native.png) · [Stage lantern at 30 degrees](design/pictures/stage-30-native.png) · [Stage lantern at 90 degrees](design/pictures/stage-90-native.png)

A [model](models.md) names one input and its exact step. Each action evaluates one requested pose. Nothing advances by itself. Use the same [sample option as the CLI](inspect-models.md). The value has no unit on the command line. Read the declared unit with the drawing.

| Action | Result |
|---|---|
| Less or More, shown as − or + on a narrow screen | Move by one step and stop at each limit. |
| Left or Down with either step button focused | Choose the preceding value. |
| Right or Up with either step button focused | Choose the following value. |
| Home or End with either step button focused | Request the first or last value. |
| Reset input | Restore the declared input. Leave any selected record in place. |
| Reset in the row controls | Restore the declared record. Keep the current input. |
| Escape | Return from a preview, stop a search or close its answer. With no comparison active, restore both declarations. A button that you still hold does nothing on release. |

For the [crank](../examples/composition/crank.glide), the source opens at 90°. A temporary input of 37° starts there, with the declared 90° still available through Reset input. Change the theme to see the semantic colours on the other ground.

If the requested pose cannot be calculated, the viewer explains the reason and keeps the previous input, picture and reading. To reproduce the refusal, change `let rod = 5` to `let rod = 2` in a copy, launch with `--sample angle 0`, then request 90° with Reset input. At zero the short rod reaches the track. At 90° it cannot. A startup request with no valid pose fails. A failed request cannot create a still.

[Simulated input tests](../cmd/view/model_tests.blood) check focus, independent resets and recovery. [Native image checks](../tools/check_sampling_view.py) compare positions to the inspection and to independent geometry. Physical input and speech still need [a person at a device](https://github.com/hmdfrds/glideboard/issues/25).

## Themes and stills

`--theme auto` follows the caller’s `GLIDE_THEME=light` or `GLIDE_THEME=dark` hint. Without a recognized hint it chooses Light. The tested Windows backend does not supply an operating system preference. Both renderers share six [colour roles](../pkg/glide/theme.blood). The source and trial have words, numbers and explicit differences as well as colour. The viewer uses immediate transitions.

Use [`glide render`](cli.md#render-one-scene) for a labelled SVG of one state with selectable text. To capture the full viewer instead, choose a new PNG path.

```sh
./glideview.exe examples/twin-gauges.glide --scene later --preview east 4 --compare --theme light --width 1120 --height 784 --headless-render comparison.png --frames 2
```

Capture uses a 1× surface. It presents one frame by default or up to ten with `--frames`. It does not poll scripted input. An existing file, including another writer’s new file, is never opened for replacement. An I/O failure after exclusive creation can leave an incomplete new file. Check the exit status before using a capture.

When a drawn view cannot be saved as a picture, the command ends with exit 3 and says what to do next. A view without a picture ends with exit 1 and its own reason. When the picture was not finished, run the same command again. Only a file that could not be saved asks for another path. The [four reasons](../cmd/view/capture.blood) and [their tests](../cmd/view/capture_tests.blood) stand together, because one common sentence used to blame the path every time ([#236](https://github.com/hmdfrds/glideboard/issues/236)).

## Scope

For `glide 1` the viewer accepts at most 16 panels, six drawing frames, 32 bindings, 32 graph links, 64 things of a [graph with words or groups](graph-groups.md#in-the-viewer) and 4,096 bytes of expanded captions and words per state. The lists of its graphs may draw 8,192 bytes, for a link repeats the words of its ends. The viewer refuses a document, scene or step that passes one of these limits, and names it. A canvas allows 256 strokes. A grip needs three. A drawing that the viewer cannot fit has a message in its place, which points to the text and the SVG. An unavailable frame has no interactive target. Complex chains fall back to one readable row per edge.

Observations allow [up to eight frames and 64 rows](observations.md). Each visible sample needs three strokes including its outline. The selected one adds two more. A frame that exceeds the canvas budget shows a message in its place. Its row choices and text stay available.

The [visual checks](visual-checks.md) cover the native renderer and exports. Simulated input and an accessibility tree cannot establish how a physical mouse or screen reader behaves. Loading a document grants no network access, model calls, save privileges or background file monitoring.
