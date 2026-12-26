# Glideboard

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
The new visual language is a proposal. The drawings are design studies. [See what was tested](docs/design/evidence.md).

## Rules

- Samples are made up. Nothing out of a real project, page or file of a person goes in here.
- What a program that shows a board relies on stays stable: how high is it at this width, draw it, hand it a click.
- Every claim names its proof. What was not checked is called unproven.
