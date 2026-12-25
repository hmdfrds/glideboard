# Glideboard

A few lines of text become a living diagram. A box holds something real: a screenshot, code, a table of a database, a note, an icon.
Lights move along the arrows, and one scene glides into the next.

![A board: a login page, its code and two tables, joined by arrows](docs/board.png)

**Easy to change, for an AI and for a person.** An AI changes one line of the text, and the picture follows. A person pulls, colours or
names a box with the mouse, and that writes the same line. The text is the only truth: there is no second file with places.

```
mail: Mail { style.fill: pink }
api.signin -> mail: a new card
scenarios: { down: Cards is down { db.cards.style.fill: red } }
```

A box, an arrow, a scene. The notation is a part of [D2](https://d2lang.com), read and drawn by our own code in
[Blood](https://github.com/anomalyco/blood) 0.0.21.

## Where it stands

**There is no code here yet.** The board is being finished inside another program, Workspace, and moves here when it is merged there.
The picture above comes from the trial. The plan is in the [issues](https://github.com/hmdfrds/glideboard/issues); begin with
[the plan](https://github.com/hmdfrds/glideboard/issues/1).

Infographics and other visuals come later. Nothing is designed for them yet.

## Rules

- Samples are made up. Nothing out of a real project, page or file of a person goes in here.
- What a program that shows a board relies on stays stable: how high is it at this width, draw it, hand it a click.
- Every claim names its proof. What was not checked is called unproven.
