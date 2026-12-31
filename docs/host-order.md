# Can a host cover a line with a later face?

A line crosses a solid green rectangle. The rectangle should cover the middle of the line. The three cards at the bottom show separate visible pieces, one ordered stroke stream and a deliberately unsafe mixture of a stroke and a triangle.

![Native test window with the last host bar at 150. In the right-hand card the line escapes through the face.](design/pictures/order-shared.png)

![The same test with the bar at 5. In the narrow test strip near the top right, the later green face covers the line.](design/pictures/order-separate.png)

These are fictional headless windows. Compare the small rectangle just right of the last red bar near the top of the first window with the corresponding rectangle in the second. The cards below it show why the difference matters at full size.

## Reproduce the difference

Blood 0.0.21 groups work into 256 ordered bands. Within one band a triangle has rank 1. A stroke has rank 3. Putting both in the last band can leave a line visible over a face declared later. Counting unused bands cannot tell a caller whether this will happen.

The [test](../cmd/order/order_tests.blood) makes 254 overlapping line and face pairs. It adds 15 disjoint strokes and one last stroke. Both histories use exactly the same number of records. Only the last stroke's position changes. Then the test adds a small triangle, a line and a face that overlaps the line. It reads the band of every stroke and triangle from the submission itself, for Blood 0.0.28 keeps the function that places them private. The [headless program](../cmd/order/main.blood) checks the band identifiers on the actual submission before capture.

| Last host position | Host band | Small triangle | Line | Covering face | Centre of the small sample at (825,26) |
|---|---|---|---|---|---|
| 150 | 254 | 255 | 255 | 255 | Red line |
| 5 | 254 | 254 | 254 | 255 | Green face |

The last card in **both** windows demonstrates the problem after reaching the last band. [The pixel check](../tools/check_order.py) samples a 3 × 3 region inside each shape. At y = 136, the reference and the single stream show the face at x = 160 and 480. The mixed stream shows the red line at x = 800. The checks also sample the uncovered line, the face away from the crossing, the original image after a second capture, and absence of any files in the working directory.

## What the viewer supports

Give each illustration its own clipped canvas. Submit the ground, strokes, curves, discs and label backings in order. Draw the label text on top. The [viewer](viewer.md#compare-prints) rejects a frame with more than 255 marks because the ground needs one of 256 stroke slots. A separate boundary test submits 256 strokes and 128 triangles on fresh canvases, then one extra of each. It checks the dropped count and the last admitted colour.

The demonstration gives the pictures no controls. Separate simulated inputs check ownership. At x = 40 the rear button receives the press. At x = 104 the front button receives it. At x = 180 its parent clips it away. Removing the front control between press and release must leave both actions idle. Tab and Enter still reach the remaining control.

An embedding application that interleaves other geometry or places controls over the picture needs its own check against the final submission and the visible hit areas. The successful standalone path makes no guarantee for arbitrary host content. Changes to the pinned SDK require repeating this exercise. Physical input, assistive technology and other devices still need human trials.

## Run the checks

Use [the local verification process](../CONTRIBUTING.md#verify-locally). The diagnostic is a separate entry point. The normal viewer never invokes it.

```sh
blood build glideorder.main -o ./order-proof.exe
python tools/check_order.py ./order-proof.exe
```

The isolated test program takes either no arguments or `--separate` and emits one PNG on standard output. It has no file capability. Use [the thread study](weave.md) to check a genuine opening in an illustration independently of this host test.
