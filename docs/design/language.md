# A proposed language for Glideboard

[Illustrated introduction](README.md) · [Blood architecture](architecture.md) · [Experiments before a syntax freeze](plan.md)

**One habit for the author. Give a thing a name, then use the name wherever the thing appears.** A new visual should be possible by combining ordinary drawings. A few words should also make a good picture without editing a single coordinate.

This is a candidate for reader and implementation tests. No example in this page runs in today's board. Blood 0.0.21 would read these documents as data. A user would not need to learn Blood. A new document opts in explicitly. Existing `.board` files keep their present reader.

## First minute

```text
glide 1
seed -> sprout -> tree
```

Three labelled elements. Let the board place them and route the two connections. For a branching diagram, keep related chains together.

```text
glide 1
warp -> loom -> cloth
weft -> loom
```

The two threads lead to one loom. This makes four nodes and three links. In a later trial replace `loom` with a named drawing and attach the two threads to different points on it. Now give an illustration a value that a reader can change.

```text
glide 1
height = input 4 cm in 0..10 cm step 1 cm
frame 120 120 {
  y = scale 0..10 cm to 110..10
  stem = line (60,110) (60,y(height)) stroke moss width 4
  bud = circle (60,y(height)) radius 8 fill gold
}
say "The shoot is {height} tall."
```

At 4 cm the bud sits at y = 70. At 7 cm it sits at 40. The control, line, bud, printed value and spoken value should change together. `input` supplies a number field and step controls automatically. The initial values are in the file. Dragging in **Explore** changes a temporary copy. **Reset** drops that change. Only **Edit** can request a source change.

| Write | Meaning |
|---|---|
| `west = 1 m` | A named fact. Include units where they matter. |
| `rise = east - west` | A result. Selecting it reveals its inputs. |
| `scene later { east = 5 m }` | One named alternative to the base, with one explicit override. |
| `frame 160 124 { … }` | A drawing with its own coordinate space. Origin top left, x rightward, y downward. Keep the aspect ratio. |
| `say "East {east}."` | Text containing a reference. Formatting includes the unit once. |
| `seed -> tree` | A relation in the surrounding automatic layout. The arrow alone implies no proof of cause. |

## The first edit

```text
glide 1
east = input 2 m in 0..5 m step 0.5 m
west = 1 m
scene later { east = 5 m }

frame 160 124 {
  y = scale 0..5 m to 112..12
  left = rect (12,y(east)) (64,112) fill teal
  right = rect (96,y(west)) (148,112) fill ink
  pull = handle east along y at x=64
}
say "East {east}. West {west}."
```

![A handle changes only the later east reading. It equals the base temporarily. An unrelated west change survives.](pictures/edit.svg)

Select `later`. The handle shows **East · later · 5 m**. On the local scale, `y = 112 − 20 × metres`. Moving the handle to 72 requests 2 m. Reopen and move to 32. After the other author changes west, the only difference from their latest copy should be

```diff
-scene later { east = 2 m }
+scene later { east = 4 m }
```

The base is still 2 m. Removing the override is a separate **Use base** command. If the value was inherited, begin with a choice between **Change base** and **Set only here**. Explain which scenes would change. The prototype may leave creation and removal to text editing until those patches pass the same tests.

Selecting a formula shows its inputs. A free text offset moves type. An adjustable value has one target. Never infer which quantity to change from the nearest number. If the other writer changed the same target, show the current reading and the proposed one side by side. No automatic overwrite.

### Pin a view and try one change

In Explore, choose the base with east at 2 m and pin the picture of both gauges. Change east to 4 m. Both views use the same scale. The reading should say “Trial · East increased by 2 m. West is unchanged.” Picking the difference points to the temporary input. A printed comparison carries the same warning and the numeric readings. Reset removes the comparison and restores the original view. No file change. Test the pinned view against a single slider before committing to a permanent control.

## Observations

A scene is an authored alternative. An observation is a record. Selecting one should leave the document untouched. This example links a waterline, a plot and a sentence. It reduces the [lock artwork](pictures/lock.svg) to the geometry needed to explain the connection.

