# Inspect a sampled drawing

A [model](models.md) specifies the permitted inputs. Sampling applies to the read-only `glide trial 1` format. Start with the [crank](../examples/composition/crank.glide). An observation, if present, still comes from its own named row.

![A drawing of the crank at 135 degrees. The pin has passed the top of the turn and the slider is moving towards the hub as the angle increases.](design/pictures/crank-135.svg)

## Choose a pose

```sh
glide schema
glide check examples/composition/crank.glide
glide inspect examples/composition/crank.glide --sample angle 135
glide inspect examples/composition/crank.glide --sample angle 135 --at 1 block.centre
glide inspect examples/composition/crank.glide --sample angle 90 --text
glide render examples/composition/crank.glide --sample angle 90 --theme dark --width 320
```

The [quarter turn in Dark](design/pictures/crank-90.svg) shows the shoe at horizontal position 200. Subtract the hub's x coordinate of 100 and divide by the scale of 25 to get a reach of four model units from the hub. The pin sits three units directly above the hub. A five-unit rod connects them.

- Read `trial.commands` in [the catalog](cli.md#discover-commands). `check` uses the declared settings. `inspect` and `render` accept one `--sample NAME VALUE`. Give a decimal number with up to three fractional digits. Omit the unit on the command line. Use the unit declared by the drive.
- Build an argument array. Reuse the exact value from `sample.input` for the selected setting. Pass `--pick PICK KEY` as well if a record is required. Omit each option independently to restore its declared selection.
- Require exit 0. For JSON also check `schema` equal to `glide-trial/1` and `ok` true. A render returns SVG bytes. Read the [output and error contract](inspect-composition.md#read-the-contract) before saving anything. Keep the source open for reading only.

## Follow the input in the JSON

1. In `glide schema`, `trial.drive_units` lists the permitted units including `deg` for angles and an empty string for a plain number. In a checked drawing, `sample` is present for a model. `name` and `unit` identify the input. `low`, `high` and `step` describe its closed grid. `steps` counts the permitted values, including both endpoints. Use integer thousandths for exact step arithmetic. `initial` is the declaration. `current` is the requested value. `temporary` is true for an explicit sample, even at the initial value.
2. `span` covers the name. `initial_span` and `step_span` cover the number tokens. `domain_span` covers the range and its unit. Use the original UTF-8 bytes, including any byte order mark. Each span has an exclusive end.
3. In `inspect`, `sample.terms` starts with the input. Each entry has its `name`, `value`, `unit`, `display`, name `span`, whole `statement` and direct `uses`. A reference gives a name, its use span and its declaration span. Keep repeated operands. For a measured term, use `trial.calculation_cells` to follow the separate `cells` entries to [the selected record and its source](measured.md#trace-the-arrow-as-an-agent). For example, `reach` refers to `rod` twice and `height` twice.
4. The selected anchor `block.centre` has a parent call `block`. That call places the shoe using `shoeX`. Follow the call's `terms` to that declaration and from there to `slider`. Follow each name in `uses` until reaching a literal statement or `angle`. Also follow enclosing calls and links to other anchors when tracing a transformed mark.
5. Each word of the caption has at most one `term` or `cell` reference. A term is calculated or requested. A cell is a recorded value. The caption can round calculated values and mark them with `≈`. Use the numeric geometry for measurements.

A mistyped input gives `unknown_drive`. A value between grid positions gives `off_grid`. A malformed number is a usage error. If the specified calculation cannot produce a pose, the diagnostic identifies the failing operator. Keep the last good result and report the rejected input separately. A failed request produces no partial pose or still. A successful request only establishes that pose.

[Try the same input in the viewer](viewer.md#step-through-a-model). Use Reset input to return to the declared angle without changing a selected record.

## Check another subject

```sh
glide inspect examples/composition/turntable.glide --sample cue 60 --text
glide render examples/composition/turntable.glide --sample cue 60 --theme light --width 320
glide render examples/composition/turntable.glide --sample cue 90 --theme dark --width 960
```

![The stage lantern at the middle cue reaches farther to the right than either guide.](design/pictures/stage-90.svg)

The [stage lantern](../examples/composition/turntable.glide) starts above the pivot. At [60°](design/pictures/stage-60.svg) the light reaches about 4.330 m, between the 3 m and 4.5 m guides. At 90° it reaches 5 m. At 180° it is below the pivot and the horizontal reach is zero again.

The [independent check](../tools/check_mechanism.py) bisects a distance constraint to find the slider on the right of the pin at all 361 integer angles. It checks the radius and rod length within 0.001 model units. A reflected solution can have the right length on the wrong side. A straight blend of the 0° and 180° positions gives a reach of five at 90°, where the actual model gives four. A two-unit rod can reach the track at 0° and fails at 90°. All seven theatre cues have a separate check.

[The command tests](../tools/check_sampling.py) trace the [pendulum example](models.md#draw-a-pendulum-at-three-angles), read a reordered table and check the exported marks, label clearance, and accessible text in both themes. The checks cover the given model assumptions. They do not establish a physical simulation.
