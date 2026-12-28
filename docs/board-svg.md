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
| 0 | The SVG is complete. Anything the picture leaves out is named on stderr and in its description. |
| 1 | The board was refused. Nothing is on stdout. |
| 2 | The command was not understood. |
| 3 | Reading, painting or writing failed. |

A line that the reader cannot understand stops the export and is named by number.

## What is left out

- Icons, photos and links. The description names the box, never the file or the address.
- An arrow from a box to itself, or between a box and one inside it. The window does not draw it either ([#93](https://github.com/hmdfrds/glideboard/issues/93)).
- The end of a long note. The window cuts it too. The description has the whole text.
- Movement. The light on a flowing arrow stands still.

The exporter treats labels as literal text. It never fetches images or emits active links, scripts, animation or style sheets. A label can itself spell a URL. Fonts are not embedded. A reader without Segoe UI or Cascadia Mono sees another font, held to the same line widths by `textLength`.

The input limits are 65,536 bytes and 1,024 separators. After reading, the selected scene may contain at most 128 boxes and 256 arrows. Its page may contain at most 4 MiB. Separators are line ends and the signs `;`, `{`, `}`, `.` and `-`.

## Read the drawing

The title gives the board and chosen scene. The description follows the boxes and their contents, then the relations. Two boxes labelled `Till` get their source names, such as `Till (a)`. If an author also named a third box `Till (a)`, the description numbers the whole list. A line of code keeps its line ending so that a comment cannot swallow the next statement.

Reversing an arrow in an automatically arranged board can change its ranks. Pin the positions to compare just the direction. The [nursery](../examples/boards/nursery.board) uses three pinned cards. The [market](../examples/boards/market.board) includes groups, columns, code, a note and two separate sales.

## Decision

The command runs the board's own painter off screen and writes down the rectangles, curves, heads and text that it painted ([#111](https://github.com/hmdfrds/glideboard/issues/111)). Placement and card colours come from the captured scene. Before it writes a page, it matches the painted parts to the scene. A missing box, an arrow that ends at the wrong box or an unknown kind of paint refuses the whole page.

| Option | Why it was not chosen |
|---|---|
| PNG with a written description | The image stores words as pixels. Compare it with the same scene and a separate text description at both scales. |
| An SVG writer inside `boardview` | It adds a public call to the released packages and a second copy of every card style, which can drift from the window. |
| Blood's `mermaid` SVG writer | It has its own layout, so the boxes would stand elsewhere. |
| One shared list of paints for window and SVG | The cleanest shape, but it rewrites the painter while [#94](https://github.com/hmdfrds/glideboard/issues/94) changes it. |

Keep the five XML text escapes local. The other exporter is private to the separate drawing reader. Calling it here would add that reader as a dependency solely for escaping. Check punctuation and markup-like labels through this command. Revisit sharing if a third exporter needs it.

The cost is that the command reads the engine's list of paints, which Blood 0.0.21 does not promise to keep. A change of toolchain has to pass the checks below. To remove the feature, delete `cmd/boardsvg`, its check and this page.

## Check it

```sh
blood test cmd/boardsvg
python tools/check_board_svg.py ./boardsvg.exe
```

The `author` verification group builds the command and runs this check. The check turns one arrow around and requires that only that arrow, its words and its sentence change. It also breaks a good page in several ways and requires that each one is noticed.

It does not compare pixels. For that, capture the same scene from the window, open the SVG in a browser at the same scale and compare the two in Light and Dark.
