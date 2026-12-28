# Try five edits

Start with a question. Open the linked source in the [viewer](viewer.md) or run `glide inspect` on it. Keep that window open for comparison.

| What would you like to find out? | Source | Try changing |
| --- | --- | --- |
| Which Review comes after Pack? | [Steps](../examples/atlas/steps.glide) | Insert Seal before that Review. Rename the original Review to Approve. |
| Can a task have no list? | [Classes](../examples/atlas/classes.glide) | Make list membership optional and exchange the two boxes. |
| Which Held goes back to the caller? | [Messages](../examples/atlas/messages.glide) | Put Desk last and deliver the signal before the reply. |
| Which location has no measurement? | [Observations](../examples/atlas/observations.glide) | Change Garden to 14 seeds. |
| Which square changes with one more delivery? | [Progress](../examples/atlas/progress.glide) | Preview eight deliveries and check the proposed edit. |

## See the change

Use the [CLI build instructions](cli.md). Only the original `glide` command is needed for the prepared files. To try the same changes from a fresh starting point, also build the [offline example command](../cmd/atlas/). On the shared PC use the [build queue](../HANDOFF.md#working-on-this-pc).

```sh
blood build glideatlas.main -o ./glideatlas
glide inspect examples/atlas/steps.glide --at 1 title4 --text
glideatlas steps --select 4 --before Seal --rename Approve | glide inspect - --at 1 title4 --text
glideatlas steps --select 4 --before Seal --rename Approve | glide render - --width 960 --theme light > changed.svg
```

The commands use programs on the path. On Windows build with `-o ./glideatlas.exe`. Use a byte-preserving shell such as `cmd.exe` for pipes and redirection. Choose a fresh output filename. Check the first command on its own if a pipe fails. Discard output on failure.

Each `glideatlas` invocation starts with the same five examples to choose from. It writes one whole UTF-8 document to standard output and has no file or network access. Calling it without edit flags reproduces the prepared file. It cannot read an existing file, preserve a hand edit or save a selection for later. Use a copy when changing the prepared source.

```sh
glideatlas classes --lists-per-task 0..1 --swap | glide inspect - --at 1 listCount
glideatlas messages --lanes Store Bay Desk --order call signal reply | glide inspect - --at 1 reply
glideatlas observations --garden 14 | glide inspect - --pick day today --at 1 bars.garden
glide inspect examples/atlas/progress.glide --preview delivered 8
glide set examples/atlas/progress.glide delivered 8 --expect 7
```

For a full drawing, omit `--at 1 PATH` and inspect again. Replace `inspect` with `render` to get an SVG. Choose `--width 320 --theme dark` for a narrow page. The first four files use [local parts](inspect-composition.md). The last uses [one editable input](cli.md#which-scenes-change). Only `glide set` returns an edit proposal. It leaves the file alone.

## Check your answers

### Keep the second Review

```mermaid
flowchart LR
    A[Draft] --> B[Review] --> C[Pack] --> E[Seal] --> D[Approve]
```

Seal takes fourth place. The original fourth step moves to fifth and keeps its title mark `title4`. Its incoming line now starts at Seal. The earlier Review stays second.

A short graph such as `Draft -> Review -> Pack -> Review` returns to the same node. It has three distinct names. Use it for a return visit. For two separate steps with identical titles, the command allocates a number per occurrence. The number lasts for one invocation. Picking the fourth position again after an insertion would pick Seal.

```sh
glideatlas steps --select 4 --delete --append Review --rename Approve
glideatlas steps --select 4 --delete --append Review --select 4 --rename Approve
```

The first command must refuse with `selection`. A replacement can look identical at the same position. The second explicitly selects it. The [step tests](../cmd/atlas/steps_tests.blood) cover every initial selection and up to four insertions, appends or deletions before one rename. For that test only appends are allowed after deletion. See the tests for the separate reselection case.

Use `--select N` from 1, `--before NAME`, `--append NAME`, `--delete` and `--rename NAME` in order. Keep one to eight steps. A name takes one argument, including a literal such as `--delete`. Use visible single-line names of up to 32 UTF-8 bytes. A shorter name may still be too wide. The title backing must leave room for the dots at the narrow width. The [reader’s whitespace check](conditions.md#check-what-each-row-can-say) accepts a zero-width space. Check how the name appears in the intended font.

The caption starts with the step count. In the reading, a title containing a comma or a double quote goes in double quotes. An embedded double quote becomes two. The mark keeps the original title. Compare a fourth step called `A, 5. B` with two steps called A and B. The captions start with “4 steps” and “5 steps” even if speech skips punctuation.

### Follow the List end

The original task needs exactly one list. After the change `0..1` sits beside List, now on the left. The `0..*` beside Task still says a list can have any number of tasks. Trace `listCount` to the exposed point on List. Exchanging the labels could keep every character in the picture and give the wrong answer.

### Follow the reply

Desk calls Hold on Store. Store sends Held to Bay, then replies Held to Desk. The two arrows with the same payload start from different anchors on Store and have distinct recipients and roles. Follow the ordered links and the arrowheads. A reversed shaft alone can paint exactly the same line.

Reorder Desk, Store and Bay once each. Put the call first. A label midway along a two-lane crossing can cover the intervening line. The command puts it in the first gap from the sender. The [relationship checks](../tools/atlas_relations.py) exercise both orders in all six lane arrangements. These examples illustrate [association ends](https://developer.ibm.com/articles/the-class-diagram/) and [message roles](https://download.eclipse.org/modeling/mdt/uml2/javadoc/5.5.0/org/eclipse/uml2/uml/MessageSort.html). They provide no UML parser, scheduling or execution semantics.

### Distinguish zero from a gap

Pond has zero. Well has no count. The drawing compares Roof and Garden only. At one fifth of a drawing unit per seed, 1 and 999 give strokes 0.2 and 199.8 units long. Read the numbers beside them. A small stroke can disappear on a screen.

In a copy, change only Garden’s `1` to `14` in the row. The reading updates and a [condition](conditions.md) withholds the old bars and labels. Generating the example at 14 updates the row, condition, label and stroke together. The Garden stroke now ends at x = 38.8. The condition detects changed counts. It cannot check a hand-edited drawing. The [independent comparison](../tools/atlas_observations.py) rejects a 14-seed bar labelled 1.

Revisit this example when [measured endpoints](https://github.com/hmdfrds/glideboard/issues/68) and [linked labels](https://github.com/hmdfrds/glideboard/issues/109) can read the same cell directly.

### Count from the left

Only the eighth interior fills. The other nine squares keep their ink. For a count, prefer the prepared input and `glide set`. The number already drives the reading and the mask. `glideatlas progress --delivered 8` provides the same source as accepting that one edit. A stale expectation, 7.5 or 11 must fail.

The strip starts filled. A paper rectangle hides the remaining interiors. Restoring the borders and gaps last keeps ten outlines at every count from 0 through 10. The [paint check](../tools/atlas_progress.py) partitions the drawing at every rectangle edge, then compares each region with ten separate squares. An eighth square left empty and a ninth filled would keep the same total ink. For contributions with separate identities see [#77](https://github.com/hmdfrds/glideboard/issues/77).

## Choose how to edit

Keep the prepared file for reading, for a one-off change or whenever the source contains your own work. In the progress example, changing one number already updates the geometry and caption. There is no reason to regenerate the file.

Use the command when one choice changes several related facts. Moving a step can change its number, position, incoming line and caption. Moving the boxes or lanes rewires endpoints and label offsets. Changing Garden from 1 to 14 affects the row, condition, label and line endpoint. The command handles those dependencies for the five starting examples only. This costs a second program and a check that its defaults still match the files. Prefer the ordinary reader when one source edit can keep all the parts together.

## Repeat the comparison

Run `python tools/check_atlas.py PATH_TO_GLIDEATLAS PATH_TO_GLIDE` with the two programs built from the same checkout. The Windows [print group](verification.md#find-a-group) does this on a clean build. The atlas check compares generated and prepared bytes, reads the selected paths or cells, checks both themes at 320 and 960, and challenges each result with a wrong answer. It also tries a nonexistent step, end, message, row or input.

The [Linux check](verification.md#compare-the-linux-and-windows-cli) covers three other CLI exports. It does not run `glideatlas`.

Use `glideatlas --help` for the accepted flags. Integers use decimal digits without signs or leading zeros. Garden takes 0 through 999. The command accepts up to 64 arguments of at most 256 bytes each. A refusal returns 2 with an explanation on standard error. A write failure returns 3.

The [family index](atlas-families.md) distinguishes these five examples from the other 223 forms in the study. Use the [trial kit](https://github.com/hmdfrds/glideboard/issues/70) to prepare unfamiliar tasks. [Discovery](https://github.com/hmdfrds/glideboard/issues/67), [reader results](https://github.com/hmdfrds/glideboard/issues/17) and [devices and speech](https://github.com/hmdfrds/glideboard/issues/25) need separate evidence.
