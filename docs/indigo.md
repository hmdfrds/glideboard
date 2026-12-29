# Will the dye reach the seam?

A maker wants to keep a seam clear of indigo. In this fictional wash the dye travels between 38 and 46 cm. The plan puts the seam at 42 cm. Some possible lengths reach it. **Move the seam to 47 cm to keep it clear.** At 46 cm the dye could still touch the thread.

```mermaid
flowchart LR
    A["Start · 42 cm<br/>Some lengths reach"] -->|"4 steps left"| B["38 cm<br/>All reach"]
    A -->|"5 steps right"| C["47 cm<br/>None reach"]
```

The nearest change sends the seam left. Avoiding contact sends it right.

Open [the cloth](../examples/composition/indigo.glide) in the [viewer](preview-question.md). Follow the dashed stitch to the dot and the number beneath it. The repeated flowers decorate the cloth. The two measurements come from the selected record.

```sh
glideview examples/composition/indigo.glide --question reach change
glideview examples/composition/indigo.glide --question reach none --try 47 --theme dark
```

Read **Start**, the question and **Preview** separately. The second command starts at 42 cm, asks for **None** and shows 47 cm. Press Escape to return to 42 cm.

## Check the answer

The [comparison](compare-settings.md) tries every whole centimetre from 38 through 47. Touch counts. The shortest possible reach, 38 cm, sets the last seam that guarantees contact.

| Seam | Lengths reaching the seam | Nearest change |
| --- | --- | --- |
| 38 cm | All | 39 cm |
| 39 to 42 cm | Some | 38 cm |
| 43 to 46 cm | Some | 47 cm |
| 47 cm | None | 46 cm |

```sh
glide inspect examples/composition/indigo.glide --compare reach change
glide inspect examples/composition/indigo.glide --sample seam 43 --compare reach all
glide render examples/composition/indigo.glide --compare reach change --width 960
glide inspect examples/composition/indigo.glide --pick reading faded
```

At 42 cm, **Change** and **All** both suggest 38 cm. At 43 cm, **Change** suggests 47 cm, four steps away. **All** still requires 38 cm, five steps away.

[Follow the reading](inspect-composition.md) from `pick.key` to `classification.low` and `high`. Both records end in `46`. Check each bound's cell key, column and byte range against the same input. Read `classification.input` for the tested seam and its unit, then `result` for the current answer. Keep every value in `comparison.nearest` and check it against `comparison.rows`.

- Choose `faded` to see a missing lower bound. The upper bound still reads 46 cm. The class is `missing` and a comparison stops with `missing_evidence`.
- In a copy, change `loom 38 46` to `loom 38 45`. Now **Change** at 42 cm offers both 38 and 46 cm, just as the [kite at the park](compare-settings.md) offers 38 and 46 **metres**. At 46 cm the new cloth already satisfies **None** in zero steps.

## Draw it another way

A second author started with the [question](https://github.com/hmdfrds/glideboard/issues/59#issuecomment-8174635935) and the working guides. The [strip](../tools/indigo/strip.glide) uses a ring, dashes and a pointer. Its first attempt used centimetres as a drawing coordinate. The [model guide](models.md#write-the-model) supplies the missing step. Divide a length by 1 cm, then scale and position that number.

| Drawing | Mark at 42 cm | Horizontal position |
| --- | --- | --- |
| Flowered cloth | `marker.point` | 25 + 30 × 4 = 145 |
| Wavy strip | `needle.foot` | 36 + 24 × 4 = 132 |

```sh
glide inspect tools/indigo/strip.glide --pick record full --sample seam 42 --compare contact change
```

Both drawings use the physical seam in the caption and comparison. Their positions differ because the rulers differ.

The flowered cloth is the working example because it labels all ten seams. The strip labels only three. We keep it as an independent check on the placement rule. For example, an anchor at 42 can still have a pointer drawn at 43. Check the pointer itself as well as its anchor. Revisit which drawing to teach first if readers mistake the flowers for measurements or struggle to follow the ten ticks.

## Read the cloth in Malay

In a copy of the flowered cloth, replace only the last line. The three references keep their order and units.

```text
say "Celupan nila. Had bawah ialah {reading.low} dan had atas ialah {reading.high}. Kedudukan jahitan ialah {seam}."
```

The author supplies these words. The controls, comparison and fallback `not recorded` stay in English. The [automated checks](../tools/check_indigo.py) compare visible SVG words with the description and native captions with their expanded literal text on the same host. They use Latin letters and digits. Translation quality, missing glyphs on other systems, reading without colour and physical prints need separate checks.

<details>
<summary>Reproduce the grey edition and six pictures</summary>

Keep the Malay line and replace just the six swatch values for Grey. The drawing turns grey. Controls and highlighted rows still follow the theme.

| Ink | Colour RGB | Grey RGB |
| --- | --- | --- |
| linen | 255,249,232 | 255,255,255 |
| midnight | 16,27,58 | 22,22,22 |
| indigo | 37,64,123 | 68,68,68 |
| flax | 135,204,222 | 184,184,184 |
| saffron | 255,188,86 | 213,213,213 |
| madder | 184,52,38 | 116,116,116 |

For PNG use `glideview FILE` with the arguments below followed by `--width W --height H --theme THEME --headless-render NEW.png --frames 2`. For SVG use `glide render FILE` followed by the arguments and `--width W --theme THEME`. Save the output bytes to a new file. Follow the [shared PC queue](../HANDOFF.md#working-on-this-pc) where applicable.

| Picture | Edition | Size | Theme | Arguments |
| --- | --- | --- | --- | --- |
| PNG · starting seam | English | 960 × 1380 | `light` | `--question reach change` |
| PNG · preview | English | 960 × 1380 | `dark` | `--question reach none --try 47` |
| PNG · longer reading | Malay | 320 × 1600 | `dark` | `--question reach change` |
| SVG · ten settings | English | 960 wide | `light` | `--compare reach change` |
| SVG · guarantee | Grey | 320 wide | `dark` | `--compare reach all` |
| SVG · missing observation | English | 960 wide | `light` | `--pick reading faded` |

The [models group](verification.md) also uses 1600-pixel-tall windows at both widths in Light and Dark. It checks the original dot, then challenges the grey drawing with a second dot at 46 cm while the seam still reads 42 cm. Removing a number or shifting it off its tick must also fail.

In the SVG, the centre of the dot can still read `145` while a transform shifts it one whole tick. The [print check](../tools/indigo/print.py) follows the frame, clip and scale to the dot. It also moves just the backing of the number 42 over the dot. Both damaged copies must fail even though all the words are unchanged.

The numbers need their own check. Widen the opaque panel behind 47 to the full ruler and it can hide 38 through 46. Extend the panel behind `cm` up over the ruler and it can hide all ten. Both changes must fail even when the dot stays visible.

</details>
