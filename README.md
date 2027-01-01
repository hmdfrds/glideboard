# Glideboard

Write a diagram, chart or illustration in a `.glide` text file. Export it as SVG or ask an agent to trace a detail back to its source. A single rule can change both the drawing and its explanation.

[Find a drawing by its question](examples/README.md) · [Try it locally](#try-it-locally) · [Draw a graph](#draw-the-dependencies-in-three-lines) · [Try the tide control on desktop](docs/viewer.md#build-and-run) · [Embed a board](docs/board.md#use-the-released-packages)

## Can 100 tarts leave on one rack?

June Bakery has ten trays, each **60 × 50 cm**. Each tart travels in a **20 × 15 cm** box. Boxes can touch and turn, but they have to sit in one layer.

Three rows of three give the bakery only 90 tarts. **Repack the top row and all 100 fit.**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/design/pictures/readme/bakery-dark.svg">
  <img src="docs/design/pictures/readme/bakery-light.svg" alt="The left tray holds nine boxes with a 5 cm strip to spare. On the right, four turned boxes sit above two rows of three, filling the tray.">
</picture>

Four turned boxes fill the width exactly, 4 × 15 = 60 cm. The three rows now need 20 + 15 + 15 = 50 cm of depth. That last strip of space is worth **one extra tart per tray**.

[50 cm tray in light](docs/design/pictures/readme/bakery-light.svg) · [50 cm tray in dark](docs/design/pictures/readme/bakery-dark.svg) · **[What happens at 49 cm?](docs/design/pictures/readme/bakery-49-light.svg)** · [Compare 51 cm](docs/design/pictures/readme/bakery-51-light.svg) · [Read the source](examples/readme/bakery.glide)

At **49 cm**, the turned boxes stick out by 1 cm. Even a different arrangement cannot fit ten. They need 3,000 cm² and the tray offers only 2,940 cm². At **51 cm**, the row fits with 1 cm to spare.

The author drew both layouts. Glideboard checks the chosen depth and uses the same test for the warning and the caption. “3 of 4” in the picture marks 50 cm, the third setting from 48 through 51.

```text
drive depth = 50 cm in 48..51 cm step 1 cm
test tooShort = depth < 50 cm
```

## Why does halving a 12-minute test suite save just one minute?

A build takes three minutes. Browser and database tests then start on separate runners. Both must pass. The team cuts the browser suite from 12 minutes to 6. The database suite still takes 11.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/design/pictures/readme/pipeline-dark.svg">
  <img src="docs/design/pictures/readme/pipeline-light.svg" alt="Before the change, the browser tests finish last at minute 15. After the change, the database tests finish last at minute 14.">
</picture>

[Light timeline](docs/design/pictures/readme/pipeline-light.svg) · [Dark timeline](docs/design/pictures/readme/pipeline-dark.svg)

The browser tests finish at minute 9. The pipeline waits **five more minutes** for the database. To finish sooner, shorten the database tests or the shared build.

[When both suites take 11 minutes](docs/design/pictures/readme/pipeline-11-light.svg), they finish together at minute 14. Cutting either suite alone from 11 minutes to 10 saves no more time. [Read the timing model](examples/readme/pipeline.glide).

## Draw the dependencies in three lines

Here is the entire [dependency diagram](examples/readme/jobs.glide). Reusing a name connects to the same node.

```text
glide 1
push -> build -> browser -> ready
build -> database -> ready
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/design/pictures/readme/jobs-dark.svg">
  <img src="docs/design/pictures/readme/jobs-light.svg" alt="A push starts the build. Browser and database tests branch from the build and meet again at ready.">
</picture>

[Light graph](docs/design/pictures/readme/jobs-light.svg) · [Dark graph](docs/design/pictures/readme/jobs-dark.svg)

To try an edit, copy `jobs.glide` and add `build -> lint -> ready` on a fourth line. That adds one check and two arrows. [Open the graph with lint](docs/design/pictures/readme/jobs-lint-light.svg). The graph shows dependencies. The separate timing model supplies the durations and assumes parallel runners.

## Try it locally

The [Glide formats](docs/cli.md#choose-the-document-format) are experimental. Use Blood 0.0.28, Clang and `lld-link.exe` on Windows. On the shared PC, follow the [one-core queue](HANDOFF.md#working-on-this-pc).

The first render uses the [supplied four-line graph](examples/readme/jobs-lint.glide). If you edited a copy, replace `examples/readme/jobs-lint.glide` with its path.

From the repository root in Windows Command Prompt, [build the CLI](docs/cli.md) and render the graph and two tray depths. Choose unused output filenames. Stop if a command fails. A failed render can leave an empty or partial SVG.

```bat
blood pkg fetch
blood build glidecli.main -o ./glide.exe
.\glide.exe render examples/readme/jobs-lint.glide --theme light --width 820 > checks.svg
.\glide.exe render examples/readme/bakery.glide --sample depth 49 --theme light --width 1000 > tray-49.svg
.\glide.exe render examples/readme/bakery.glide --theme light --width 1000 > tray-50.svg
```

Open the three SVGs in a browser. In `checks.svg`, three paths connect one build to one finish. Only `tray-49.svg` should show **DOES NOT FIT** above the turned boxes. The last render uses the default depth of 50 cm.

Use SVG for the tray and café illustrations. Both exceed the desktop viewer’s limit of [255 marks per composition frame](docs/readme-examples.md#choose-a-view). You can still read their captions there. To try an interactive drawing, [drag the tide ring at Gull Point](docs/viewer.md#build-and-run).

To trace the warning, inspect the 49 cm setting.

```bat
.\glide.exe schema
.\glide.exe inspect examples/readme/bakery.glide --sample depth 49
.\glide.exe inspect examples/readme/bakery.glide --sample depth 49 --at 1 warning --text
```

Three lines from the text output point back to the [model](examples/readme/bakery.glide#L4-L10).

```text
  overhang = 1 cm  •  line 5
Test tooShort — yes · line 10
  warning — drawn · test tooShort
```

The JSON connects the warning and the caption to the same test on line 10. Sampling leaves the source file unchanged. To see a different depth in a saved picture, render it again to a new file.

## Can six tables seat fourteen friends?

At a café, one person can sit along each exposed edge of a square table. Six tables have 24 edges. Every join hides two.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/design/pictures/readme/supper-dark.svg">
  <img src="docs/design/pictures/readme/supper-light.svg" alt="Six square tables in two rows leave ten exposed edges. One long row leaves fourteen.">
</picture>

[Light seating plan](docs/design/pictures/readme/supper-light.svg) · [Dark seating plan](docs/design/pictures/readme/supper-dark.svg)

Seven joins leave ten seats. Five joins leave fourteen. The long arrangement needs twice the table length and room for the chairs. [See how one place setting turns to face each side](examples/readme/supper.glide).

## Go further

- **Draw** with [Glide 1](docs/glide.md), explore [recorded observations](docs/read-observations.md) or try [illustrations and models](docs/inspect-models.md).
- **Inspect** a drawing with the [commands for agents](docs/cli.md#discover-commands). See [how the README examples were made](docs/readme-examples.md) and the [visual checks and limits](docs/visual-checks.md#how-the-results-were-checked).
- **Embed** one drawing [at the size of its place on a page](docs/single-frame.md), a `.board` file with the separate [`board` and `boardview` packages](docs/board.md#use-the-released-packages), or [export a scene as SVG](docs/board-svg.md).

## License

Glideboard is [MIT licensed](LICENSE). You may use, change and share the code, the examples and the pictures, also in closed programs. Keep the copyright and license notice with every copy.
