# Read a comparison sign

In Light and Dark, a green **+** marks a card added since the earlier board. A red **−** marks one that disappeared. A yellow **±** means a closed group contains a change. Zoom in until the group expands to see what changed. The shape carries the distinction even without colour.

On the comparison surface the centre of each sign follows the centre of the disk. The [painter](../pkg/boardview/draw.blood) uses the page colour for the bars. Each disk keeps its original position, fill and rim. Signed text in an arrow label, a table or a code row is still text.

## The same corners at eleven sizes

Each row goes from 12 to 22 logical points. The top row is new, the middle row removed, and the bottom row a closed tray with a changed child. At 2× the first two disks have about 20 and 22 physical pixels of colour inside the rim.

Before the fix, the font baseline put the plus below the centre.

![Before. Letter signs sit low in the green, red and yellow disks on Dark.](design/pictures/signs-before-dark-2.png)

The new painter centres the full sign, including the lower bar of ±.

![After. Centred bars inside the same disks on Dark.](design/pictures/signs-dark-2.png)

The check below reproduces the comparison in both appearances at 1× and 2×. It writes each pair to a fresh output directory.

In the earlier 2× captures the plus was 2.5 pixels below centre at 12 points, 3.5 at 13 and 6 at 22. The same three offsets at 1× were 1.5, 1.5 and 2.5 pixels. The results matched across Light and Dark. With the bars, the largest horizontal or vertical offset was **0.5 physical pixel** across all 132 signs. The checker tests all 12 displaced copies and four copies of the plus with the wrong ink.

## Reproduce the comparison

Run each command in the [one-core queue](../HANDOFF.md#working-on-this-pc) on the shared PC. Use the pinned Blood toolchain, the local package cache and software rendering. Choose an unused output directory. The commands below test the current painter. To repeat the original comparison, use Blood 0.0.21 and [the checker from before the toolchain change](https://github.com/hmdfrds/glideboard/tree/5dccb1ef597ff7fbd77c68d67b9e8667550d9ffd) and add `--before PATH_TO_OLD_CHECKOUT` with a clean checkout of [the original pair](https://github.com/hmdfrds/glideboard/tree/v0.1.1).

```sh
blood test pkg/boardview
python tools/check_board_signs.py .wt/signs
```

The [comparison tests](../pkg/boardview/signs_tests.blood) use fractional positions, quarter-point size increments and both scales. They exercise adding and removing cards and opening a group with a renamed child. The [native check](../tools/check_board_signs.py) builds each version offline in a disposable directory. It adds a [grid](../tools/board_signs/grid.blood.in) inside that copy so the test can call the original private painter. No public drawing function or type changes.

The [pixel check](../tools/sign_pixels.py) estimates the half-coverage boundary in linear light. On each scanline it uses the visible edges of the disk to isolate the sign. It compares the midpoints of their outer bounds on each axis, checks the stroke pattern and moves each large sign two physical pixels down on a copy. A displaced sign must fail the centre check. The solid bars must match the page. A grey plus with identical bounds must fail the colour check. The grid fixes the disk centres to isolate the signs. It cannot establish how an application scales the finished picture or how text is spoken on a device.