```text
glide 1
rows lock(time, level, gates) {
  enter  0 min  1 m  "Lower open"
  shut   1 min  1 m  "Both shut"
  wait   4 min  4 m  "Both shut"
  go     5 min  4 m  "Upper open"
}
pick now from lock at wait

frame 720 356 {
  surface = scale 0..5 m to 316..146
  water = rect (170,surface(now.level)) (561,326) fill teal
  boat = line (263,surface(now.level)) (469,surface(now.level)) stroke ink width 8
}
frame 310 220 {
  x = scale 0..5 min to 20..290
  y = scale 0..5 m to 190..10
  each row in lock {
    dot = circle (x(row.time),y(row.level)) radius 6 fill ink select now
  }
}
say "At {now.time} the chamber reads {now.level}. Gates — {now.gates}."
```

`each` inherits a row's name. `select now` binds the dot to that row. Show a second visual cue for the active point, expose a keyboard list, and keep numeric axes or an equivalent table. The chamber uses 34 drawing units per metre. The plot uses 36. Selecting `wait` then changing 4 m to 3.5 m lowers the boat by 17 units and its dot by 18. The two decoded readings must agree. Reordering observations must preserve the selection. On deletion clear the selection and explain why. Duplicate keys are errors.

Restore `wait` to 4 m. Then set its time to 5 min. The two high points coincide. Give a count of two and a choice of both named observations, including by keyboard. At 6 min `wait` lies beyond this fixed axis. Report “wait · 6 min · beyond the 0–5 min plot” in words and on the page. Do not pin it to 5 min or leave a hidden hit target. Compare this behaviour with a table and with an explicitly re-scaled plot.

### Let the reader question a sentence

An author may attach a condition to a sentence. The software checks that condition. The author remains responsible for what the words mean. For the four rows above, this extra passage speaks about two named observations even if the reader is looking at another row.

```text
a = lock.wait
b = lock.go
when a.time < b.time and a.level == b.level and a.gates == "Both shut" and b.gates == "Upper open" {
  say "At {a.time} both gates are shut. At {b.time} the upper gate is open. Both readings are {a.level}."
} else {
  say "Compare the two observations in the table."
}
```

Keep the plain observation available on both branches. If a field is missing, show that fact and withhold any dependent conclusion. An invalid reference is an error. A user can inspect the result by following each term back to a cell, preview a change and see which part no longer holds. An author could print the original beside the counterexample. No continuous water level is inferred between samples.

The gate names here are fixed values in this sketch. For a multilingual design try stable enum values and localised display strings. Test the rule with equal levels and both upper gates shut, both open and the intended shut-to-open pair. Then reverse the times, open the lower gate, omit a field and edit both rows concurrently. A claim is valid only for the final values.

A caption referring to `{now.level}` updates a number. It has no way to know whether the surrounding prose still holds. A conditional caption makes the test visible and gives it a fallback. Compare both with always showing the two rows. A simple table may explain the point better.

## Design your own parts

A part is a local, named drawing with parameters. It can publish a point for something else to attach to. It can also accept colour or type from a theme. The following is a later experiment using one arm of each [Night Garden print](pictures/garden.svg). The curve coordinates match the study.

```text
glide 1
part petal(ink, paper) {
  outer = path "M0 -4 C-26 -24 -44 -70 0 -116 C44 -70 26 -24 0 -4 Z" fill ink
  inner = path "M0 -13 Q-23 -54 0 -99 Q23 -54 0 -13 Z" fill paper
  vein = path "M0 -22 Q-11 -51 0 -87 Q11 -51 0 -22 Z" fill ink
  anchor tip = (0,-116)
}

part bloom(n, ink, paper) {
  repeat i in 0..<n {
    leaf = petal(ink, paper) stretch (6/n,1) turn (360 deg * i/n)
  }
  heart = circle (0,0) radius 30 fill paper
}

petals = input 10 in 6..16 step 1
rose = rgb(182,45,65)
peach = rgb(255,187,145)
printInk = rgb(73,33,58)
frame 354 455 fill peach {
  flower = bloom(petals, rose, peach) at (177,203)
  title = text "Night Garden" at (177,383) align centre size 43 fill printInk
}
say "Night Garden. {petals} petals."
```

