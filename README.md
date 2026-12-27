# Glideboard

Describe a picture in text. An agent can inspect each named value, preview a change and propose one precise edit. A person can explore the same file with a mouse or keyboard. Both use the same drawing model, implemented in Blood.

**[Command line](docs/cli.md)** · [Desktop viewer](docs/viewer.md) · [Named readings](docs/observations.md) · [Glide 1 language](docs/glide.md) · [Examples](examples/) · [Implementation progress](https://github.com/hmdfrds/glideboard/issues/11)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/design/pictures/gull-point-dark.png">
  <img alt="Glideboard showing a fictional harbour. At 2 m the pier is clear of the water. In a 4.5 m trial the sea covers the pier. The source and trial have different captions." src="docs/design/pictures/gull-point-light.png">
</picture>

The [harbour](examples/harbour.glide) is running in the native viewer. One quantity controls the water, the grip and the caption. The source stays at 2 m while you try 4.5 m.

## Run the prototype

Use Blood 0.0.21 with Clang and a native linker. These commands use Windows executable names. On the shared PC, wrap each build and render in the [one-core queue](HANDOFF.md#working-on-this-pc).

```sh
blood pkg fetch
blood build glidecli.main -o ./glide.exe
blood build glideview.main -o ./glideview.exe
./glideview.exe examples/harbour.glide --preview tide 4.5 --compare
```

[Glide 1](docs/glide.md) is experimental. Checking, inspecting, proposing edits and rendering work without an account or a model. The viewer reads one file and keeps its trials in memory. [What has been checked](docs/visual-checks.md) includes the limits on native input, themes, output and accessibility.

## One edit, two ways to inspect it

An agent can ask for exact byte positions and an edit proposal. A person can add `--text` for a reading. Both use the same source. Here is a working example with [two gauges](examples/gauges.glide). See the [build instructions](docs/cli.md) first.

```sh
./glide.exe schema
./glide.exe check examples/gauges.glide
./glide.exe inspect examples/gauges.glide --scene later --preview east 4 --text
./glide.exe set examples/gauges.glide east 4 --expect 5 --scene later
```

In the preview, east reads 4 m, the grip sits at y = 32 and west still reads 1 m. The proposal changes one token on line four. Its [`read_by` list](docs/cli.md#which-scenes-change) contains only `later`. The file stays untouched. To export the whole drawing as a labelled picture, see [render an SVG](docs/cli.md#render-one-scene).

## Link a picture to named readings

The [observation experiment](docs/observations.md) follows the same row through a drawing, a plot and a sentence. Compare a [canal lock](examples/observations/lock.glide) and a [basil plant](examples/observations/basil.glide). Use [the command guide](docs/read-observations.md) to inspect the source of each mark or export a labelled still. [Choose a reading in the viewer](docs/viewer.md#choose-a-reading) with the keyboard or the labelled list. The `glide rows 1` experiment is read-only.

```sh
./glideview.exe examples/observations/lock.glide --pick now go
./glide.exe inspect examples/observations/lock.glide --pick now go --text
./glide.exe render examples/observations/basil.glide --pick visit week --theme dark
```

![Blood SVG showing a canal lock with a boat, four measurements and the wait point selected at four minutes and four metres.](docs/design/pictures/lock-wait.svg)

## Reuse a drawing

[Local parts](docs/composition.md) let one petal produce an entire series of prints. The [Night Garden](examples/composition/garden.glide) and [wind wheels](examples/composition/wheels.glide) examples use the experimental `glide trial 1` reader. [Inspect a single tip or render a series](docs/inspect-composition.md) and [open it in the viewer](docs/viewer.md#compare-prints). A Blood caller can trace a transformed point to the part, its call and any selected cell.

```sh
./glide.exe inspect examples/composition/garden.glide --at 3 "flower.leaf[1].tip" --text
./glide.exe render examples/composition/wheels.glide --pick exhibit dune --theme dark
```

![Three Night Garden prints, each using a different count and a fixed set of inks.](docs/design/pictures/garden-light-960.svg)

[Try a sampled model](docs/models.md) in the Blood library or [inspect a pose](docs/inspect-models.md) from the command line. A drive selects one exact position on a grid. [Step through the drawing](docs/viewer.md#step-through-a-model) to move both ends of a rod and read the reach in words.

## Save in a private session

The [session experiment](docs/store.md) lets a person and an agent import one fictional Glide 1 drawing, review the same revision, save one edit and undo it. Run `glidestore schema` to discover the commands and recovery rules. A competing edit requires a fresh review. The session stores its own copy under `glide.session`. The original file stays untouched.

## The wider design

**[Explore the proposed visual language](docs/design/README.md)** · [Syntax](docs/design/language.md) · [Light and dark](docs/design/appearance.md) · [Blood architecture](docs/design/architecture.md) · [Council findings](docs/design/council.md)

The design starts with one question. Can you change one fact and see the drawing, words and data agree?
The examples include a canal lock, a moving piston and a series of illustrated posters.

![Design study of a canal lock. At the same water level the gates can be open or shut.](docs/design/pictures/lock.svg)

## The existing board

The older `.board` format has a [separate reader](pkg/board/) and a [view library](pkg/boardview/). [Use both packages at the same tag](docs/board.md#use-the-released-packages). The 0.1.1 patch keeps [table headings readable](docs/table-headings.md) when a chosen tint would obscure the words. Boxes can hold screenshots, code, database tables, notes or icons.
Lights move along the arrows, and one scene glides into the next.

![A board: a login page, its code and two tables, joined by arrows](docs/board.png)

**The goal is a one-line edit for a person or an AI.** [#8](https://github.com/hmdfrds/glideboard/issues/8) will measure how often an AI succeeds.
The board aims to put a mouse edit into the same text. The text is the only source of truth. There is no second file with positions.

```
mail: Mail { style.fill: pink }
api.signin -> mail: a new card
scenarios: { down: Cards is down { db.cards.style.fill: red } }
```

A box, an arrow, a scene. The notation is a part of [D2](https://d2lang.com), read and drawn by our own code in
[Blood](https://github.com/anomalyco/blood) 0.0.21.

### Embed a board in a Blood application

Create `s` with `boardview.State.of(text)`. Pass `held = boardview.Held { style: boardview.LIGHT.style() }` or use `boardview.DARK.style()`. The host supplies any photographs, nested boards and appearance. Keep the same `held` during layout and drawing.

| Host operation | Call |
|---|---|
| Measure within a width and height limit | `s.high(mut v, wide, tall, held)` returns a height in points. |
| Draw the board | `boardview.small(mut v, s, wide, h, held)` for an inline board or `boardview.large(mut v, s, wide, h, held)` for an interactive view. |
| Deliver a click or other message | `s.on(move msg)` returns `Option<boardview.Out>`. A `Write` contains edits for the host to review against the latest text. |

[Embedding and compatibility checks](docs/board.md) cover appearance, caller responsibilities and package versions. The screenshot above comes from the earlier trial. The [handoff](HANDOFF.md) and [migration plan](https://github.com/hmdfrds/glideboard/issues/1) cover the move to these libraries. Workspace adoption is a separate change.

## Where the visual language stands

The [implemented subset](docs/glide.md) covers values, scenes, drawings, captions and chains. The lock shown above is a design study. [See what the design trials tested](docs/design/evidence.md).

## Rules

- Samples are made up. Nothing out of a real project, page or file of a person goes in here.
- Keep the host calls for measuring, drawing and handling input stable.
- Every claim names its proof. What was not checked is called unproven.
