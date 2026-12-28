# Reading the pictures

These are captures from the **Blood viewer** and SVG files from **`glide render`**. All inputs are fictional. The [design gallery](design/README.md) also contains studies for features outside this build.

![The source shows an exposed pier. The trial shows it submerged, the gauge moved up and the caption changed.](design/pictures/gull-point-dark.png)

## What to look for

| Drawing | Input and expected result | Inspect the actual output |
|---|---|---|
| [Gull Point](../examples/harbour.glide) | Change `tide` from 2 m to 4.5 m. The water and grip move from y = 108 to 88 in the drawing. The pier at 90–94 disappears. The caption and reading agree. | [Light comparison](design/pictures/gull-point-light.png) · [Dark trial](design/pictures/harbour-dark.png) · [Flood scene SVG](design/pictures/harbour-flood.svg) |
| [Two gauges](../examples/twin-gauges.glide) | In `later`, lower east from 5 m to 4 m. West stays at 1 m. At zero, the east bar disappears and the grip stays visible. | [Compare](design/pictures/gauges-compare.png) · [Zero at 320 px](design/pictures/gauges-zero.png) · [Zero SVG](design/pictures/gauge-export.svg) |
| [Sprout](../examples/shoot.glide) | Set `height` to 7 cm. The tip and upper end of the stem rise together. | [Source and trial](design/pictures/shoot-compare.png) |
| [Weaving](../examples/loom.glide) | Follow the order of the arrows on a smaller screen. | [Light, 720 px](design/pictures/loom-light.png) · [Dark, 320 px](design/pictures/loom-dark.png) |
| [Canal lock](../examples/observations/lock.glide) | Choose `enter` and `wait`. The water and boat rise 102 drawing units. `go` keeps the height and changes the gate reading. | [Enter in Dark](design/pictures/lock-enter-native.png) · [Wait in Light](design/pictures/lock-wait-native.png) · [Go at 320 px](design/pictures/lock-go-native.png) · [Wait as SVG](design/pictures/lock-wait.svg) |
| [Basil](../examples/observations/basil.glide) | Open `week` and `last`. The stem and plotted point move together. | [Day 7](design/pictures/basil-week-native.png) · [Day 14 at 320 px](design/pictures/basil-last-native.png) |
| [Night Garden](../examples/composition/garden.glide) | Count six, ten and sixteen petals. The host colours change while the authored ink stays the same. | [Native series](design/pictures/garden-native.png) · [Native stack](design/pictures/garden-narrow-native.png) · [Light at 960](design/pictures/garden-light-960.svg) · [Dark at 320](design/pictures/garden-dark-320.svg) · [Inspect one tip](inspect-composition.md) |
| [Wind wheels](../examples/composition/wheels.glide) | Select `dune`. The drawing has eight vanes. The same count at `kiln` has a different site and measured reach. | [South dune at 960](design/pictures/wheels-dark-960.svg) · [Native at 960](design/pictures/wheels-dune-native.png) · [North pier at 320](design/pictures/wheels-pier-native.png) |
| [A one-token edit](../examples/gauges.glide) | Try the proposed change on `later` before accepting it. | [5 m beside 4 m](design/pictures/edit-result.png) · [Edit protocol](cli.md) |

## Reproduce the first comparison

[Build the viewer](viewer.md#build-and-run) and [CLI](cli.md) with Blood 0.0.21. Run from the repository root. Choose a **new** PNG path. The second command writes the [SVG bytes](cli.md#render-one-scene) to standard output.

```sh
./glideview.exe examples/harbour.glide --theme dark --preview tide 4.5 --compare --width 1240 --height 566 --headless-render comparison.png --frames 2
./glide.exe render examples/harbour.glide --scene flood --width 960 --theme dark
```

The PNG compares the base with a temporary change. The SVG uses a separately authored scene with the same water level. Comparing them checks two different ways to reach that reading.

## How the results were checked

- On Windows at 1× with software rendering, 33 samples in six native captures matched the expected colours. In both 1240 × 566 comparisons the grip centres at (375, 382) and (829, 350) were coral. The point at (302, 369) was paper. Its counterpart at (756, 369) was teal. In the 320 × 1020 zero trial both centres, (133, 346) and (259, 322), were coral. The empty east bar at (106, 342) was paper and the west bar at (200, 335) was ink. Coordinates count from the upper left.
- One offline Chromium run loaded 34 SVG exports as images and inline drawings. All 213 measured text boxes fit the page. Cases included punctuation, long words, mixed scripts and a caption resembling markup. This checks page bounds with the installed fonts. Other fonts can change line widths, and a bounding box alone cannot prove a translation reads correctly.
- [Native print checks](../tools/check_print_view.py) compare pixels with the CLI trace. They exercise ordered concentric discs, curved petals, backed labels and selected counts. Compare the ink inside each fixed print across themes while leaving room for antialiasing at its outer edge.
- [Native observation checks](../tools/check_rows_view.py) decode PNG samples from the compiled viewer. They compare the water, hull, dots and cue to the coordinates from `glide inspect`. Tests include [two keys on one dot](design/pictures/lock-tie-native.png), [a point outside the axis](design/pictures/lock-clipped-native.png), a point cut off by the frame and a small neighbour on the ring. In [a deliberately compressed plot](design/pictures/rounded-native.png), two equal measurements and a third value 0.001 m away land at the same spot. The notices distinguish the two cases and the list keeps all three keys. [Viewer tests](../cmd/view/rows_tests.blood) send simulated input and inspect focus and accessible names.
- [Label boundaries](label-edges.md) compare native and SVG output at 11 and 128 display units. Include the smaller and larger neighbouring source sizes in both themes.
- [Repeatable checks](../tools/verify.py) exercise state transitions, view limits, input cancellation, XML parsing, expected coordinates, accessible labels, unrelated values, source bytes and exclusive PNG creation. The browser run and pixel samples above were separate checks.
- Controls give the scene, units, current value and change in words or numbers. The grip has an outline. The SVG exposes a title, description and selectable text. Physical keyboard, mouse, focus changes and screen reader use still need a human trial.

## Fixed artwork inside the page

[Reed Mill](weave.md) shows the same fixed print in two host palettes. Compare the changes to one crossing with the monochrome and missing-stripe controls.

[Host order](host-order.md) compares native pixels after two equal-length histories and checks input ownership separately.

## Sampled drawings

[The slider and the lantern](inspect-models.md) use the same model reader. The test checks the two lengths, the branch and all 361 poses. It also checks the lantern on both sides of its maximum. [Compare native captures](viewer.md#step-through-a-model) with the same selected inputs.

## Optional readings

[The tide pool guide](missing.md) shows three counts, with gaps in different columns. The number of painted arms comes from the selected record.

## Decisions

[The lock log and crossing register](conditions.md) change the picture and sentence together. The tests distinguish missing evidence, an explicit omission and a negative answer.

## Theme contrast

[The SVG checks](../tools/check_svg.py) measure relative luminance against each palette’s paper. Values are contrast ratios to 1, rounded to two decimals.

| Theme | Ink | Teal | Moss | Gold | Coral |
|---|---:|---:|---:|---:|---:|
| Light | 13.32 | 6.19 | 5.95 | 5.61 | 6.09 |
| Dark | 13.99 | 9.77 | 9.55 | 9.65 | 8.62 |

These numbers apply to the listed pairs. Arbitrary overlapping artwork, viewer chrome and custom colours need separate checks. [Auto](viewer.md#themes-and-stills) uses the caller's hint and defaults to Light.