Each copy first narrows in local x, then turns about the origin, then moves with the group. Use real division. At sixteen petals the horizontal scale is 0.375 and each turn is 22.5°. The title has its own baseline and fixed ink so it stays readable on peach when the viewer switches to a dark theme. The study adds borders, stars, small type and rings. To make the set, reuse the part with three different argument lists. The geometry belongs to `petal`. The count and the inks belong to each call. An author could copy a drawing into another document with its local definitions and rename conflicting names explicitly.

In the proposed style rules, start from host defaults. Apply named theme roles, then the part's defaults, then explicit arguments and local mark properties. A parameter may shadow a theme role, never another local declaration. For a highlighted observation, add a separate cue without changing a measured size. Give focus a separate visible cue. Comparison and accessible renditions may replace paint if they identify the change and preserve the original swatch values. Preserve the original file. Fonts, line wrapping, alternate palettes, hatching and responsive arrangements need tests with actual text.

**Reuse the technique outside print.** Give a vessel an anchor on its waterline. Place a boat, a leader line or a scale marker there. A system diagram could put the same part inside a node and route an arrow to its outside. A part cannot read its parent's eventual layout to decide how large to be. Measure it first, then place it.

## Drive motion with one value

The [crank](pictures/crank.svg) is an ideal planar model. Its hub is the origin. The slider is on the positive x axis. The horizontal reach of the rod is the positive square root of its squared length minus the pin's squared height. Screen y points down, so subtract the height. This simplified drawing leaves out the rails and labels.

```text
glide 1
angle = input 90 deg in 0..180 deg step 1 deg
r = 3
rod = 5
h = r * sin(angle)
u = r * cos(angle)
x = u + sqrt(rod * rod - h * h)

frame 350 220 {
  crank = line (100,110) (100+25*u,110-25*h) stroke gold width 17
  arm = line (100+25*u,110-25*h) (100+25*x,110) stroke teal width 11
  slider = rect (83+25*x,90) (118+25*x,130) fill coral
}
say "At {angle} the slider is {x} units from the hub."
```

A step, scrub or playback samples the angle, then recomputes all dependent quantities. At 90° the pin is three units above the hub and the slider is four units to its right. A negative radicand should stop that pose, identify the impossible length and offer the input. A skilled author can still illustrate an impossible mechanism intentionally by drawing it as art.

## Two accounts of the same journey

A picture can present disagreement without resolving it. Lina and Omar return to the same quay. One question follows them through the map, their accounts and the printed page. The following passage tries `?` on an optional column and `_` for no report.

```text
rows trip(question, lina, omar?) {
  out   "Ferry on the way out?"   "We took the ferry out."        "No ferry on the way out."
  back  "Ferry on the way back?"  "No ferry back. We walked."     _
}
pick leg from trip at back
say "{leg.question}"
say "Lina — {leg.lina}"
say "Omar — {leg.omar}"
```

