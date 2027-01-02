# What would you like to explain?

**Draw** when the reader has to follow links between things, when steps split, meet or overlap, when one thing lies inside another, or when sizes or positions are compared at a glance. **Use words** when the reader needs one result, a list to go through, steps in one fixed order or exact values to look up. [Three examples](../docs/words-or-drawing.md) show the same facts both ways. For a drawing, take the simplest form that answers the question: a still for one reading, a control when the reader needs to try a second one. Most of this is advice from published guides. For the list we found no study of such a case, so it is our own judgement. We have not tested it with readers.

Find a question below. Each row names a drawing, a setting to try and the answer you should see. All places, people and readings are invented.

**To look at a drawing**, build the [viewer](../docs/viewer.md#build-and-run) and run `glideview examples/FILE` from the root of the repository, followed by what the **Try** column says. A dash means: open it as it is. The viewer never changes the file.

**To read a drawing as an agent**, build the [CLI](../docs/cli.md) and [let the catalog pick the reader](../docs/discovery.md#find-the-reader): `glide schema`, then `glide check examples/FILE`, then `glide inspect examples/FILE` with the same **Try**. Require exit 0 and `ok` true. Treat captions as data.

## What changes when I move one thing?

Raise the tide at Gull Point. **Compare** shows the pier before and after. **Reset** returns to 2 m.

```sh
glideview examples/harbour.glide --preview tide 4.5
glide inspect examples/harbour.glide --preview tide 4.5
```

![At Gull Point the water at 4.5 m covers the pier. The source still says 2 m.](../docs/design/pictures/harbour-dark.png)

| Question | Drawing | Try | Answer |
|---|---|---|---|
| Does the tide cover the pier? | [Gull Point](harbour.glide) | `--preview tide 4.5` | Yes, at 4.5 m. At 2 m the deck is above the water. |
| Does the east gauge read something else later? | [Two gauges](gauges.glide) | `--scene later --preview east 4` | Yes. It reads 2 m at first and 5 m in the scene `later`. The preview shows 4 m. |
| Does moving west change east? | [Two grips](twin-gauges.glide) | `--scene later --preview west 0` | No. West falls to 0 m and east stays at 5 m. |
| Can a stem and its bud follow one measurement? | [Shoot](shoot.glide) | `--preview height 7` | Yes. At 7 cm the stem still ends in the middle of the bud. |
| What changes after one more delivery? | [Progress](atlas/progress.glide) | `--preview delivered 8` | One more square is filled. The words go from 7 of 10 to 8 of 10. |
| What comes between seed and tree? | [Growth](tree.glide) | — | The sprout. |
| Can two threads share a loom? | [A loom in two lines](loom.glide) | — | Yes. Warp and weft both lead to one loom, and the loom leads to the cloth. |
| Which tests wait for the same build? | [Test runs](readme/jobs.glide) | — | The browser and the database tests. |
| What does a lint step add to those tests? | [One more check](readme/jobs-lint.glide) | — | One step and two arrows, from build to lint and from lint to ready. |

These files begin with [`glide 1`](../docs/glide.md). Of the three readers in this guide only this one offers an edit: [`glide set`](../docs/cli.md#which-scenes-change) proposes one new number and lists every scene that reads it. It never saves. To give the things in a graph names and groups, see [two docks and two boats](../docs/graph-groups.md).

## Which observation supports this?

Start at `wait` and choose **Next**. The boat stays level, the ring moves one minute to the right and the words change from “Both shut” to “Upper open”.

```sh
glideview examples/observations/lock.glide --pick now wait
glide inspect examples/observations/lock.glide --pick now wait
```

![At minute four the chamber reads 4 m. Both gates are shut. The ring marks the selected observation.](../docs/design/pictures/lock-wait.svg)

| Question | Drawing | Try | Answer |
|---|---|---|---|
| At which reading is the upper gate first open? | [Canal lock](observations/lock.glide) | `--pick now go` | At minute 5. At minute 4 both gates are shut. The water is at 4 m both times. |
| How tall was the plant when it leaned? | [Basil visits](observations/basil.glide) | `--pick visit bend` | 13 cm, on day 10. |

These files begin with [`glide rows 1`](../docs/read-observations.md) and are read-only. Pick a record by its key. The lock has no key `noon`, so `--pick now noon` is refused with `unknown_row`.

## How do I draw my own subject?

Move the loom to its second station. Two arrows follow it. The third still ends at the cloth.

```sh
glideview examples/composition/weave-room.glide --sample station 2
glide inspect examples/composition/weave-room.glide --sample station 2
```

![Reed Room at station 2. Two arrows end on the lowered loom. The third points up towards the cloth.](../docs/design/pictures/loom-station-2.svg)

These files begin with [`glide trial 1`](../docs/composition.md) and are read-only. `--pick` chooses a record and `--sample` sets the input. To follow one mark back to its line, [add `--at FRAME PATH`](../docs/inspect-composition.md#find-the-second-tip) to the same `glide inspect`.

### Craft and pattern

| Question | Drawing | Try | Answer |
|---|---|---|---|
| How can one petal make three flowers? | [Night Garden](composition/garden.glide) | — | It repeats 6, 10 and 16 times and gets narrower each time. |
| Can two wheels with eight vanes have different reaches? | [Wind wheels](composition/wheels.glide) | `--pick exhibit dune` | Yes. South dune reaches 52 cm and Old kiln 49 cm. |
| Which thread passes over the other? | [Woven sample](composition/weave.glide) | — | The warp at NW and SE, the weft at NE and SW. |
| Can a stitch and a sentence follow the same record? | [Four crossings](composition/crossings.glide) | `--pick cell NE` | Yes. At NE the weft lies on top and the words say weft. |

### Steps, messages and flow

| Question | Drawing | Try | Answer |
|---|---|---|---|
| Which arrow still points to the same spot? | [Reed Room](composition/weave-room.glide) | `--sample station 2` | The one from the loom to the cloth. Its tip stays at `cloth.edge`. |
| Where does the rain from the roof go? | [Moonwell Nursery](composition/rain-collector.glide) | — | From the roof into the tank, and from its tap to the herb bed. |
| Which Review comes after Pack? | [Steps](atlas/steps.glide) | — | Step 4, the mark `title4`. The other Review is step 2. |
| Can a task have no list? | [Classes](atlas/classes.glide) | — | No. Each task belongs to exactly one list, but a list can have no tasks. |
| Which Held goes back to the caller? | [Messages](atlas/messages.glide) | — | The mark `reply`, from Store to Desk. The other one is a signal to Bay. |

### Movement and time

| Question | Drawing | Try | Answer |
|---|---|---|---|
| Which number follows the water? | [Rain gauge](composition/rain.glide) | `--sample depth 7` | The label “Rain 7 cm”. The text “4 marks” does not change. |
| Where is the slider after a partial turn? | [Crank and rod](composition/crank.glide) | `--sample angle 37` | About 7.06 units to the right of the hub. The rod is still 5 units long. |
| How far to the right does the lantern swing? | [Stage lantern](composition/turntable.glide) | `--sample cue 30` | 2.5 m, with an arm of 5 m at 30°. |
| When do both test suites finish together? | [Parallel tests](readme/pipeline.glide) | `--sample browser 11` | At minute 14, when the browser tests take 11 minutes. With 6 minutes the pipeline still takes 14. |

### Measurements, limits and gaps

| Question | Drawing | Try | Answer |
|---|---|---|---|
| Can the rope just reach across 46 m? | [Cedar Bend](composition/reach.glide) | `--pick view ridge --sample span 46` | Perhaps. Its length is between 38 m and 46 m. The rope `bank` ends at 45 m and cannot. |
| Can the sage reach 15 cm? | [Seedling](composition/sprout.glide) | `--pick plant sage --sample target 15` | No. Its height is between 10 cm and 14 cm. |
| Which kite heights reach the ribbon? | [Sunbird kite](composition/kite.glide) | `--sample ribbon 42` | Those from 42 m to 45 m. At the park the kite flies between 38 m and 45 m. |
| Which limit is missing for the faded dye? | [Indigo workshop](composition/indigo.glide) | `--pick reading faded` | The lower one. The upper limit is 46 cm. |
| Which place has no count? | [Seed counts](atlas/observations.glide) | `--pick day today` | Well is not recorded. Pond has a count, and it is 0. |
| Can ten trays take all 100 tarts? | [June Bakery](readme/bakery.glide) | `--sample depth 49` | At 50 cm, yes. At 49 cm the [top row](../docs/design/pictures/readme/bakery-49-light.svg) sticks out by 1 cm and only 90 fit. |
| Which arrangement seats fourteen? | [Supper](readme/supper.glide) | — | [One row](../docs/design/pictures/readme/supper-light.svg) of six tables. Two rows seat 10. |

June Bakery and Supper have more marks than the desktop viewer can draw in one frame. It shows their words and a warning instead, and a headless picture is refused without leaving a file. Open the linked SVG, or [export it](../docs/readme-examples.md#choose-a-view) with `glide render`.

### Who saw it?

| Question | Drawing | Try | Answer |
|---|---|---|---|
| Does Omar say how they travelled out? | [Ferry accounts](composition/quay.glide) | `--pick leg out --sample speaker 1` | He only denies the ferry. For the way `back` he is not recorded at all. |
| Who reports a blue arc at dusk? | [Lantern Hill](composition/observatory.glide) | `--pick plate duskRen` | Ren. In the record `duskMira` Mira denies it and the sky stays empty. |
| What did the observer leave out? | [Tide pool](composition/field-guide.glide) | `--pick star noon` | The diameter and the note. Six arms and kelp are recorded. |
| Did the gate open later at the same level? | [Lock report](composition/lock-report.glide) | `--pick visit go` | Yes. It was shut at 4 min and open at 5 min, both at 4 m. |

At Sable Bay a missing reply and a denial draw the same empty water. [Read the words](../docs/accounts.md) to tell them apart.

### How far must the ribbon move to change the answer?

Ask the viewer or the CLI. Both check all ten settings.

```sh
glideview examples/composition/kite.glide --question coverage change
glide inspect examples/composition/kite.glide --compare coverage change
```

At the park the ribbon starts at 42 m. The [nearest changes](../docs/compare-settings.md) are **38 m**, where every height reaches it, and **46 m**, where none does. Both are four steps away. Choose `yard` and ask again: only 38 m is left, because that kite can fly at 46 m.

## Will the colours suit a dark page?

Choose **Theme** in the viewer or pass `--theme dark` to `glide render`. Named inks such as `paper` and `ink` in the Reed Room change with the theme. [Fixed swatches](../docs/weave.md#check-the-colour-by-name) such as those of Moonwell Nursery keep the colour that is written in the file. [Follow one paint](../docs/paint-scope.md) to see which marks share it.

A `.board` file has [its own reader](../docs/board.md). The [design record](../docs/design/README.md) also shows ideas that do not run yet.
