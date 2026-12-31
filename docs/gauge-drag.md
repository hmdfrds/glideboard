# A gauge under a wrapping caption

Drag the ring from 0 to 1000000. Look at the number in the header while you hold it. Release the pointer without moving it again. The longer caption can now wrap onto more lines. The ring should stay at its maximum, even if the whole frame moves down the page.

## Why hold the earlier layout?

The caption above the gauge uses the same value ten times. Painting seven digits in place of one can push the track away from the pointer before the button comes up. Measuring only the two ends of a range can miss a longer intermediate reading such as 0.125. Permanent extra space would push short captions farther apart, even when nobody is dragging.

During a drag the active frame and the header show the live trial. Captions, controls and other panels keep the values they had at the start of the drag. [Release](../cmd/view/state.blood) updates the whole page. Escape restores the earlier trial.

In [the two gauges](../examples/twin-gauges.glide), select `later` and try east at 4 m. Drag west to 2 m. On the drawing, east returns to 5 m as west replaces its trial. The surrounding caption still says 4 m. Escape restores east to 4 m and west to 1 m.

Scrolling the track away, losing capture or changing the window size can interrupt the drag. The source file never changes.

## Reproduce the movement

Use this fictional input at a width of 320 points. The two endpoints are one step apart. Release after a redraw.

```text
glide 1
a = input 0 in 0..1000000 step 1000000
say "{a} {a} {a} {a} {a} {a} {a} {a} {a} {a}"
frame 160 124 {
  y = scale 0..1000000 to 112..12
  bar = rect (12,y(a)) (80,112) fill teal
  pull = handle a along y at x=80
}
```

| Earlier on release | Current while held | Current on release |
|---|---|---|
| ![The earlier viewer drops the selected value back to zero.](design/pictures/drag-original-dark-released.png) | ![The gauge rises. The header reads 1000000.](design/pictures/drag-fixed-dark-held.png) | ![The longer caption wraps and the gauge stays high.](design/pictures/drag-fixed-dark-released.png) |

In both appearances the top of the canvas started at 236.55 points. The earlier viewer moved it to 322.36 during the drag. The pointer was then outside the shifted track. Release brought the value back to 0. In the corrected viewer the canvas stayed at 236.55 while held and moved to 322.36 only after release. The value stayed at 1000000. The single-reference control kept the same canvas position and released at 1000000 in both versions.

## Check it with a headless window

Follow the [one-core queue](../HANDOFF.md#working-on-this-pc) on the shared PC. Use the local package cache, software rendering and a new output folder. These commands test the viewer of the same checkout.

```sh
blood test cmd/view
python tools/check_drag.py .wt/drag
```

The [script](../tools/check_drag.py) builds a disposable viewer with an [event driver](../tools/capture_drag.blood.in). It sends press, move and release through the window and presents each result before sending the next event. It checks the bar, the ring, the caption height and the final value. One reference to `a` instead of ten is the control. The short caption fits throughout.

A successful run saves 12 PNGs and one `measurements.json`. The report pairs each filename with its SHA-256 digest. The script reads the saved reports back and rejects a duplicate stage and a substituted picture digest. The single- and ten-reference grips can have the same position while their captions still differ. In both themes, substituting the released picture for the held one must also fail for the single-reference example. The ring stays put while the live header disappears. Check the process exit code before relying on any files.

The [scene tests](../cmd/view/wrap_tests.blood) also cover shrinking text, a second canvas, two grips in one frame, a resize, a scene change and cancellation. The headless window cannot establish how a physical pointer, keyboard or screen reader behaves. See [#25](https://github.com/hmdfrds/glideboard/issues/25) for device checks.

## Repeat the old comparison

The script of this checkout tests only its own viewer. The event driver calls functions of the viewer, so one driver cannot serve two versions for long ([#239](https://github.com/hmdfrds/glideboard/issues/239)). To see the lost value again, use Blood 0.0.21 with [a checker from that time](https://github.com/hmdfrds/glideboard/tree/5dccb1ef597ff7fbd77c68d67b9e8667550d9ffd) and [the viewer from before the drag fix](https://github.com/hmdfrds/glideboard/tree/40f6c39c841c853fea4effdd22ad0d80f870fe5d). Check out each revision in a folder of its own and run this in the first one, through the same queue. The lost value is in `ten-released` of both themes in the folder `original`, and `fixed` has the viewer of the checker's own revision.

```sh
python tools/check_drag.py .wt/drag --before PATH_TO_40F6C39
```
