# What the council could reproduce

26 December 2026 · Windows · design work for [#3](https://github.com/hmdfrds/glideboard/issues/3)

These results distinguish the earlier trial, inspection of Workspace source, small Blood experiments and illustrations. None measures the completed product.

## Can the existing trial update two labels from one value?

**No, for this example.** [D2 documents substitutions](https://d2lang.com/tour/vars/). This was a test of the earlier **Blood trial** supplied with [the Workspace record](https://github.com/hmdfrds/workspace/tree/89c2bc644c8ad3f99183d6ae13cba8c7492cd773/docs/design/trials/wiki-board). The upstream D2 renderer was outside this test. The executable is local and untracked. Its SHA-256 was `DF6AC3F579C114658806D460610A5758EC2E09EE430308735DDEEEF079169EC6`.

```d2
direction: right
vars: { amount: 90 }
roof: Roof
tank: Tank
roof -> tank: ${amount} L
meter: ${amount} L
```

Run `board.exe --headless-render out.png --frames 3` with `BOARD` pointing to this made-up file. Set `BOARD_STILL=1`, `BOARD_LIGHT=1`, `BLOOD_UI_PREFER_WARP=1` and `BLOOD_UI_FORCE_WARP=1`. Use the [single-core queue](../../HANDOFF.md#working-on-this-pc). The fixed-frame renders exited 0.

| Input | SHA-256 of the original PNG |
|---|---|
| `amount: 90` | `968572BD4C9B1D9EE93B1E3CB545521BE3DE811CDD1CFEC5B111A1936FBE42F6` |
| Change only 90 to 120 | `968572BD4C9B1D9EE93B1E3CB545521BE3DE811CDD1CFEC5B111A1936FBE42F6` |
| Control with `amount: 0` and both substitutions replaced by literal `120` | `427216FDD03DADED5B3F06C2415BCFAC74FD06E3537E9AEE935DC3F49A778B5B` |

The top render shows a dollar sign and a separate box for `amount`. The control below shows `120 L` on the edge and in the meter. This [pair of reduced screenshots](pictures/substitution.png) is for inspection. The hashes above refer to full individual renders.

The later [Workspace reader, lines 157–158](https://github.com/hmdfrds/workspace/blob/1e1dbf57dbcfc6dee6b153b205dea68ef4faac7e/pkg/board/read.blood#L157-L158) also skips a root `vars` block. That is a source observation. A new binding mechanism deserves a trial. This result alone does not settle its syntax.

## Risks found by reading Workspace

The first review used `1e1dbf5`. [The transfer comment](https://github.com/hmdfrds/glideboard/issues/4#issuecomment-8087499806) now names [`dd6e84b`](https://github.com/hmdfrds/workspace/commit/dd6e84bf7733117fc01f2c9ec1a654031a5613b6). In a local Workspace clone, `git diff --stat 1e1dbf5 dd6e84b -- pkg/board pkg/boardview app/boards.blood pkg/files/files.blood` showed two files, 33 insertions and two deletions. Inspection showed [closed-name sizing](https://github.com/hmdfrds/workspace/blob/dd6e84bf7733117fc01f2c9ec1a654031a5613b6/pkg/boardview/draw.blood#L358-L378) and [its test](https://github.com/hmdfrds/workspace/blob/dd6e84bf7733117fc01f2c9ec1a654031a5613b6/pkg/boardview/boardview_tests.blood#L116-L133). The paths cited below were unchanged. Test them in the extracted host.

| Case | What the code does | Consequence for the design |
|---|---|---|
| Scene value equals the base | [State.edit](https://github.com/hmdfrds/workspace/blob/1e1dbf57dbcfc6dee6b153b205dea68ef4faac7e/pkg/boardview/boardview.blood#L184-L196) compares displayed values. | Keep the explicit declaration even when the values coincide. |
| A gesture moves a card | [Release](https://github.com/hmdfrds/workspace/blob/1e1dbf57dbcfc6dee6b153b205dea68ef4faac7e/pkg/boardview/boardview.blood#L165-L181) can send both `left` and `top`. The view applies edits before the host replies. | Count physical lines per operation. A compound change needs one transaction. Reconcile rejected previews. |
| Pointer cancellation | In the transfer revision [Up and Cancel both send Drop](https://github.com/hmdfrds/workspace/blob/dd6e84bf7733117fc01f2c9ec1a654031a5613b6/pkg/boardview/draw.blood#L572-L573) under a grab. [Drop can call the writer](https://github.com/hmdfrds/workspace/blob/dd6e84bf7733117fc01f2c9ec1a654031a5613b6/pkg/boardview/boardview.blood#L153-L181) if movement set a hand. | Reproduce separately in the actual host. The source establishes a path to a request. Delivery and a disk write are unverified. Keep cancel separate from release in new controls. |
| Reader and writer disagree | [The writer](https://github.com/hmdfrds/workspace/blob/1e1dbf57dbcfc6dee6b153b205dea68ef4faac7e/pkg/board/write.blood#L18-L56) seeks standalone dotted statements. [Reading](https://github.com/hmdfrds/workspace/blob/1e1dbf57dbcfc6dee6b153b205dea68ef4faac7e/pkg/board/read.blood#L130-L182) accepts nested properties too. | Put `reed.left: 10` before `reed: { left: 20 }`. Request 40. Re-read and require 40 or an explicit refusal. A changed line alone proves little. |
| Chat appends a line | [draw_said](https://github.com/hmdfrds/workspace/blob/1e1dbf57dbcfc6dee6b153b205dea68ef4faac7e/app/boards.blood#L42-L58) combines displayed base text with proposed lines. | A new language with unique declarations needs a distinct preview operation. Preserve old chat behavior. |
| Another writer saves | [write_board](https://github.com/hmdfrds/workspace/blob/1e1dbf57dbcfc6dee6b153b205dea68ef4faac7e/app/boards.blood#L82-L99) reads again, but [held and save](https://github.com/hmdfrds/workspace/blob/1e1dbf57dbcfc6dee6b153b205dea68ef4faac7e/pkg/files/files.blood#L10-L31) normalize CRLF and perform separate checks and writes. | Check bytes at both boundaries. Do not infer a conditional disk write from an in-memory patch. |
| Something changes color | [Comparison](https://github.com/hmdfrds/workspace/blob/1e1dbf57dbcfc6dee6b153b205dea68ef4faac7e/pkg/board/compare.blood#L1-L13) deliberately ignores several style changes. | Show semantic changes in words. Review presentation edits separately. Red and green retain their old meanings. |

## What the pictures establish

The first four [design studies](README.md) are original SVG drawings, reviewed in a browser. The gauge sequence illustrates the competing edits. The separate native trials below use Blood. They show the proposed experience and its geometric targets. They are independent of the reader, layout and renderer still to be built. The lock artwork uses a different scale from its graph. Its four-metre levels align with one another in the illustration. The crank uses 25 drawing units per model unit and a rod of 125 drawing units throughout. The print series rotates 6, 10 and 16 copies of a single motif, with local horizontal scale `6 / count` and separate palettes.

## Running Blood on this PC

The handoff pins 0.0.21. [Blood's Windows bootstrap](https://github.com/anomalyco/blood/blob/v0.0.21/docs/windows-bootstrap.md#L17-L23) calls for Clang and LLD. The eight-test experiment originally reported `picked=8 executed=0` with `program not executable`. Initializing Visual Studio alone gave the same result. Adding the installed LLD directory and toolchain bin to the process path let all eight tests run. This uses the **linker** shipped with a local toolchain. The compiled experiments use Blood. Separate mathematical controls and pixel checks also used Python and PowerShell.

From a temporary package folder, in a fresh PowerShell process on this machine, use the setup below. Keep these environment changes local to the process. Nothing was installed.

```powershell
$vs = 'C:/Program Files/Microsoft Visual Studio/2022/Community'
Import-Module "$vs/Common7/Tools/Microsoft.VisualStudio.DevShell.dll"
Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=amd64 -host_arch=amd64 -no_logo'
$rt = "$HOME/.rustup/toolchains/stable-x86_64-pc-windows-msvc"
$env:PATH = "$HOME/tools/blood-0.0.21/bin;$rt/lib/rustlib/x86_64-pc-windows-msvc/bin/gcc-ld;$rt/bin;$env:PATH"
$env:BLOOD_CC = "$HOME/Projects/games/tools/LLVM-20.1.8/bin/clang.exe"
$env:BLOOD_THREADS = '1'
$env:BLOOD_JOBS = '1'
$q = "$HOME/Projects/games/.wt/salt-of-the-house-83-cool/tools/cool.py"
python $q --desk --minutes 10 --memory 3 -- blood test
```

Each package trial uses the shared queue. The temperature log was unavailable, so the queue serialized desk runs. No timing result below is a throughput claim. The `ui` trial separately used `python $q --desk --minutes 10 --memory 3 -- blood pkg lock --offline`. It found seven dependencies in the local cache, with `ui` at Blood commit `37743b769c9addf5c6ed0357caede6d6e8979992`. This says nothing about the private Git dependency in [#2](https://github.com/hmdfrds/glideboard/issues/2).

## Round 1 on Windows

All runs used native `blood test` with the setup above on made-up inputs. [The exact tests](experiments.md) are kept as design evidence. These are small experiments, independent of the Workspace packages.

| Package | Picked / executed / passed | What it measures |
|---|---|---|
| Established approaches | 8 / 8 / 8 | Editing scope, fixture patching, stale text, keyed rows, two vessel depths, a buffer model and a shared input. |
| New combinations | 7 / 7 / 7 | Linked outputs, rigid motion, selection, a caption splice, a handle and comparisons over an interval. |
| Blood UI | 3 / 3 / 3 | Real stroke and triangle **record counts** in `ui.canvas.Ctx`. |

All three runs reported `failed=0 skipped=0 refused=0` after the linker correction. A passing test can include detecting a failed design.

| Observation | Negative control | What we learned |
|---|---|---|
| Base 2, explicit scene 5, edit twice to 2 then 4 | Choosing by differing value ends at base 4 and scene 2. Choosing by declaration ends at base 2 and scene 4. | Preserve ownership through equality and reload. The model does not exercise the host writer. |
| Four lock rows, all 24 permutations × four selections | Raw index was wrong 72 times. Level alone was ambiguous 96 times. Unique keys found all 96. | The data supports a stable key. This comparison does not beat sorting the original rows by time. |
| Radius 3 and rod 5 at integer angles 0° through 360° | At 90°, interpolation between endpoint positions gives 5, while the right-hand geometric solution gives 4. | Animate a driving input where geometry must hold. This is a 361-sample calculation. |
| Water interval and ledge heights from 0 to 60 inclusive | All 115,351 ordered triples with low ≤ high agreed with enumeration. 37,820 were mixed. A binary midpoint loses all mixed answers. The strict-boundary variant erred 3,721 times. | A range can straddle a threshold. This checks the logic on a finite integer domain. |
| One controlled edit with a Unicode comment, CRLF and an equal number in prose | A global replacement changed the wrong bytes. The narrow handler changed the intended digit and refused six conflicts. | A span can preserve surrounding bytes on this fixture. The handler only understands this particular sentence. |
| 257 visible line requests and 129 triangle requests | One context retained 256 strokes and 128 triangles. Two fresh contexts retained 257 and 129 in total. | Count after lowering curves. Check [canvas overflow](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/ui/canvas.blood#L232-L240). Separate contexts alone establish neither pixel correctness nor order. |

## After round 1

With the [same queue and setup](#running-blood-on-this-pc), `blood test` in a new temporary package reported `picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0`. The [three tests](experiments.md#selecting-checking-a-sentence-and-guarding-an-edit) compare mechanisms. Each asserts the expected errors of its negative controls.

| Question | Controls | Result on these fixtures |
|---|---|---|
| Retain `wait` through eight changes to a time-ordered series | Its original sorted position returned the wrong row six times. Its original minute returned three wrong rows and lost one valid selection. | Unique key lookup matched all eight expectations, including clearing a missing or duplicated key. No identity across deletion and recreation was tested. |
| When can we say the readings match and the upper gate was shut then open? | Six possible integer levels per reading × two possible upper-gate states per reading gives 144 pairs. Six qualify. Static prose was wrong 138 times. Checking level alone was wrong 18 times. | Equality plus both required gate states agreed with the truth table throughout. No check for time order, lower gate, missing data or natural language. |
| Can unrelated edits survive? | In eight acceptable and eight unsafe cases, rejecting every change blocked seven acceptable edits. Checking the unique field and old literal alone admitted four unsafe edits. | Rechecking those plus capacity, axis and the transform flag accepted the eight good fixtures byte-for-byte outside the digit and rejected the eight unsafe ones. No host revision or disk race is modelled. |

The file experiment edits `wait.level` in a restricted assignment format. It ignores simple line comments and uses the equals sign only when exactly two fields result. The unit remains in place. It cannot parse strings, repeated scopes or a full document. A real edit also needs an authenticated host decision, a stable owner and [the postconditions](architecture.md#one-edit-in-detail).

## Drawing order on Windows

Which colour should cover the crossing? In every pair, **blue first, coral second**. In the first picture, the leftmost crossing is wrong. The middle pair has a hairline diagonal inside the orange bars.

![Blood rendered six overlaps. Both left crossings are coral. The middle and right pairs show the requested order.](pictures/order.png)

[Exact Blood source](experiments.md#which-overlapping-mark-wins). Run the same offline lock step, set `BLOOD_UI_FORCE_WARP=1` and `BLOOD_UI_PREFER_WARP=1`, and use the queue for each command. Use absolute executable paths for the queue. Both builds share the same locked dependency versions.

```powershell
python $q --desk --minutes 10 --memory 3 -- blood build layers.main -o layers.exe
python $q --desk --minutes 10 --memory 3 -- (Resolve-Path ./layers.exe).Path --headless-render observed.png --frames 3
```

The build and render exited 0. The headless Windows renderer reported one rebuild, a 600 × 100 viewport at 2× and four strokes. The PNG is 1200 × 200. A repeat to `replay.png` matched SHA-256 `8CCD31E450E4CA33653141F6E80CA058F76B926E8B18848CE901599E076F19A3`. No timing conclusion follows.

- **Left** uses a stroke and triangle in one canvas in opposite source orders. Both crossings were coral. [The Windows backend](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/ui/win/d3d12_win.c#L1332-L1365) draws triangles before strokes within a band.
- **Middle** makes each bar from two triangles. The crossing order was right at the test points, but some interior pixels differed from the expected solid fill.
- **Right** uses two different stacked canvas nodes for the back and front shapes. Both orders were right in the sampled interior. This approach spends nodes and draw bands.

The reviewer proposed a second build. Mark each shared diagonal with the [documented sharp-edge bits](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/ui/gpu/abi.blood#L572-L575) on its two incident triangles. Leave the outer edges alone. Use `sharp.exe` and the same command options. Exit 0. SHA-256 `0D71B74247BDAD442862D88ED8F60FD06AB5A0C692E09D60BB8EC037B91BAE55`.

![With sharp flags on the shared edge, the middle pair has solid bars. The leftmost order is still wrong.](pictures/order-sharp.png)

| Interior errors from left to right | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|
| Original, overlap of 3,292 pixels per column | 3,292 | 0 | 0 | 95 | 0 | 0 |
| Original, remaining bar of 2,428 pixels per column | 0 | 0 | 54 | 54 | 0 | 0 |
| Shared-edge control, overlap | 3,292 | 0 | 0 | 0 | 0 | 0 |
| Shared-edge control, remaining bar | 0 | 0 | 0 | 0 | 0 | 0 |

**How to check.** The initial point samples led to this wider, exploratory test. The sampling rule was fixed before the sharp-edge control ran. For each centre `c = 100 + 200i`, `i = 0..5`, take integer pixels `x = c−84..c+83` and `y = 86..121` inclusive. Compute `d = 4(2y+1−40) − 7|2x+1−2c|` from the two sloped edges. Ignore `|d| < 33` near antialiased edges. For `d > 0` in even-indexed panels expect RGB (40,158,224). Elsewhere expect (243,94,71). Compare with exact opaque pixels.

This tests a very specific overlap with a shared edge. Neither representation has won for arbitrary curves, text, clipping, transparency, cost, large numbers of layers, actual picking or other targets. Blood's pinned Windows path also declares [4,096 triangles and 4,096 strokes](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/ui/win/d3d12_win.c#L43-L50) across the frame. Confirm remaining capacity with the host. A series of canvases that individually fit can still exceed that total.

## Challenging the new tests

In a separate trial copy of the three tests, add the [extra assertions and four tests](experiments.md#four-additional-challenges). `blood test` passed 7 of 7 after the first round. These checks answer the new proposals. Three earlier cases are reruns.

- **Two authors.** Start with two integer readings in 0..5. Each author changes a different one to any different integer in that domain. The upper gate goes from shut to open. Of 900 combinations per acceptance order, keeping the last editor's preview of equality after both edits yielded 150 false positives and 150 false negatives. This tests arithmetic, with no timing or file model.
- **A moved scale and changed bytes.** A planted fault skipped the mapping check only when source bytes changed. It matched the correct guard on the original 16 cases. Changing `go.level` and the transform together exposed it. The ordinary guarded function refused.
- **A stale caption.** With fixed times, test equal levels and the two required upper gate states, then change one condition at a time, returning to the first pair. The four states detected every nonempty omission of the three conditions. Caching only by equality was wrong on two of the seven steps. An alternating true/false control can still pass that sequence. Include consecutive states with the same verdict too.
- **Points that coincide or leave a plot.** At minutes 4, 5 and 6 on the candidate 0–5 axis, projected x is 236, 290 and 344. At 5 the two points coincide and at 6 the selected point would be wholly outside the 310-wide frame. The two controls each counted only one coincident point and silently clipped or clamped the last. Each made two mistakes. Reporting multiplicity and out-of-range status matched all three expected tuples. This is a model of what to report. It does not exercise a pointer.

## Independent replays for round 2

The two testers wrote [separate Blood packages](replays.md) after seeing just the proposed mechanisms and claims. One test helper needed renaming before it would compile. To avoid counting cached results, the lead copied only each final package manifest and test source to a new scratch directory and repeated the queue command. The established tests reported `picked=9 executed=9 passed=9` and the new combinations reported `picked=5 executed=5 passed=5`. Both reported `failed=0 skipped=0 refused=0`. Two of the nine were deliberate replays of the level and edit fixtures. [The independent findings](checks.md#round-2) distinguish source confirmation, model results and user-facing work still to do.

## After round 2

Lead on Windows, 26 December 2026. In two new temporary packages the single-core queue ran `blood test`. The first reported `picked=9 executed=9 passed=9`. The real UI encoder test package reported `picked=3 executed=3 passed=3`. Both reported `failed=0 skipped=0 refused=0`. [Reproduction files](follow-up.md). The assertions include the deliberate failures of competing methods.

| Test | Result and limits |
|---|---|
| Find the **nearest different answer** | Given all 55 closed integer ranges with endpoints 38–47 m, try the ten possible integer ribbon settings. The answer is all, some or none reaching it. Searching the allowed settings agreed with an independent search by distance and enumeration of each integer height in all 550 cases. There were 20 ties and ten with no different answer in that domain. Testing only the two extreme settings suggested a farther change 464 times and omitted a tied option eight more times. |
| Unknown, invalid and no change | A missing lower bound and reversed bounds yielded no computed value. A closed 47–47 range stayed “all” throughout. A point at 42 changed class one step above 42. A real diagnostic must distinguish a bad range from missing data. |
| Catch a fake caption | The seven-step alternating sequence let a blind toggle pass. At fixed gate states, follow 3 m immediately by 3.5 m before restoring 4 m. The extra repeated false verdict exposed six wrong steps out of eight. Equality and an equality-keyed cache each missed two steps. |
| Retiming | With both levels at 4 m and gates held fixed, change `wait` through minutes 4, 5, 6, 4 with `go` at 5. A stale chronological conclusion was wrong twice. A simulated top-only rule missed one of the two requested identities at the tie. The reporting rule uses fixed expected keys. No actual UI Automation or hit testing. |
| Press without motion | Eleven positions on a 100-unit track, offsets −8 through 8, 187 presses. Absolute snapping changed 70 readings. Keeping the grab offset changed none in this integer model. Each endpoint remained reachable. The fixture also rejects a 2.25 m default on 0.5 m steps, a short axis and non-positive steps. |
| Two-by-two weaving | All 24 global depth orders of two whole horizontal and two whole vertical threads produced 14 of the 16 crossing patterns. Both alternating patterns were absent. A four-bit local choice changes one crossing independently in 64 directed toggles. |
| Print arithmetic | Real division gave 0.375 and 22.5° for sixteen petals. The integer control gave 0 and 22. |
| Two accounts | Two voices, two legs returning to the same quay, two row orders. Stable leg selection preserved all eight expected ferry reports. Taking the first row at that place was wrong four times. Inheriting an absent second account from the first voice was wrong twice. This checks stored yes, no and absent values. |
| Blood drawing bands | `ui.engine.band_place_rect` assigned a later band to the triangle for 255 overlapping stroke-to-triangle reversals. The 256th stayed at 255. A disjoint pair repeated 256 times stayed at band 0. The overlay counter was separate. These are actual encoder assignments. The tests do not render a saturated frame. |

The kite experiment measures the completeness of the *question asked*. The two endpoints of an observed height **are** sufficient to classify one fixed ribbon in this monotone example. The two endpoints of the **ribbon control** are often insufficient to locate the nearest changed classification. No claim is made about what a person understands better.

### A woven page drawn by Blood

This [native output](pictures/weave.png) is a deliberately small geometry test. Four canvases in a column show all sixteen ways for four crossings to meet. In rows 2 and 3, look at the third and second samples respectively. The blue thread at the top goes under one vertical strip and over the other. The thread below does the opposite. No fixed stack of four entire ribbons can express either of those alternating patterns.

![Sixteen woven samples. At each of four crossings an orange or blue strip passes on top. The two alternating patterns require local ordering.](pictures/weave.png)

From [the source](follow-up.md#native-threads), use the same queue, offline package lock and WARP environment as the layer experiment. Build with `blood build weave.main -o crossing.exe`. Run the absolute path of `crossing.exe` with `--headless-render observed.png --frames 3`. Build and render exited 0. The native renderer reported one quad and 384 strokes in a 528 × 512 viewport at 2×. SHA-256 `56BC16311773B6C97D3BAF1ADFD22E1579209DC63CB323261BFC556747BF9294`.

**How to check.** The first swatch is code 0, the last is 15, in reading order. Bits 0, 1, 2 and 3 correspond to top left, top right, bottom left and bottom right. Each swatch has a 256 × 256 pixel area at x = 16 + 256 × column and y = 256 × row, both zero based. Its crossing centres are the four pairs of 90 or 166 in that local area. At each, the 12 × 12 interior with offsets −6..5 must be blue RGB (26,89,113) for bit one and orange (227,108,55) for bit zero. All 9,216 pixels matched. For each of the 64 directed one-bit changes compare the whole translated swatch. In every comparison exactly 3,136 pixels changed, all inside the targeted crossing's 72 × 72 neighbourhood.

This shows one reusable local drawing in Blood. It draws a short extra segment at every crossing where blue passes in front. The test covers a fixed image and the differences between pairs, without a click, file edit, high-contrast trial or language parser.

### Challenge the new ideas

The third round produced additional controls. All four tests in the [Blood modelling package](follow-up.md#questions-and-gestures) and the one [encoder test](follow-up.md#the-host-can-change-ordering) passed on the queue with zero failed, skipped or refused tests.

| Question | Result on this fixture |
|---|---|
| Is a different class the answer to “when do **all** reach?” | In the same 550 cases, the nearest change of class and the nearest flip of the all-reach condition agreed in 360. In 170 the sets were disjoint. In 20 the first included an extra option. A user asking about a sentence must get the answer to that sentence. |
| Can I ask for a particular result? | Of 900 requests for a reachable different class, only 560 were covered by offering the closest class changes. A table of all ten settings already answers all 900. The 55 tables contain 145 runs of identical adjacent answers. Grouping is a presentation option. |
| Would a test notice Lina's two replies swapped? | Deriving expectations from the same swapped data passed all eight cases. A separately fixed key caught four errors. Keep each leg and speaker explicit, with “no account” distinct from “no”. |
| Can a drag get a different answer when the host coalesces moves? | Press at y = 80 on a 2 m gauge centred at 72. Release at 40 after either one move to 40 or eight four-unit moves ending at 48. The release minus the grab offset maps to 4 m both times. Using the last preview gave 3.5 m on the long trace. Adding each raw movement to the previous snapped position and snapping again gave 2.5 m. No native mouse events here. |
| Can every press reach every step? | With the pointer confined to y = 12…112, 63 of 153 presses on the nine interior steps missed an endpoint. Three extra units at each end left nine failures. Four or eight left zero. This bound depends on the specific integer grid, grab radius, rounding and capture assumptions. |
| Does the remaining band count suffice? | Start after 254 ordering reversals. Give Blood sixteen separate stroke bounds, fifteen at x = 0, 10, …, 140. A sixteenth at 150 versus 5 changes the encoder's conservative bounds. For a triangle at 145 followed by a stroke and triangle at 160, assigned bands were 255, 255, 255 versus 254, 254, 255. Counts and the final picture's requests were equal. The first sequence cannot put the final triangle in a later band. This measures assignment, leaving final pixels open. |

**A two-tone stress test.** On the original [weave](pictures/weave.png), take the sum of red, green and blue at the centre, 18 pixels above and 18 to the left. The 32 horizontal tops gave 228, 518, 228. The vertical tops gave 390, 390, 607. Mark a sample light if its sum is at least three times a threshold. At every integer threshold from 131 through 172, all centres go dark. The two off-centre samples gave the right orientation in all 2,688 cases. Above light and left dark means horizontal. The reverse means vertical. Equal samples mean ambiguous. The upper sample alone also identifies every direction in this particular range. At threshold 100, centres alone work and the two stripes give 32 ambiguities. This measures one way of losing colour in the original pixels. Actual print, readers and other palettes need their own checks.

**Fewer strokes, the same page.** A second [drawing order](follow-up.md#ordering-whole-ribbons) places whole ribbons behind, between or ahead of two upright ribbons wherever possible. Only the two alternating patterns need a local repair. On the same four canvases the native count fell from 384 to 264 strokes. That is 120 fewer (31.25%). The entire PNG matched the first one byte for byte. The direct pixel and locality checks passed again. Even 264 still exceeds a single 256-stroke context. A 14-pattern subset would omit the two all-one-direction pictures and cost 232 strokes in this ordering. This illustration uses opaque, square-ended, axis-aligned segments. Reordering arbitrary artwork, transparency, hits and frame time are separate questions.

### Round 3 independent runs

Each tester ran a separate [five-test package](follow-up.md#third-round-independent-tests). For the established alternatives a float needed an explicit type. The first three tests passed. The corrected run reported `picked=5 executed=2 passed=5 failed=0 skipped=0 refused=0 cached=3`. For the new combinations the run reported `picked=5 executed=5 passed=5 failed=0 skipped=0 refused=0`. These are the testers' runs. A later clean replay and an extra native test with the stripe intentionally removed did not return results before the PC restarted. Neither is counted. The [independent test record](checks.md#round-3) includes the separate scope checks.

## The same drawing in light and dark

**What ran.** A [static design study](pictures/appearance.svg), a [Windows System.Drawing preview](pictures/palette-proof.png) of its simple shapes and text, and separate calculations on the declared opaque sRGB values. The [native swatch from Blood](pictures/weave.png) was the reference. The paired study is a fresh drawing. The separate Blood palette and paired-view experiments did not run. No native theme switch, reader study or print trial took place.

[See the choices and source sketch](appearance.md). For foreground and background, convert each sRGB channel to a fraction `c`. Use `c/12.92` through 0.04045 and `((c+0.055)/1.055)^2.4` above it. Multiply the three linear values by 0.2126, 0.7152 and 0.0722 respectively and sum. The [contrast ratio](https://www.w3.org/TR/WCAG22/#dfn-contrast-ratio) divides the brighter luminance plus 0.05 by the darker plus 0.05. Compare before rounding.

- All ten named foregrounds cleared 4.5 against their assigned paper. All ten fell below 3 on the other paper. **All twenty foreground pairs within a scheme** fell below 3 against one another. A claim about the page alone cannot establish separation inside the picture.
- Put each default ink on five grounds, `#F8F3E1`, `#FFBB91`, `#B62D41`, `#1A5971` and `#E36C37`. Six of the ten combinations fell below 4.5. Trying the other default still left two failures. Choosing the better of black and white for each single ground rescued all six. This option applies to default type over a uniform known surface.
- Black over the blue yarn gives 2.71. White over the orange gives 3.25. Even extremes fail one side of this pair, and an intermediate ink cannot reach 4.5 against both. Put the label on its own paper. A separate reading lets an illustrator keep an intentional choice.
- The two fixed samples within that preview agreed on **all 65,536 pixels**. Each differed from the original native swatch at 2,368 pixels, all at the edges of the narrow stripes. Exact source colours and identical rendering by different systems are separate requirements.
- Both thread diagrams matched the expected paper and ink at all 131,072 pixel centres combined. Treating each point as paper or mark, the gaps identified the upper thread in all 16 directional checks. The same rule on the cloth gave 16 ambiguous readings. This deliberately removes colour. It tests the visible break in the line at this size only.

**Recheck the plate.** In the 1,200 × 476 study, use the 256 × 256 samples at (38,98) and (638,98), and the keys at (306,98) and (906,98). The native reference is (528,256) in the 2× PNG. In each square the axes are 90 and 166. The off-diagonal crossings have a horizontal thread in front. In the key a visible thread extends 13 pixels either side of its axis. Break the lower thread to 23 pixels either side of the crossing, leaving ten pixels of paper. Both threads start at 26 and end at 230. Compare the horizontal and vertical samples 18 pixels from each crossing in both directions. A gap in just the vertical direction means the horizontal thread passes over. Reverse for vertical. Reject ties. Evaluate final output size, clipping, transparency, antialiasing, high contrast, and physical print separately.

For a byte-level check use the saved PNG, SHA-256 `E7DBCD0CDB86B19D208A1D53B5F96498FD87D7F32CD86EA3F45921C0AD4EBFF7`. A browser rendering the vector study may rasterize type and edges differently. The study uses explicit breaks in the lower thread. The proposed program in [the notation sketch](appearance.md#a-drawing-anyone-could-change) instead covers those areas with the flat paper colour. Their equivalence on a native canvas needs a test.

## Do the examples fit the proposed grammar?

A small independent text check read the [sixteen printed rules](language.md#what-a-first-reader-must-understand) from this draft. It expanded the groups, choices and repetitions as regular expressions over tokens. Names, decimal numbers, strings, comments, newlines and the three example units were supplied separately. This checks the **shape** of an example. No Blood reader for the notation exists yet.

| Inputs | Result |
|---|---|
| The two chains, the shoot and the gauge | All four fit in each of three forms, LF without a final newline, LF with one, and a leading BOM with CRLF. |
| A comment between chains, a blank line with a trailing comment on the scale below it, a comment inside a frame, a quoted `#`, escaped quotes, and a scale with a decimal and a negative endpoint | All six fit. |
| Wrong version, missing step, malformed interval, missing scale name, wrong handle axis, unbalanced parentheses, a name beginning with a digit, unknown unit, missing digit before a decimal point, a stray dot, two broken sentences, two broken chains, no break after the header and two assignments on one line | All sixteen failed. |
| Lock, flower, mechanism and weave programs | All four use later features and failed the starter grammar as intended. |
| A zero step, 2.25 m on a 0.5 m grid, minutes instead of metres, an undefined scale, an unknown paint and a frame with zero height | **All six still fit.** A reader that checks syntax alone would miss them. Require separate [name, type and range checks](architecture.md#read-and-evaluate). |

To repeat, use the first four complete `glide 1` blocks in the [language examples](language.md) and substitute each fault in isolation. Treat a range such as `112.5..-12` as two signed numbers separated by `..`. Preserve original bytes when testing an editor. This scan discarded whitespace for matching, so it provides no evidence about round trips, ambiguity resolution, rendering or edits.

## Can a label stay in one place?

Try one opaque text colour across two touching areas. Keep the label exactly where it is when the reader switches between Light and Dark. Its ink can change. Where a label cannot stay, put it on a separate strip. This comparison assumes that putting a backing over the join would hide something important. A safe backing is an ordinary alternative where space permits, as in [W3C technique G18](https://www.w3.org/WAI/WCAG22/Techniques/general/G18).

Combine the six [adaptive names](appearance.md#first-palette-to-try), including paper, with the [five fixed grounds](#the-same-drawing-in-light-and-dark). These eleven surfaces give 55 unordered pairs. For each scheme take the two luminances plus 0.05, ordered `a ≤ b`. A suitable ink with luminance plus 0.05 equal to `x` needs one of the following.

- Darker than both, `0.05 ≤ x ≤ a / 4.5`.
- Lighter than both, `4.5 b ≤ x ≤ 1.05`.
- Between them, `4.5 a ≤ x ≤ b / 4.5`.

| Grounds | Direct in both | Light only | Dark only | Neither |
|---|---:|---:|---:|---:|
| Two adaptive | 10 | 0 | 0 | 5 |
| One adaptive and one fixed | 0 | 13 | 17 | 0 |
| Two fixed | 4 | 0 | 0 | 6 |
| Total | 14 | 13 | 17 | 11 |

For these pairs the middle option is always empty. Black or white is sufficient wherever an ink exists. No need to move a label across a theme switch. Keep fourteen direct and put the others on known paper from the start. All thirty that would otherwise move cross a boundary between fixed and adaptive colours. **That split is specific to this study.** For example, over adjacent pure black and pure white, `#757575` clears 4.5 on both while black and white each fail on one. Check the actual backgrounds. The calculation omits glyph shape, overlap, clipping and reading ease.

**Two-band focus.** A comparable idea for a control appears in [W3C technique C40](https://www.w3.org/WAI/WCAG22/Techniques/css/C40). On a single solid ground at least one band reaches a ratio of 3 if the bands have ratio 9 to one another. When the ground lies between them, the two ratios against the ground multiply to the ratio between the bands. A ground outside their range gives an even larger maximum. On a split ground each band can meet its own colour and disappear. Only test this as a fallback to the host's ordinary focus handling. A colour ratio alone cannot tell whether a reader finds a focus target.

### Check the colours that reach the view

Blood 0.0.21 can use a [floating-point table for sRGB](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/ui/gpu/abi.blood#L25-L101). Its [theme table checks draft colours](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/ui/tokens/theme_table.blood#L927-L955) before [packing linear channels](https://github.com/anomalyco/blood/blob/v0.0.21/pkg/ui/tokens/theme_table.blood#L699-L720). That second route rounds each opaque linear channel `v` to `floor(255 v + 0.5) / 255`. Do not decode these linear values again as sRGB.

For an invented grey label `#6F6F6F` on ivory `#F8F3E1` the direct ratio is 4.52209. Rounding the text alone gives 4.48297. Rounding both gives 4.48753. Sweep all 256 greys on the two papers and five fixed grounds. At 4.5 this is the only decision that changes when rounding just the text. Rounding both also takes `#C5C5C5` on `#1A5971` from below the threshold to above it. All ten stock text-on-paper checks still pass. All 55 placement outcomes above held for direct sRGB, the floating-point lookup and the rounded model. Distinct source blues `#1A5971` and `#1B5971` both become the linear bytes (3, 25, 42). A colour edit must compare the authored values.

These are arithmetic checks against pinned source. Nothing here shows that the existing host uses the rounded route or that a native label failed. Test the values actually consumed by the chosen path and the resulting view.

### Leave a gap or paint it?

The [weave key](appearance.md#a-drawing-anyone-could-change) interrupts the lower thread. The comparison here is on blank paper. Count each opaque rectangle or straight stroke as one piece, regardless of its colour.

| Method | Pieces for the sixteen patterns | Most in one pattern |
|---|---:|---:|
| The sketch, with two strokes per horizontal repair | 160 | 14 |
| The same recipe turned to need the fewest repairs | 136 | 10 |
| Cut four underpasses out of four threads | 128 | 8 |
| Order whole threads and repair one crossing where needed | 114 | 9 |

For the last row try all 24 orders. Give a whole thread one wider paper stroke beneath it only when it crosses in front of another. In patterns 6 and 9 toggle the top left decision to find a whole order, then restore that crossing with a paper stroke and a narrow one. Two patterns cost six strokes, twelve cost seven and two cost nine. The result uses the [earlier ordering idea](#a-woven-page-drawn-by-blood) for the flat key. The striped fabric in the native Blood experiment has different costs.

To repeat the geometric check, work in the doubled square of the plate. Partition **both** axes at `0 26 60 67 77 103 113 120 136 143 153 179 189 196 230 256`. These bounds include the ends, all patch edges and all widths. Sample one interior point per cell. The fixed recipe and the ordered one each agreed with the true gaps on blank paper across 16 × 15 × 15 cells. Reversing just the bottom right of pattern 6 changed 1,716 square units, entirely within its 46 × 46 square.

An actual gap can preserve a rule at (166,72) on a patterned ground. A paper stroke would erase it. The rule would also occupy a point used for the colour-free direction test, so that test needs a clear background. The piece counts give no native record count, ordering guarantee or timing. This is a geometry model.

**Why the ends matter.** At the top right, in ordinary drawing units, the horizontal repair runs from x = 68 to x = 98. The point (106,45) is eight units beyond the end. A round end on the paper stroke reaches 11.5 units, while the teal stroke reaches only 6.5. Their difference would leave a paper spot on the original teal line. Flat ends avoid it in the geometric model. Check the actual pixel and its neighbours in both palettes.

## Who said they walked?

The [Blood test](follow-up.md#questions-and-gestures) uses an independent key for the three ferry answers yes, no and absent. The final review asked whether those answers identify the speaker's actual words. They do not.

Take the four cells in the [journey sketch](language.md#two-accounts-of-the-same-journey) and keep a separate copy of the exact expected quotations. The only statement supporting a walk belongs to Lina on return. Omar's outward denial supports no alternative route. Try both speakers on both legs in both row orders. This gives eight selections for each trial.

| Change to the reported cells | Wrong ferry answers | Misattributed reports |
|---|---:|---:|
| No change | 0 | 0 |
| Swap Lina's two reports | 4 | 4 |
| Swap Omar's outward denial and Lina's return denial | 0 | 4 |

The last swap gives Omar the words “We walked.” A design that checks only ferry answers would miss it. Compare the speaker, leg, exact quotation or absence and the transport supported by that quotation. A statement about walking does not identify the streets taken. These results come from enumerating the supplied text in memory, separately from the earlier Blood test. No reader, assistive technology or print trial ran.
