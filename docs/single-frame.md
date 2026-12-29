# Fit one drawing into a page

Use `glide render FILE --frame NUMBER WIDTH HEIGHT` to fill a specific space with one drawing. Give the final size in whole pixels, from 1 to 1600 on each side. The SVG has that exact outer size. The drawing keeps its proportions and sits in the centre, or a plot together with its [numbers and lines](plot-axes.md). The options for a selection and `--theme` work as on a full page. [Build the CLI](cli.md) first.

## Which reading goes with the picture?

The [canal lock](../examples/observations/lock.glide) has a section and a plot. Choose the second drawing. In Windows Command Prompt, use a new output filename for each export.

```bat
glide inspect examples/observations/lock.glide --pick now go
glide render examples/observations/lock.glide --pick now go --frame 2 400 236 --theme light > go.svg
glide render examples/observations/lock.glide --pick now wait --frame 2 400 236 --theme dark > wait.svg
```

Both readings are 4 m. The plot has [numbers at its ends](plot-axes.md), 0 min and 5 min below it and 0 m and 5 m at its left side. So the ring at the right end is minute 5 for `go`, and the one a fifth further left is minute 4 for `wait`. The two lines below say which column runs in which direction, `time  0 to 5 min  ·  left to right` and `level  0 to 5 m  ·  bottom to top`. The numbers keep the 12 pixels and the lines the 14 that they have on a page, and the plot is fitted into the space that is left. In the box of 400 × 236 it is drawn at about two thirds of its own size. The SVG title gives the key. Its description includes the gate state, the values of every row, the scale and any notice about missing or overlapping points. The table and page heading stay off the drawing. The description of a drawing without a plot, like the section of the lock, has only the selected row and no notices. No description has the names and codes of fixed inks or the links of a graph. Read the full table with [the observation commands](read-observations.md).

| Input | What to count from 1 | What to select first |
|---|---|---|
| `glide 1` | Drawings in `panels` with `kind` equal to `drawing`. Skip captions and graphs. | Scene and optional preview |
| `glide rows 1` | Entries of `frames` in order | The pick name and row key |
| `glide trial 1` | The `number` on each entry of `frames` | A pick, a sample, or both when declared |

Run [`glide schema`](cli.md#discover-commands) and use the selected reader's `commands.render.flags` entry for `--frame`. Resolve `frames_from` on a complete inspection of the same input and selection. A check summary can contain a count in place of an array. For a composition, keep the original frame number for [`inspect --at`](inspect-composition.md). A mark keeps the same ID it had on the full export. For example, the second lock drawing has the group `frame-2` and the selected mark `mark-1-dot-go` because the observation painter indexes frames from zero.

Use `--width` for a full page. Use `--compare` to include a comparison table. Neither option can accompany `--frame`. The native viewer and the separate `.board` reader keep their own layouts.

For a Blood application, pass the document and selection to `render_frame`, or the source bytes and selection to `render_rows_frame` or `render_art_frame`. Each call resolves the reading and drawing together. Give the theme and a `FrameBox` with the number, width and height. Only use `FrameExport.svg` when `ok()` succeeds. Otherwise read `errors`. A side outside of 1 to 1600 gives `render_limit`.

## How do you embed it?

Use the file as an image and give the reading as its alternative text.

```html
<img src="go.svg" width="400" height="236" alt="Canal lock. At 5 min the chamber reads 4 m. Gates — Upper open.">
```

A browser takes the name of an image from [`alt`](https://www.w3.org/TR/html-aam-1.0/). The title and description inside of the SVG are for a reader that opens the file itself. So a notice about a missing point stays unseen on your page. Read `notices` in `glide inspect` with the same selection and put what they say into `alt` or the text beside the picture. Every export names its parts `title`, `desc`, `clip-0` and so on. Two exports pasted into one HTML page would share these names. The second drawing could then be cut to the size of the first one and be read with its title. Keep each export in its own `<img>`.

In a `glide 1` document the description has every caption, also when the document has several drawings. No caption belongs to one drawing alone.

## What happens when a label is too small?

Try the second [Night Garden print](../examples/composition/garden.glide) at two sizes.

```bat
glide render examples/composition/garden.glide --frame 2 400 455 > blush.svg
glide render examples/composition/garden.glide --frame 2 400 236
```

At 455 pixels high the lettering for `studio` is 15 pixels high. The smaller box would reduce it to about 7.78. The exporter returns `label_limit` and names the occurrence and its source span. Enlarge the box or revise the label. The permitted range is 11 to 128 pixels inclusive. The [same label checks](label-edges.md) also protect contrast, placement and separation.

A missing drawing gives `unknown_frame`. A drawing too thin to cover one pixel on either axis, or a box with no room inside its margins, gives `render_limit`. These failures return status 1, a diagnostic on stderr and no SVG on stdout. Bad arguments give status 2. A shell can still create or truncate a redirected file. Check success before embedding the result.

## Why lay out a frame directly?

The [pipeline lesson](../tools/lesson_trace/stall.glide) has a reading of two sentences. Shorten it to `ADD waits.` and it takes fewer lines. A manual crop based on the previous position can cut off the drawing. Fitting a whole sheet also reduces its labels to make room for the text and margins. The direct export fits only the chosen drawing, so changing the caption alone changes the title and description and leaves the artwork in place.

A separate test drawing of 400 × 472 with one label shows the limit.

```mermaid
flowchart LR
  A["400 × 472 drawing"] --> B["400 × 236 space"]
  B --> C["200 × 236 drawing at x = 100"]
  C --> D["22 becomes 11 and fits"]
  C --> E["21.999 falls below 11 and is refused"]
```

Height limits this example. The layout compares exact thousandths before rounding any displayed number. A canvas with a grip reserves 10 pixels on each side. A plot reserves 8 for its selection ring even when a row is omitted. Its two lines take another 44 of the height, and more where they have to wrap. The numbers take 28 more, and 63 of the width for the lock. A box of 389 × 308 gives the plot of the lock its own size of 310 × 220. Below a height of 127 its numbers would come too close to each other. Then only the lines remain and the plot takes the room. The authored geometry stays clipped to the drawing. Fixed colours and backgrounds remain in force.

**The ground always stays.** The contrast of each label is measured against it. On another page's background nobody could promise that the label can be read. There is no option for a transparent drawing. In a `glide trial 1` frame `fill` sets the ground of the drawing. The rest of the box always has the paper colour of the chosen theme. Give the box the proportions of the drawing to leave no rest. A plot always has some paper around it for its numbers and lines. The size check applies at the exported dimensions. A host that scales the SVG down again also shrinks its lettering.

The [frame checks](../tools/check_single_frame.py) compare named occurrences, changed captions, boundary sizes and static output in both themes. Run `python tools/check_single_frame.py GLIDE --before OLD_GLIDE` with two compiled CLIs to compare full pages and two single drawings against the base. Name an example whose pages are meant to change with `--changed observations/lock`. Its pages must then differ and keep their title and description. All others must stay the same. These checks cover the SVG and its metadata. A real reader and assistive technology still need to try the embedded result.
