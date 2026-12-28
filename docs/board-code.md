# Reading code inside a linked board

A board can show a smaller board inside a card. In this example, the host supplies `inside.board` to a card labelled **Look up a card**. The nested source contains the line `return cards.find(number);`. Its words use different colours. A second line, `//turn cards.find(number);`, has the same number of characters in a single colour.

## Compare three widths

Each image shows the same linked board at 112, 166 and 292 points of available width. Read from left to right. The first preview is too small for code. The next two should show a space after `return` and the final semicolon on both rows.

![Earlier Windows rendering. Letters collide in the narrow linked board on the left.](design/pictures/code-before-light-2.png)

The original painter positioned each run by scaling the width of a digit measured at 13 points. On Windows, Blood 0.0.21 draws very small text at a minimum of six points. Scaling down the step could start the next word inside the preceding one.

![The narrow code card keeps its background. The middle and right cards show two separate lines of code.](design/pictures/code-light-2.png)

The [painter](../pkg/boardview/draw.blood) measures each colour run at the size it sends to the renderer. Each word starts at the end of the preceding advance, including spaces. It leaves out a line below six points or when the entire line will not fit within the side margins. Increase the available width or open the linked board to read that line. In a comparison, an omitted row retains its coloured band. Its sign disappears with the text. Zoom in to see the sign and the words. The file stays intact.

At 112 points the original requested size was 4 points. The space after `return` began 7.03 physical pixels before the end of the word’s measured advance at 1× and 14.06 pixels early at 2×. These are differences in text positions. The new view omits both rows at this width. The two larger panels use 6.6875 and 13 points. In both themes and at both scales, their word positions matched the measured advances within 0.01 point and both rows showed ink in the final cell.

The commands below produce the other three comparisons in Light and Dark at 1× and 2×.

## Repeat the check

Use the pinned Blood toolchain, the local package cache and software rendering. On the shared PC, run each command through the [one-core queue](../HANDOFF.md#working-on-this-pc). Choose a new output directory. For the historical comparison, use Blood 0.0.21 and the tested revision in [#103](https://github.com/hmdfrds/glideboard/issues/103) and pass a clean checkout of [the earlier board](https://github.com/hmdfrds/glideboard/commit/a16384cb47209513c821cfd8e5d41863294294c2) as `--before PATH_TO_OLD_CHECKOUT`. Use the tested revision's fixture and checker for both runs. Only the board sources and their workspace come from the earlier checkout for the first set.

```sh
blood test pkg/boardview
python tools/check_board_code.py .wt/code
```

For an old and new comparison, `before-layout.json` describes the four `before-` images. `layout.json` describes the four revised images. Each entry names the PNG beside it and gives its SHA-256 digest. Swapping those digests must fail even when the theme and dimensions match. Check the process exit code before using a report. A failed run can leave partial files.

The [board tests](../pkg/boardview/code_tests.blood) check the six-point boundary, fractional zoom, accented text, a long line and the bands behind signed comparison rows. The [standalone host](../tools/board_code/capture.blood) draws each panel in Light and Dark at 1× and 2×. Its [checker](../tools/check_board_code.py) compares submitted origins with native measurements, probes pixels through the final punctuation and rejects a word moved by two pixels. It uses the same font on the same Windows renderer for both measurements. This check cannot establish legibility on other backends, fonts or physical displays.
