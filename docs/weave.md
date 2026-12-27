# Which thread is on top?

The [Reed Mill sample](../examples/composition/weave.glide) uses four copies of a single crossing. Follow the *weft* across the top row. It disappears at the first crossing and continues over the second. Follow the vertical *warp* to see the opposite pattern.

| Light | Dark |
|---|---|
| ![The native window shows a blue weft, orange warp and a striped backing.](design/pictures/weave-light-native.png) | ![The same woven square in a dark surround. The text outside changes colour.](design/pictures/weave-dark-native.png) |

[Light SVG](design/pictures/weave-light.svg) · [Dark SVG](design/pictures/weave-dark.svg) · [The native view at 320 pixels](design/pictures/weave-narrow-native.png)

```sh
glide inspect examples/composition/weave.glide --at 1 NE.through
glide inspect examples/composition/weave.glide --text
glide render examples/composition/weave.glide --theme dark --width 960
glideview examples/composition/weave.glide --theme light --width 320 --height 820
```

## See through the gap

```glide
part crossing(upper paint, lower paint) {
  before = line (0,-20) (0,-11.5) stroke lower width 13
  after = line (0,11.5) (0,20) stroke lower width 13
  through = line (-20,0) (20,0) stroke upper width 13
}
```

The upper thread is 13 units wide. The two ends of the lower thread are 23 units apart. Five units of the striped ground show on either side of the upper thread. The gaps remain visible when both threads have exactly the same ink.

| Warp on top at the upper left | Weft on top at the upper left |
|---|---|
| ![Two black threads cross. At the upper left the vertical one continues without a break.](design/pictures/weave-mono-native.png) | ![The opposite alternating pattern. At the upper left the horizontal thread continues.](design/pictures/weave-mono-reverse-native.png) |

At the upper right, start at `(83,45)` in drawing coordinates. Walk nine units up to `(83,36)`. That point should reveal a thin straw stripe. At `(106,45)`, farther along the same row, the weft should stay visible whichever thread is uppermost.

| Change to the source | At (83,36) | At (106,45) |
|---|---|---|
| [Original](design/pictures/weave-narrow-native.png) | Straw stripe | Weft |
| [Remove the stripes](design/pictures/weave-plain-native.png) | Linen ground | Weft |
| [Turn only NE and exchange its arguments](design/pictures/weave-flip-native.png) | Warp | Weft |

The example states the pattern in its last line. When changing a crossing by hand, update the words too. `say` on its own records the author's words. It cannot tell whether they agree with the geometry.

## Check the colour by name

The host chooses colours for its page and controls. The print names four exact swatches, including its own linen ground. The label crosses the join between two bands. A solid linen panel keeps the letters on a single background.

Change `swatch weft = rgb(26,89,113)` to `swatch weft = rgb(27,89,113)` in a copy. The [edited print](design/pictures/weave-edited-native.png) may look identical at first. Read the key. The code for `weft` changes from `#1A5971` to `#1B5971`. For an agent, compare `swatches[].hex`, then read `value_span` in each original UTF-8 source. A rounded display channel is insufficient evidence of the author's intent. The test simulates RGB565 by keeping the upper five bits for red and blue and six for green. Both source colours become the same triple, `(3,22,14)`. The source spans still point to different literals. The native test separately records what the software renderer actually drew.

## Repeat the experiment

[Verify locally](../CONTRIBUTING.md#verify-locally) or run these checks against compiled tools.

```sh
python tools/check_weave.py PATH_TO_GLIDE
python tools/check_weave_view.py PATH_TO_VIEWER
```

- The [source and SVG check](../tools/check_weave.py) starts with four unbroken bands and cuts each underpass independently. It compares every interior region between stroke boundaries with the emitted segments. All 16 patterns have four single-crossing changes. Each of the 64 directed changes touches a 13 × 13 centre and four 5 × 13 arms, a total of 429 square units. The other three crossings stay fixed.
- The [native check](../tools/check_weave_view.py) samples the actual pixels. It compares the interior, excluding a two-pixel rim where the host can influence antialiasing. It runs the viewer separately for each capture. Compare Light, Dark and Light again for both the original and the red-channel edit. Each return to Light must repeat the corresponding bytes. The run includes 36 PNGs and two refusals of an unreadable label.

These checks cover one fictional sample, selected widths and a software renderer. Paper, other fonts and a reader's ability to trace the crossings need separate trials.
