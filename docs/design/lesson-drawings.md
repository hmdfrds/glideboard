# Can a drawing give the wrong address?

This stack grows towards lower addresses. Push 42 onto it. The stack pointer moves from 800 to 792. The smaller address is in the upper row. If the new label says 793, the picture is easy to print and wrong by one byte.

![Stack push. The word at 792 now holds 42. The word at 800 stays 17.](../../tools/lesson_trace/push.svg)

This is the hand-written comparison. The [Glide source](../../tools/lesson_trace/push.glide) draws the same four cells, labels and arrows. Change only the literal in `upperAddress` from `792` to `793`. The arrow still points to the same row. The unchanged sentence says 792.

## What catches the mistake?

The [Blood program](../../tools/lesson_trace/main.blood) prints the [reference readings](../../tools/lesson_trace/output.txt). It models byte addresses, a descending stack and five teaching stages. An empty cell lies outside the active stack even if the backing array contains zero there. The pipeline uses the [five-stage teaching model with a load-use stall](https://cs.brown.edu/courses/csci1952y/2024/notes/pipelined_cpu.html). A load can forward its result after the memory stage. The function named main in the drawing is the simulated caller. The program prints its result and exits successfully with status zero. These are fictional offsets and cycle counts.

| Question | Independent reading | Change one input | Wrong label only |
|---|---|---|---|
| Which word becomes the top? | 800 − 8 = 792. The old 17 remains. | Push 43. | `upperAddress` says 793. |
| Which byte comes first? | From address 640, hexadecimal 12345678 gives 78 56 34 12 in little-endian order and 12 34 56 78 in big-endian order. | Low byte 79 changes opposite ends of the two rows. | `address0` says 641, duplicating the next column. |
| Why wait one cycle? | LOAD at 120 reaches M in cycle 4. ADD at 124 holds in 4 and executes in 5. | Relocate the instructions to 220 and 224. The schedule stays put. | `addAddress` says 125. |
| What returns first? | The frames at 912, 896 and 880 return in reverse order. Seal returns 3, pack adds 1 and main doubles 4. | Start at 4 and the answers become 4, 5 and 10. | `sealAddress` says @881. |

Each new address is legal text. All four inconsistent Glide inputs passed `check`, `inspect` and export. All four inconsistent manual pictures parsed as SVG. The separate reading still gave the original address in every case. Compare the named mark to that reading and the program. Looking for a number anywhere in the SVG description can give the wrong answer because the description includes the labels too.

## Effort and fit

| Drawing and source | Glide lines | SVG lines | Lines changed in each | Marks | Labels | Whole page |
|---|---:|---:|---:|---:|---:|---|
| Stack · [Glide](../../tools/lesson_trace/push.glide) · [manual SVG](../../tools/lesson_trace/push.svg) | 71 | 72 | 2 | 59 | 13 | 448 × 416 |
| Bytes · [Glide](../../tools/lesson_trace/bytes.glide) · [manual SVG](../../tools/lesson_trace/bytes.svg) | 43 | 43 | 4 | 37 | 17 | 448 × 390 |
| Pipeline · [Glide](../../tools/lesson_trace/stall.glide) · [manual SVG](../../tools/lesson_trace/stall.svg) | 64 | 66 | 3 | 55 | 34 | 448 × 390 |
| Calls · [Glide](../../tools/lesson_trace/calls.glide) · [manual SVG](../../tools/lesson_trace/calls.svg) | 44 | 29 | 4 | 41 | 14 | 448 × 442 |

Each count includes comments and blank lines. The changed lines include both the visible values and the caption or description. Each deliberately wrong address changes just one line. The count measures these sources, with each text mark written on a separate line. It cannot predict how quickly a person will edit them.

In the two rows of bytes, coral marks the least significant byte and teal the most significant byte. Read the address above the box to see which byte comes first. The pipeline uses the curved arrow for the value forwarded from M in cycle 4 to X in cycle 5. The red box marks the wait for that value.

The hand-written pictures are 400 × 236. In the 448-wide Light and Dark exports, the inner drawing is 400 × 236 too. Fitting the entire taller page into the same space shrinks the text. The smallest pipeline label is size 13. At page width 386 the scaled size is 10.985, below 11, and export fails. At 387 it is 11.0175 and fits. [A direct frame export](https://github.com/hmdfrds/glideboard/issues/108) has a different job from laying out the whole sheet.

## Decision

All four ideas fit with the existing strokes and labels. The byte example draws each cell with a thick coloured stroke and a narrower paper stroke. A manual SVG can use a rectangle. Literal text breaks the connection to the data in all four drawings. A warning for every digit would flag the correct labels as well as the mistakes. Test [a label bound to a value](https://github.com/hmdfrds/glideboard/issues/109) before adding more shapes. Keep the exact program comparison because even a linked label can reference the wrong cell.

## Repeat the comparison

Follow the [build and queue instructions](../../CONTRIBUTING.md#verify-locally). Use Blood 0.0.25, a compiled Glide CLI and Python with assertions enabled. Supply the actual CLI path.

```sh
python tools/check_lessons.py PATH_TO_GLIDE
glide inspect tools/lesson_trace/push.glide --at 1 upperAddress
glide render tools/lesson_trace/push.glide --width 448 --theme dark > push-dark.svg
```

The check builds the teaching program offline in a temporary workspace, compares its output with the saved bytes, then checks the originals, the intended edits and the wrong-address copies in memory. It verifies every text mark in both drawings against independent calculations and expected words. It checks the selected address, the layout of the cells, both themes and the reading. Swapping LOAD and ADD in both pictures must fail even when the two drawings still match. Each operation has to share its address’s row. The check also exchanges the stage meanings, the stack headings, an address with a byte and the call and return headings. It tests the 386 and 387 width boundary in both themes.

The check compares the drawn pointer with the row that belongs to each address. It moves the final bend and tip down by one word in both versions. Both still say `SP = 792`, but now point to 800. The comparison must fail at `newTip`. It also checks the forwarding arrow, the four sides of the HOLD box, both directions across each call gap and the edges and openings of the eight byte boxes. Painting a border after its opening fills the first box. Giving the next box the same fill as its digits hides the 56. Both changes must fail, even with all the right numbers in the source.

The independent program output has SHA-256 `eb71d6b39a5e039c796d36840749f423ef1d57976f2d0627a03bdb51b45ae9a7`.

The [study record](https://github.com/hmdfrds/glideboard/issues/112) tracks a separate comparison of the intended edit in each format, label boxes, visible ink and arrow directions in a browser. A browser test cannot establish what a learner would notice or how a screen reader speaks the result.