**Switch speakers without switching the question.** Keep `back` selected even if the rows are reordered. Read “Omar — no account recorded”. For this trial an optional missing quotation prints an explicit absence label, and a missing route supplies no path. Do not reuse Lina's walk or substitute Omar's outbound denial. At `out` show both attributed statements. Check the attribution against a separate key for the exact quotation, its owner and the travel it supports. Both speakers say “no” once. [Swapping these two quotations](evidence.md#who-said-they-walked) would still change the story. Changing row order must not swap who said what. Neither narrator is the base truth.

An illustrator could draw two labelled route panels by hand using local lines, points and paths keyed by speaker and leg. Keep the path linked to the report that supports it. A denial of a ferry crossing cannot supply the course of an alternative route. Let a reader focus a voice using the existing reading order, with both accounts available in print. Compare a single switchable map with the two panels. Leave a new language command out until the ordinary selection fails a reader test.

## Three ways to stretch the design

These are requests to test the same model in new territory. They are open design work.

| Story | Let the reader do this | How to catch a misleading picture |
|---|---|---|
| **A two-by-two weave.** Each crossing may show the horizontal or vertical ribbon on top. | Turn one crossing over. Read out the pattern by row and print it in monochrome. | The other three crossings stay put. A whole ribbon cannot always occupy one layer. Test both alternating patterns. |
| **A kite festival.** The height was between 38 and 46 m. | Raise a ribbon from 38 to 47 m. At each step ask whether all possible heights reach it, some do or none do. Select the result to show the decisive endpoint. | At 38 all reach, at 42 and 46 some reach, at 47 none do. A missing reading stays unknown. A range gives no probability. |
| **A dance formation.** Four named dancers trade places. | Scrub beats, print counts and follow a single dancer across the plan and notes. Use named paths for the movement. | Two dancers can cross the same point and keep different identities. A missing path cannot be supplied by a guessed straight line. |

### What would change this answer?

Consider another kite whose height is known only to be **38 to 45 m**. It reaches the ribbon if its height is at least the ribbon's setting. Offer the ten whole-metre settings from 38 to 47. One tiny table answers three questions.

| Ribbon | 38 | 39 | 40 | 41 | 42 | 43 | 44 | 45 | 46 | 47 |
|---|---|---|---|---|---|---|---|---|---|---|
| How many possible heights reach it? | All | Some | Some | Some | Some | Some | Some | Some | None | None |
| Do all of them reach it? | Yes | No | No | No | No | No | No | No | No | No |

At **42 m**, choose the question before comparing.

- **Where would the label change?** Both 38 m and 46 m are four steps away. Keep the tie.
- **Where would the sentence “all heights reach the ribbon” become true?** Only 38 m qualifies.
- **How close is “none”?** Its nearest setting is 46 m.

Now try **45 m**. The closest change of label is at 46. The first setting that guarantees reaching the ribbon is still 38. [The measured difference](evidence.md#challenge-the-new-ideas) explains why a suggestion must carry the question it answered.

Try this as an action on a bound caption. Select the question, point to one permitted input, then preview the nearest different answer alongside the original. Show the two settings, range, step, changed condition and unchanged assumptions. No source write. Return to the original in one action. Compare the experience with the plain table before adding a permanent control.

Use the same declared computation on each candidate. Start with one short, evenly spaced list and hold other inputs fixed. Include all nearest matches. Say “none of these settings” only after checking every permitted value. If the data is missing, a pose fails, the domain is invalid or a budget runs out, show which part is unknown or incomplete. Withhold a definitive nearest or impossible result. An author can ask a different question without moving the input. A new revision invalidates a pending result. This is a finite search over an authored model. It establishes neither cause nor the truth of unrestricted prose.

## What a first reader must understand

This proposed **small grammar** covers the gauge, the shoot and the arrow chain. It is a starting point for comparing spellings. Clarity, safety and edit cost decide the grammar. The [example check](evidence.md#do-the-examples-fit-the-proposed-grammar) includes six errors that this grammar alone cannot catch. Keep the spelling open through the [trials](plan.md).

```ebnf
document   = "glide" "1" NL { (statement | comment) NL | NL }
statement  = name "=" value | scene | frame | "say" string | thing | link
thing      = name "=" string [ "{" NL { (thing | link | comment) NL | NL } "}" ]
link       = path "->" path { "->" path } | [ name "=" ] path "->" path [ string ]
path       = name { "." name }
scene      = "scene" name "{" name "=" quantity "}"
value      = quantity | "input" quantity "in" interval "step" quantity
interval   = number ".." number [unit]
quantity   = number [unit]
frame      = "frame" number number "{" NL { (mark | comment) NL | NL } "}"
mark       = name "=" (scale | rect | line | circle | handle)
scale      = "scale" interval "to" number ".." number
rect       = "rect" point point "fill" name
line       = "line" point point "stroke" name "width" number
circle     = "circle" point "radius" number "fill" name
handle     = "handle" name "along" name "at" "x" "=" number
point      = "(" coord "," coord ")"
coord      = number | name "(" name ")"
```

- UTF-8. Preserve a leading BOM, spaces, comments and line endings in the source. For parsing, accept LF and CRLF and treat end of file as a final line break if needed. `#` starts a comment outside strings. Keep a trailing comment on its line. In the grammar a standalone `comment` occupies an otherwise empty line. Allow blank lines, standalone comments and trailing comments inside a frame too.
- Names begin with an ASCII letter, then letters, digits or underscore, case sensitive. Double-quoted text accepts Unicode, escaped quote and backslash. A single `{name}` inserts a value. Double the braces for literal braces. No nested code in a string. Show invisible controls in source review. Test richer identifiers and translated captions before committing to this limit.
- Read a signed decimal with digits before and after any decimal point. `..` separates endpoints. A sign can start a number where a value is expected, including after `..`. In later formulas, a minus after a value means subtraction. Treat `112.5..-12` and `112.5 .. -12` alike, and `p.x-15` and `p.x - 15` alike. A unit after a range applies to both. Start with a small known vocabulary such as `m`, `cm` and `min`. Check like units and a common origin before comparing levels. Implicit conversion is off. A point is in local drawing units. A scale is an explicit conversion.
- Frame dimensions, radii, stroke widths, input spans and steps are strictly positive. Require finite, representable numbers. Use checked scaled integers for input grids. The step must divide the closed span. Defaults, overrides and typed edits must be permitted grid values. At `0..5 m step 0.5 m` reject `2.25 m` visibly without rounding the source.
- The first scale is linear. Require an increasing domain. Its drawing range can be reversed. For a guide require a unique input, matching units, nonzero drawing span, full coverage of the input domain and a reachable track in the frame. A scale ending at 4 m cannot drive a handle that goes to 5 m. Diagnose the binding and withhold that handle.
- A press and release without movement preserves the value and writes nothing. During a drag retain the initial pointer offset, invert in local space, clamp at the ends and snap to the closest step from the lower bound. Break exact half-step ties toward the higher value. Compute from the release coordinates and the original grab offset, regardless of intermediate samples. Cancel discards the preview and sends no request. Arrow keys move one step. Suppress unchanged edits, including returning to the initial step.
- Root values and scenes have unique names. An override can only replace a root literal or an input's default, with the same unit and valid domain. One active scene inherits directly from base. Frames have local names.
- A file has one graph. A frame or a caption ends it. Blank lines, comments, values and scenes leave it open. While no thing is declared, a name in a link introduces a node with that label. The first declared thing closes the graph to unknown names. A group has its own names. Look a path up in every group around it and reject two answers. Reject a collision with a non-node. [Name the things in a graph](../graph-groups.md) gives the reasons.
- [Palette names](appearance.md) include `paper`, `ink`, `moss`, `gold`, `teal` and `coral`. Check them against the actual background. Switching display preferences preserves the source. A caption follows its frame in reading order. A graph and a frame each take their own block in the initial flowing layout. Actions need stable explicit targets.

**Extensions in the examples.** Rows, dotted references, conditions, formulas, parts, curve paths, repetition, custom type and transforms are outside this grammar. Test them as opt-in experiments. Treat `glide 1` as a placeholder in all examples. Give incompatible trials distinct revisions before saving files. A production reader must clearly reject unsupported features.

For those experiments, try ordinary arithmetic precedence, parentheses and pure functions. Angles need an explicit unit. The expression graph and local part calls must be acyclic. `0..<n` has exactly `n` iterations for a nonnegative integer `n`. A row starts with its key. Whitespace separates fixed-arity literal cells, with a known unit joined to the number on its left. Allow a distinct missing literal only in explicitly optional fields. Paths accept a checked list of drawing commands, starting with absolute moves, lines, quadratic and cubic curves, and close. No raw markup.

## A bad picture should explain itself

| Input or change | Suggested response |
|---|---|
| `east = 3 min` inside `later` | “East uses metres. This override uses minutes.” Point to both declarations. Leave the source intact. |
| A second `wait` row | “Two observations are named wait.” Select neither. Show both line numbers. |
| A rod shorter than the vertical gap | “The rod cannot reach the rail at this angle.” Point to the length and angle. Hide the invalid pose. |
| Another writer changed the scale while the pointer was down | “The scale changed. Your edit was not saved.” Show the latest scale before another attempt. |
| A drawing exceeds the current view's capacity | “This drawing is too large for this view.” Keep verified words or a table. Offer the location of the repeated part. Disable every hidden target. |

A reader can always ask what is known, which assumptions led to the result and what can be changed. The [engineering plan](architecture.md) defines what must be true before offering that promise.
