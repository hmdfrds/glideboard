# How the README examples work

The [front page](../README.md) starts with a question a reader can check by counting. An earlier canal-lock example showed two readings at the same water level. To see why those readings mattered, a new reader had to understand the gates first. The lock remains a useful [example of selection by name](read-observations.md).

The tray shows what one centimetre changes, the pipeline shows two jobs sharing a clock, and the café reuses one place setting. The three-line graph gives a first edit that needs no coordinates. If a first-time reader cannot predict the change or reproduce it, compare opening with the small graph instead. The examples are fictional. The renderer draws the layouts the author supplied.

## Choose a view

For these illustrations the [desktop viewer](viewer.md#build-and-run) reserves one of 256 drawing slots for the background. That leaves **255 marks per frame**. Widening the window cannot raise the limit. In a 1000 × 760 interactive window, June Bakery and Supper show their reading, and in place of the drawing the advice to export it with `glide render`. The `--width` and `--height` options each accept whole numbers from 320 to 1600. If a frame has more than 255 marks, a headless capture fails without writing a PNG. Use the [SVG commands below](#reproduce-the-figures) to see the full artwork in a browser.

| Illustration | Marks in its frame | Where to see it |
|---|---:|---|
| June Bakery | 545 at 50 or 51 cm, 552 at 49 cm | [Open the 50 cm tray](design/pictures/readme/bakery-light.svg) |
| Supper | 427 | [Open the seating plan](design/pictures/readme/supper-light.svg) |
| Pipeline | 64 at 6 (default), 11 or 12 minutes | [Open the timeline](design/pictures/readme/pipeline-light.svg) or try it on desktop |

To check a count, use [full inspection](cli.md#discover-commands) and read `mark_count` for each frame. A focused inspection with `--at` filters the list of marks. `mark_count` still gives the total for that frame. Mark count is one of several [desktop checks](viewer.md). For a first interactive drawing, [try the tide at Gull Point](viewer.md#build-and-run).

## Check the boundary

| Source | Change | What to look for |
|---|---|---|
| [Bakery](../examples/readme/bakery.glide) | Sample depths of 49, 50 and 51 cm | At 49 the row overhangs by 1 cm. At 50 it fits exactly. At 51 there is 1 cm to spare. Only the first of these three shows the warning. |
| [Pipeline](../examples/readme/pipeline.glide) | Set browser time to 12, 11 and 6 minutes | The finish is at minute 15, 14 and 14. At 11 the two suites finish together. The saving always compares with the 12-minute browser run. |
| [Jobs](../examples/readme/jobs.glide) | [Add lint](../examples/readme/jobs-lint.glide) | Five nodes and five arrows become six nodes and seven arrows. The build and finish remain shared. |
| [Supper](../examples/readme/supper.glide) | Compare two rows with one row | Count ten and fourteen exposed edges. The author places a setting on each one. |

For a tray 49 cm deep, [the calculation](../examples/readme/bakery.glide#L4-L10) gives an overhang of 1 cm. The same test controls the warning arrows, message and words. The area argument on the front page explains why no other arrangement holds ten boxes at this depth. The model only tests the drawn arrangement.

The drive allows whole centimetres from 48 to 51. With `--sample depth 49.5`, expect an `off_grid` diagnostic and no SVG. Use [inspection](inspect-models.md) to distinguish that error from a valid drawing where the boxes overhang.

## Reproduce the figures

[Build the CLI](cli.md) at the same revision as the examples. On the shared PC, follow the [one-core queue](../HANDOFF.md#working-on-this-pc). Run the commands from the repository root in Windows Command Prompt. Use fresh output names because redirection replaces existing files. Compare the outputs with the [saved SVGs](design/pictures/readme/).

```bat
.\glide.exe render examples/readme/bakery.glide --theme light --width 1000 > bakery-light.svg
.\glide.exe render examples/readme/bakery.glide --theme dark --width 1000 > bakery-dark.svg
.\glide.exe render examples/readme/pipeline.glide --theme light --width 1000 > pipeline-light.svg
.\glide.exe render examples/readme/pipeline.glide --theme dark --width 1000 > pipeline-dark.svg
.\glide.exe render examples/readme/jobs.glide --theme light --width 820 > jobs-light.svg
.\glide.exe render examples/readme/jobs.glide --theme dark --width 820 > jobs-dark.svg
.\glide.exe render examples/readme/supper.glide --theme light --width 1000 > supper-light.svg
.\glide.exe render examples/readme/supper.glide --theme dark --width 1000 > supper-dark.svg
.\glide.exe render examples/readme/bakery.glide --sample depth 49 --theme light --width 1000 > bakery-49-light.svg
.\glide.exe render examples/readme/bakery.glide --sample depth 51 --theme light --width 1000 > bakery-51-light.svg
.\glide.exe render examples/readme/pipeline.glide --sample browser 11 --theme light --width 1000 > pipeline-11-light.svg
.\glide.exe render examples/readme/jobs-lint.glide --theme light --width 820 > jobs-lint-light.svg
```

Each inline picture has a light and dark export. The linked variations use light exports. The page also explains each result in text. The [visual checks](visual-checks.md) describe what still depends on the host and fonts.
