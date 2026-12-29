# Export a board as SVG

The experimental `boardsvg` command uses the window painter to export one scene of a `.board` file as a still SVG. Look for selectable labels and a description that lists boxes and arrow directions.

## Use it

```sh
blood build boardsvg.main -o ./boardsvg.exe
./boardsvg.exe examples/boards/nursery.board > nursery.svg
./boardsvg.exe examples/boards/nursery.board --scene later --theme dark > later.svg
```

Use `-` to read UTF-8 from stdin. The SVG goes to stdout and the input is never written. On Windows PowerShell 5.1, `>` changes the encoding, so run the command from Git Bash or `cmd`.

| Exit | Meaning |
|---|---|
| 0 | The SVG is complete. Missing images, icons, links, unrouted arrows and shortened notes have a notice on stderr and in the description. |
| 1 | The board was refused. Nothing is on stdout. |
| 2 | The command was not understood. |
| 3 | Reading, painting or writing failed. |

A line that the reader cannot understand stops the export and is named by number.

## What is left out

- Icons, photos and links. The description names the box, never the file or the address.
- An arrow from a box to itself, or between a box and one inside it. The window does not draw it either ([#93](https://github.com/hmdfrds/glideboard/issues/93)).
- The end of a long note. The window cuts it too. The description has the whole text.
- Movement. The calm version shows a fixed highlight in the middle of a flowing arrow. This styling does not generate an omission warning.

The exporter treats labels as literal text. It never fetches images or emits active links, scripts, animation or style sheets. A label can itself spell a URL. Fonts are not embedded. For labels, the SVG requests Segoe UI Variable Text, Segoe UI, Arial and then the browser’s sans-serif font. Code requests Cascadia Mono, Consolas and then monospace. The `textLength` attribute keeps the measured line width when a font is unavailable. Glyph shapes and heights can differ.

The input limits are 65,536 bytes and 1,024 separators. After reading, the selected scene may contain at most 128 boxes and 256 arrows. Its page may contain at most 4 MiB. The command counts each line after XML escaping, including repeated endpoint names, before saving it in the description. Separators are line ends and the signs `;`, `{`, `}`, `.` and `-`.

## Read the drawing

The title gives the board and chosen scene. The reader uses `Now` for an untitled board too. The description follows the boxes and their contents, then the relations. Two boxes labelled `Till` get their source names without quotation marks, such as `Till (a)`. If an author also named a third box `Till (a)`, or if two of these names read the same, the description numbers the whole list. Quoted arrow endpoints keep a label such as `A to A` distinct from the direction word. A line of code keeps its line ending so that a comment cannot swallow the next statement.

If a single opaque card or caption background covers all three corners of an arrowhead, the command refuses the picture. Try moving the cards apart or shortening the label. For example, two cards 100 points wide with left edges at 0 and 140 leave only 40 points for the word `warehouse` and the arrow. Moving the second card to 260 clears the head. A warning alone could be missed by a person receiving just the picture.

The check uses the rounded corners and the full extent of an opaque border in the emitted geometry. It cannot guarantee a clear route. Overlapping shapes can hide parts of a path together and low contrast can obscure a line. See [#96](https://github.com/hmdfrds/glideboard/issues/96) for native routing.

Reversing an arrow in an automatically arranged board can change its ranks. Pin the positions to compare just the direction. The [nursery](../examples/boards/nursery.board) uses three pinned cards. The [market](../examples/boards/market.board) includes groups, columns, code, a note and two separate sales.

The capture uses an 8,192-point square with a 16-point inset. It refuses boards that touch the far fit boundary, since a reduced drawing may also end there. It also refuses hidden table or block contents when a box doubles as a group.

## Decision

The command runs the board's own painter off screen and writes down the rectangles, curves, heads and text that it painted ([#111](https://github.com/hmdfrds/glideboard/issues/111)). Placement and card colours come from the captured scene. Before it writes a page, it matches the painted parts to the scene. A missing box, an arrow that ends at the wrong box or an unknown kind of paint refuses the whole page.

| Option | Why it was not chosen |
|---|---|
| PNG with a written description | The image stores words as pixels. Compare it with the same scene and a separate text description at both scales. |
| An SVG writer inside `boardview` | It adds a public call to the released packages and a second copy of every card style, which can drift from the window. |
| Blood's `mermaid` SVG writer | It has its own layout, so the boxes would stand elsewhere. |
| One shared list of paints for window and SVG | The cleanest shape, but it rewrites the painter while [#94](https://github.com/hmdfrds/glideboard/issues/94) changes it. |

Keep the five XML text escapes local. The other exporter is private to the separate drawing reader. Calling it here would add that reader as a dependency solely for escaping. Check punctuation and markup-like labels through this command. Revisit sharing if a third exporter needs it.

The cost is that the command reads the engine's list of paints, which Blood 0.0.25 does not promise to keep. The exporter refuses transformed or restyled runs that it cannot reproduce. A change of toolchain has to pass the checks below. To remove the feature, delete `cmd/boardsvg`, its check and this page.

## Check it

```sh
blood test cmd/boardsvg
python tools/check_board_svg.py ./boardsvg.exe
```

The `author` verification group builds the command and runs this check. The check turns one arrow around and requires that only that arrow, its words and its sentence change. It also breaks a good page in several ways and requires that each one is noticed.

### Compare with a PNG and words

Use this description alongside a nursery PNG. Plant the seed in the nursery tray, then watch the first leaf grow. The arrows lead from Seed to Nursery tray and from Nursery tray to First leaf. Both labels belong to arrows. Now reverse the first arrow. A reader who relies on the same description still gets the old direction. The SVG generates new words from the same scene as the drawing. A PNG with updated words can also convey the change, but its labels are pixels.

Run the following with a local Chromium headless shell. The [print verification group](verification.md) includes this comparison when given `--browser-shell`.

```sh
python tools/check_board_pictures.py ./boardsvg.exe PATH_TO_HEADLESS_SHELL
```

A separate window host paints the nursery and market at 1× and 2× in Light and Dark. It saves a PNG and reports the settled geometry for each. Align the first outline once, then compare rectangle bounds, text origins, advances, baselines and arrow tips within 0.02 points for rounding. A shifted box, deleted label or missing head must fail. A browser selects the SVG text and checks for visible ink in both images around words with at least two consecutive ASCII letters. A blank canvas must fail the ink requirement. A damaged PNG must identify its name and the failed loading stage.

The Chromium probe uses image load events before drawing to a canvas. Waiting on both `decode()` promises left the first pair unfinished in the headless shell with a virtual clock. With the same saved inputs, waiting on load events completed all eight comparisons. Each step records its name before waiting, so a timeout identifies the last operation.

These checks allow font rasterization to vary. They do not prove identical pixels, a reader's understanding or assistive technology support.
