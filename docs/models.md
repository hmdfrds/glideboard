# One input, one sampled drawing

A [record](observations.md) names something the author has already observed. A model calculates a pose from an input the author declares. Both can appear in the same read-only [composition](composition.md). Choosing another row leaves the input grid alone.

The [kite comparison](classification.md) asks what holds for an entire interval at each permitted setting. It keeps a missing bound distinct from a class that no value can satisfy.

## Draw a pendulum at three angles

```text
glide trial 1
drive angle = 0 deg in -30..30 deg step 30 deg
let x = 72 + 54 * sin(angle)
let y = 22 + 54 * cos(angle)
frame 144 100 fill paper {
  string = line (72,22) (x,y) stroke ink width 2
  pivot = circle (72,22) radius 4 fill teal
  bob = circle (x,y) radius 10 fill coral
}
say "The cable is at {angle} from vertical."
```

At zero degrees the bob is at `(72,76)`. At −30° it is 27 units left of the pivot, and at +30° it is 27 units to the right. The y coordinate increases down the page. This is an angular construction. It gives no period, speed or report of a physical swing.

```mermaid
flowchart LR
 D["angle · −30°, 0°, 30°"] --> S["sin"]
 D --> C["cos"]
 S --> X["x = 72 + 54 × sine"]
 C --> Y["y = 22 + 54 × cosine"]
 X --> B["Cable end and centre of bob"]
 Y --> B
 D --> R["Caption"]
```

The line endpoint, bob centre and text refer to the same sample.

## Write the model

Place one `drive` after the optional table and `pick`, before swatches, local parts and frames. Give its numeric range and exact positive step. Include the unit on the default, after the two limits and on the step. A plain count has no unit. Both ends and the default must be reachable. A range can have up to 512 positions, including the endpoints.

Follow with up to 64 `let` declarations, each on its own line. Name the input, an earlier calculation or a required numeric field of the picked row. For example, `view.high` in the [rope drawing](measured.md) sets one end of a ruler. A computed term cannot use itself or a later declaration. Intermediate and final values must be finite with magnitude at most 1,000,000.

| Expression | Rule |
|---|---|
| Numbers, unary `+` and `-`, parentheses | Signed decimal literals use up to three fractional digits. Use `deg`, `m`, `cm`, `min` or no unit. |
| `a + b`, `a - b` | Units must agree. There is no implicit unit conversion. |
| `a * b` | At least one factor must be unitless. |
| `a / b` | The divisor must be nonzero. A unitless divisor keeps the unit. Dividing matching units cancels them. |
| `sin(angle)`, `cos(angle)` | Supply degrees. The result is unitless. |
| `sqrt(value)` | Supply a nonnegative unitless value. Use the nonnegative root. |

Multiplication and division bind more tightly than addition and subtraction. Equal precedences associate to the left. Use at most 16 nested groups, signs or calls and 256 expression nodes across the model for each record. Each use of a field costs one node, even when the same expression already read that field.

Keep calculations in `let`. Reference names directly in points, label offsets and transforms. A turn accepts degrees or a plain number. Other coordinates require drawing units. For example, `17 * (reach / 1 m)` gives 17 drawing units per metre. Keep [repetition](composition.md#place-a-part) tied to an exact positive count. Put `{angle}` or a term such as `{reach}` in the final reading or in [a label](label-values.md).

The drive remains exact in integer thousandths. Calculations use binary64. The one-million limit applies to each binary64 result, even if the rounded display would fit. For example, `1.1 * 900000 + 10000` lands just above the limit. Use `11 * 90000 + 10000` to express this boundary exactly. A short reading rounds to thousandths and marks a difference from the value used by geometry with `≈`. Do not reconstruct a coordinate or a comparison from rounded text.

## Ask the Blood library

```blood
let choice = glide.Setting { name: "angle", value: 30000 }
let c = glide.sample(source, glide.RowPick {}, .Some(choice))
```

The source is UTF-8. Use `sample_bytes` for untrusted bytes. `30000` requests 30 degrees in thousandths. Use `.None` to restore the declared input. Pass a named `RowPick` to select an independent record. `compose` and `compose_bytes` keep their existing signatures and request the default.

- Check `c.ok()`. If it fails, inspect `errors` and retain the last good pose. Failed samples publish no partial frames, table, terms or captions.
- Read `c.sample` for the declared `driver`, inclusive `steps` count, exact `current` setting, `temporary` flag, total expression `work` and evaluated `terms`. The first term is the input.
- Follow `terms` on a mark, instance or anchor, or `term` on a word, to the calculation with that name. Each occurrence of the input or an earlier term has a `uses` entry. For each measured operand, `cells` gives the expression span and the address of the original number. The `statement` range includes literal operands as well. The byte ranges point into the same original UTF-8 revision, including a possible byte order mark and CRLF.
- Follow `links` for a named anchor and `parent` to include the transforms from the enclosing calls. A calculated value and a recorded observation have distinct references.

## Try two subjects

The [crank](../examples/composition/crank.glide) uses a radius of three and a rod of five in model units. At 90° the pin has horizontal offset zero and height three. The slider is four units to the right. The chosen branch keeps the slider to the right of the pin. A rod of length two works at zero degrees and fails at 90°. The evaluator checks the requested pose. A successful pose makes no promise about the others.

The [stage lantern](../examples/composition/turntable.glide) is five metres from its pivot. At both end cues its horizontal reach is zero. Halfway through the seven cues it reaches five metres, beyond both teal guides. Interpolating just the endpoints would miss that change.

This experiment has no clock, automatic playback or implicit movement between measured records. [The expression tests](../pkg/glide/drive_formula_tests.blood) and [sample tests](../pkg/glide/drive_tests.blood) cover invalid operands, arithmetic, grid choices, independent records and source references. [Inspect the calculation or export a pose](inspect-models.md) with the command-line tool. [Step through a model](viewer.md#step-through-a-model) in the native viewer.
