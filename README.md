# Glideboard

Describe a diagram or illustration in a `.glide` text file. An AI agent can inspect the drawing or export an SVG with the [CLI](docs/cli.md). Explore the same file in the [desktop viewer](docs/viewer.md).

![At minute 4 the water level is 4 m and both gates are shut. The plot and table highlight the same reading.](docs/design/pictures/lock-wait.svg)

## Draw the canal lock

Use Blood 0.0.21, Clang and `lld-link.exe`. From the repository root in Windows Command Prompt, choose a new filename for the SVG. On the shared PC, use the [one-core queue](HANDOFF.md#working-on-this-pc).

```bat
blood pkg fetch
blood build glidecli.main -o glide.exe
.\glide.exe render examples/observations/lock.glide --pick now wait --theme light --width 960 > my-lock.svg
```

Open `my-lock.svg` in a browser. Render the [same file](examples/observations/lock.glide) again with `--pick now go` and a new output name. The selection ring moves from minute 4 to minute 5 and the caption changes from “Both shut” to “Upper open”. Both readings show 4 m.

The [Glide formats](docs/cli.md#choose-the-document-format) are experimental. Try a [simple diagram](examples/tree.glide), [Night Garden prints](docs/inspect-composition.md) or the [Gull Point comparison](docs/visual-checks.md). See the [language guide](docs/glide.md), [commands for agents](docs/cli.md#discover-commands) and [current limits](docs/visual-checks.md#how-the-results-were-checked).

For `.board` files, use the separate [`board` and `boardview` packages](docs/board.md#use-the-released-packages).
