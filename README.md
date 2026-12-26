# Glideboard

**[Use the command line](docs/cli.md)** · [Glide 1 language](docs/glide.md) · [Examples](examples/) · [Implementation progress](https://github.com/hmdfrds/glideboard/issues/11)

Give a measurement a name. Use it in marks and sentences. In the [shoot](examples/shoot.glide), changing one number moves the stem and the bud together and updates the caption. The experimental reader is a separate Blood package with no file or window access.

## One edit, two ways to inspect it

An agent can ask for exact byte positions and an edit proposal. A person can add `--text` for a reading. Both use the same source. Here is a working example with [two gauges](examples/gauges.glide). See the [build instructions](docs/cli.md) first.

```sh
glide check examples/gauges.glide
glide inspect examples/gauges.glide --scene later --preview east 4 --text
glide set examples/gauges.glide east 4 --expect 5 --scene later
```

In the preview, east reads 4 m, the grip sits at y = 32 and west still reads 1 m. The proposal changes one token on line four. The file stays untouched.

## The wider design

**[Explore the proposed visual language](docs/design/README.md)** · [Syntax](docs/design/language.md) · [Light and dark](docs/design/appearance.md) · [Blood architecture](docs/design/architecture.md) · [Council findings](docs/design/council.md)

The design starts with one question. Can you change one fact and see the drawing, words and data agree?
The examples include a canal lock, a moving piston and a series of illustrated posters.

![Design study of a canal lock. At the same water level the gates can be open or shut.](docs/design/pictures/lock.svg)

## The existing board

A few lines of text become a living diagram. A box holds something real: a screenshot, code, a table of a database, a note, an icon.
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

## Where it stands

The working board still lives in Workspace. Its screenshot above comes from the earlier trial.
The [handoff](HANDOFF.md) and [migration plan](https://github.com/hmdfrds/glideboard/issues/1) cover the move.
The [implemented subset](docs/glide.md) covers values, scenes, drawings, captions and chains. The lock shown above is a design study. [See what the design trials tested](docs/design/evidence.md).

## Rules

- Samples are made up. Nothing out of a real project, page or file of a person goes in here.
- What a program that shows a board relies on stays stable: how high is it at this width, draw it, hand it a click.
- Every claim names its proof. What was not checked is called unproven.
