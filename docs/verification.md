# Repeat checks after an interruption

Run `python tools/verify.py` for all six default groups. To split the work across shorter sessions, select groups and save a local record as each passes. A later run builds fresh binaries and runs every group you select, even if a previous run passed.

Use [Python 3.9+, Blood 0.0.28 and a compatible native toolchain](../CONTRIBUTING.md#verify-locally). On the shared PC, **submit every build or test run manually through the [one-core queue](../HANDOFF.md#working-on-this-pc)**. Substitute the entire verification command for `blood test` in that recipe. Set `BLOOD_UI_FORCE_WARP=1` inside the queue shell for every group. Wait for the previous job to finish. The verifier sets one job and one thread but does not enter the queue.

## Windows on pull requests

The [workflow](../.github/workflows/windows.yml) tests the [PR merge](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request) on two [standard GitHub-hosted Windows runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners). Both check the ordered parents and print the three commit IDs and tree. A [Linux job](#compare-the-linux-and-windows-cli) checks the same merge. A newer push [cancels obsolete work](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency) for that PR.

Use `windows-2022` for these pixel checks. On [Windows Server 2025](https://github.com/hmdfrds/glideboard/actions/runs/52303754262), rendering the unchanged Light example twice changed two pixels in each print. A single processor reproduced the difference. Recheck both themes, the unchanged example and the one-flower edit before changing images.

To migrate an older checkout, install the [pinned compiler](https://github.com/anomalyco/blood/releases/tag/v0.0.28), select the new toolchain, run `blood pkg lock` and inspect the change. During #138, `blood pkg update` against the old lock stopped at the local `boardview` to `board` edge. Rebuilding the lock resolved all 13 packages without expanding the grants. Require `blood pkg fetch --frozen` on the populated cache. The consumer reads the two resolved source directories under its own `BLOOD_PKG_CACHE`. The [store recovery test](../tools/check_recovery.py) takes the same lock to its disposable workspace and checks the existing external cache offline. The workflow fetches from the committed lock.

Not every change of Blood stops the build. Before moving to another version, compare its migration notes, `releases/migrations/to-*.blood` in the [Blood repository](https://github.com/anomalyco/blood/tree/v0.0.28/releases/migrations), with every name that the `.blood` and `.blood.in` files use, those under `tools/` included. Then compare the source of both versions for what the notes leave out. Between 0.0.25 and 0.0.28 two changes of a number gave no error. The size of a text run is kept in 64ths of a point instead of 16ths, which the notes say. A step of the wheel is 100 points instead of 24, which they do not.

Both jobs run the review tool's offline tests and install [Blood 0.0.28](https://github.com/anomalyco/blood/releases/tag/v0.0.28) using a pinned installer and archive digest. The [serial trial](https://github.com/hmdfrds/glideboard/actions/runs/52304787440) spent 374 seconds in the six groups and another 250 seconds before failing at the last board comparison. Running the two sets together saves time without rebuilding the CLI or viewer for each group.

- **Windows build and tests** runs all six groups with the image's LLVM, Chrome and software renderer. Require a complete report for this merge, positive native execution and all three browser probes. A default run without Chrome can finish with `browser: false` and fails this requirement.
- **Windows board compatibility** installs [both board packages](board.md#check-a-pinned-consumer) at the tested merge commit from the public upstream repository into an empty cache. It compares each fetched Blood file with the checkout, checks permissions and requires exactly 92 [external tests](../tools/board_consumer/caller_tests.blood) and both captures. These tests check the destination and saved text of label edits, including both repairs of a dotted name. They switch to a different card, a local override and an inherited field with a pending redo. They also check line preservation and a refused removal through Tidy and reopening. The arrow checks cover stroke counts, ink, continuity between consecutive pieces and the join to each tip in painting order in each theme. They do not compare every point along the route. A byte-equal picture alone cannot establish the owner of an edit. A released tag would miss changes in the PR. The [release check](review.md#verify-the-merge-and-close-the-issue) separately requires both reviewed package hashes and the annotated tag. It also fetches the workspace dependencies for the PR and runs the board header, code spacing, comparison sign and drag checks offline.

The desktop caller checks every byte of both [variable-font references](board.md#desktop-lettering). During the upgrade from 0.0.21 to 0.0.25 the 880 × 472 nursery changed by 2,173 pixels in Light and 2,183 in Dark on a Windows desktop with Segoe UI Variable Text. A repeat with v0.1.1 and 0.0.21 on that PC matched the [original references](board.md#what-moved). To isolate the change, we built two temporary workspaces with the same 0.0.25 UI sources and software renderer. The default build matched the new pair. Omitting only the [variable-font preference](https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/ui/win/text_win.c#L935-L938) reproduced both old PNGs byte for byte. The released dependencies keep the upstream defaults. Substituting either old image must fail.

With Blood 0.0.28 the same picture changed by 1,218 pixels in Light and 1,134 in Dark on that desktop, with the software renderer and with the default one. With the software renderer the build of 0.0.25 matched the previous references byte for byte in the same run. No card, word or arrow moved. Two changes in Blood explain all of it:

- **Corners, in Light only.** [The window behind the board](https://github.com/anomalyco/blood/blob/c3b7430d145ebedb7248e0b92a86780d14c8c211/pkg/ui/win/d3d12_win.c#L1235-L1246) was filled with the dark `#161618` in both themes. It is `#ECECEC` in Light now. That is 21 pixels in each corner and the largest step, 214 of 255.
- **Letters and the icon.** [Their edges are blended](https://github.com/anomalyco/blood/blob/c3b7430d145ebedb7248e0b92a86780d14c8c211/pkg/ui/win/shaders.hlsl#L560-L592) with the gamma and contrast of DirectWrite. The largest step is 42. A picture without a window uses [fixed values](https://github.com/anomalyco/blood/blob/c3b7430d145ebedb7248e0b92a86780d14c8c211/pkg/ui/win/d3d12_win.c#L3955-L3979), so a reference does not depend on the text settings of a PC. In an open window they follow those settings.

![Four enlarged pairs, 0.0.25 left and 0.0.28 right. In Light a dark speck in the corner of the window is gone. In both themes the star and the word Seed keep every place and their edges are a little fuller.](design/pictures/board-toolchain-0.0.28.png)

On Server 2022 the [two-release comparison](https://github.com/hmdfrds/glideboard/actions/runs/52307023745/job/161767866660) found identical PNGs for v0.1.0 and v0.1.1. Each differed from its original desktop reference in 62 pixels within the Seed star. The [first successful 0.0.25 board run](https://github.com/hmdfrds/glideboard/actions/runs/52314971487/job/161794816053) reproduced both hosted PNGs exactly. For 0.0.28 [one runner drew both versions](https://github.com/hmdfrds/glideboard/actions/runs/52850491621) twice. 0.0.25 gave the two digests stored until then. The new pictures differ from them by 1,187 pixels in Light and 1,103 in Dark, in the corners and on the letters as described above. The hosted caller uses `--windows-2022` to require the [full SHA-256 of each hosted PNG](../tools/check_consumer.py). The star preview in the log is for inspection. No pixels are ignored. Compare the old and new callers on one runner and inspect any changed region before updating a digest.

The [rotation and scale calculations](../pkg/glide/art_matrix.blood) use the standard library. With Blood 0.0.25, four Garden exports, Wheels and four Bakery exports changed only in circle and path numbers. The largest change in the printed decimal values was 10⁻¹³ drawing units. For example, Wheels moved from `290.3883476483184` to `290.3883476483185`. After parsing both as binary64, the difference was about 5.68 × 10⁻¹⁴ drawing units. Blood 0.0.28 moved it back. At exactly 45° and 315°, and whole turns from there, its sine is one step of binary64 closer to zero, because [the reduction](https://github.com/anomalyco/blood/blob/c3b7430d145ebedb7248e0b92a86780d14c8c211/std/math/trig.blood#L391-L407) now rounds half a quarter turn to the even one. The four Garden exports changed in 13 numbers each and Wheels in 8, only in the parts at those two angles, by at most 5.68 × 10⁻¹⁴. The twelve README exports kept every byte. Preserve full precision and check the emitted bytes. On a toolchain change, compare all five [composition fixtures](../tools/check_art_svg.py) and the [twelve README exports](readme-examples.md) against the previous files. Compare text, IDs, order, paint and geometry before inspecting decoded pixels at each SVG's own size. Changing bakery depth from 50 to 49 cm must visibly change the tray.

The [token](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#permissions) can read contents. Checkout discards credentials. The maintainer updates [action pins](https://docs.github.com/en/actions/reference/security/secure-use) through a numbered PR after checking the upstream release and full commit. Verify downloaded tool digests separately. Keep secrets, private logs and writable shared caches out of the job. Use the [fork review procedure](../CONTRIBUTING.md#check-a-pull-request) before allowing outside code to run.

Record the run link, attempt, base, head and tested merge in the PR. Check the log for actual counts and all steps. Compare both logged parents to the live branch tips. If the base moves, update the task branch and check the fresh PR run. A [rerun](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs) retains the original event and commits. A cancelled, skipped or pending run leaves verification incomplete.

Repeat historical comparisons with the relevant old source when a change needs them. Physical input, assistive technology and participant trials still need their own evidence.

### When the installer host is busy

The board job received HTTP 503 while fetching the installer in [#154](https://github.com/hmdfrds/glideboard/actions/runs/52355393425/job/161933404667), [#168](https://github.com/hmdfrds/glideboard/actions/runs/52386924689/job/162041426448) and [#169](https://github.com/hmdfrds/glideboard/actions/runs/52389984673/job/162051784620). The other Windows job succeeded each time. The steps overlapped even when [both succeeded](https://github.com/hmdfrds/glideboard/actions/runs/52386033899/attempts/1). A [job rerun](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs) also repeats checkout and the review tests.

The [Windows download helper](../tools/windows_installer.py) gives [curl](https://curl.se/docs/manpage.html#--retry) one retry for transient errors such as timeouts and 503. A brief outage can then clear without repeating setup. Check repeated failures before increasing the count. A 404 stops immediately. [PowerShell’s retry option](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/invoke-webrequest?view=powershell-7.5#-maximumretrycount) would also retry 404. Each transfer has 15 seconds including up to 5 to connect. The [20-second retry window](https://curl.se/docs/manpage.html#--retry-max-time) limits when a retry starts. It can finish after that window closes. A separate [process timeout](https://docs.python.org/3/library/subprocess.html#subprocess.run) stops curl after 40 seconds, including retry delays.

Use HTTPS without redirects. Require exit zero, HTTP 200 and a fresh file matching the pinned SHA-256. In the [first comparison](https://github.com/hmdfrds/glideboard/actions/runs/52395533922/job/162070640218), curl 8.21.0 exited with code zero for HTTP 429 with `Retry-After: 120`. The helper rejected the status after one request. PowerShell runs the verified script once. The installer’s [checksum list and ZIP](https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/tools/install/install.ps1#L2069-L2129) keep their separate checks. The retry cannot repeat those downloads, the install, compilation or tests.

The board job [exercises curl](../tools/check_windows_installer.py) on loopback with inert text over HTTP. Compare 503 then 200 with and without retries. Reject a short response even if all the expected bytes arrived. Only the simulated stall shortens the transfer limit to one second. Count the requests seen by the server. All 14 cases and 18 requests must be present. Dropping the recovery case must fail the comparison.

If a transient download error persists, rerun just that job. Keep the failure record. For an independent repeat, rerun all jobs. Compare each [job’s `started_at`](https://docs.github.com/en/rest/actions/workflow-jobs#list-jobs-for-a-workflow-run-attempt) with the [attempt’s `run_started_at`](https://docs.github.com/en/rest/actions/workflow-runs#get-a-workflow-run-attempt), then check the merge, parents and logs. In [#169’s second attempt](https://github.com/hmdfrds/glideboard/actions/runs/52389984673/attempts/2) all three jobs had new IDs. Only the board job started after the rerun began.

## Compare the Linux and Windows CLI

The [pull request workflow](../.github/workflows/windows.yml) runs **Linux CLI exports** alongside both Windows jobs. It builds only `glide` on the [standard Ubuntu 24.04 runner](https://docs.github.com/en/actions/reference/runners/github-hosted-runners). The job verifies the archive before extracting it, checks the compiler version, fetches dependencies and builds offline from the committed lock. Read the [linker identity](https://lld.llvm.org/#using-lld) from the resulting binary. An installed linker can go unused.

Run the [same checker](../tools/check_cli_parity.py) on both hosts. The Windows `author` group reuses its existing CLI. Compare the logged merge, ordered parents, tree, input hashes, arguments and output hashes. Each job compares the raw bytes with the same three SVGs from that tree. This keeps the two jobs independent and avoids transferring or executing artifacts from another runner. If they match, both exports are identical. A matching hash alone cannot tell us whether the picture answers the question.

| Source | Expected reading | Comparison |
| --- | --- | --- |
| [Jobs](../examples/readme/jobs.glide) | Two paths from build to ready share their endpoints | [Light at 820](design/pictures/readme/jobs-light.svg) |
| [Wheels](../examples/composition/wheels.glide) | `exhibit dune` selects eight vanes and a recorded reach of 52 cm | [Dark at 960](design/pictures/wheels-dark-960.svg) |
| [Lock](../examples/observations/lock.glide) | `now wait` gives 4 m after 4 min | [Light at 960](design/pictures/lock-wait.svg) |

The checker changes only the inspected `wait.level` span to `3.5` in memory. The boat moves from y = 180 to 197. The selected dot moves from y = 46 to 64 and the ring follows. The `go` dot stays at 46. The checker must reject the changed SVG against the original reference. In separate copies, remove both selection circles and restore the old visible caption. Both copies must fail even when the description and selection coordinates are correct. Compare the changed hashes across both logs too.

For a mismatch, first repeat the [CLI steps](cli.md#build-on-linux) on the same revision. Compare the source bytes, then the indicated offset, numbers, labels and geometry. Preserve the originals while investigating. Reconsider direct transfer only if a useful case cannot have a reviewed reference. This checks three exports and a control. It does not cover the Linux viewer, raster output or every document.

## Find a group

```sh
python tools/verify.py --list
```

Run the examples from the checkout root. `--list` and `--coverage` never invoke Blood. The `glide-verification-plan/1` object from `--list` gives the exact steps for this revision in run order.

| Group | What a failure can affect |
|---|---|
| `native` | Verifier and record tests, saved fixtures for the consumer and board headers, and native Blood tests |
| `author` | Agent and human commands, [reader discovery](discovery.md), [the guide by question](#from-a-question-to-its-answer), SVG, [single drawings](single-frame.md), [CLI comparisons](#compare-the-linux-and-windows-cli), viewer, [board SVG](board-svg.md#check-it) |
| `observations` | Typed tables, selected cells, missing data, choices and [ruler and paint comparisons](rulers.md#repeat-the-study) |
| `print` | Composition, [shared paint](paint-scope.md), [frame and label boundaries](label-edges.md), [four computing diagrams and their program output](design/lesson-drawings.md), [five drawing edits](atlas.md#repeat-the-comparison), repeated artwork, fixed paint and drawing order |
| `models` | Sampling, moving parts, [nearest settings](compare-settings.md), [temporary previews](preview-question.md), conditions, [two accounts](accounts.md) and [the indigo seam](indigo.md) |
| `store` | Glide 1 private sessions, conflicts, [delayed edits and undo](edit-openings.md#why-the-final-text-is-insufficient), lost replies and recovery across a reader change |

Each run checks the Blood version, fetches locked dependencies, type-checks the workspace and builds only the programs it needs. Groups in one run share temporary binaries. Use `--offline` if all locked dependencies are cached. Include `print` to use `--browser-shell PATH` for [composition prints](inspect-composition.md#recheck-text-in-a-browser), [observation outlines](read-observations.md) and [board pictures](board-svg.md#check-it). With this option the print record requires all three browser checks.

For [shared paint](../tools/check_paint_scope.py), expect 105 calls including 16 SVG exports. Check that a second identical `rose` argument reaches only the halo and eye. The [print browser](../tools/check_print_browser.py) measures 358 text boxes across 16 layouts. Four additional renders produce 12 images with the cover solid, removed or hollow. Both hollow covers must fail the solid-cover check.

For [measured endpoints](measured.md), [check the two rulers](../tools/check_measured.py) in the print group. Expect 128 calls, including six focused arrows, 29 SVG and native pairs, 14 comparisons and four frame exports. A bad formula in an unselected record must stop all three commands in both source orders. Check the arrow name and the written paint site, then verify the visible record, measurement, model, caption and classification separately from the page description. Check each label against its anchor. For each ruler, fix the label at its original point and reject it both before and after moving the diamond. In the second record, call the upper bound the lower bound without changing a number. These six readings must fail. Compare all three guide figures with fresh exports. Reject a stale export, exchanged links, a missing figure, four wrong cell addresses and 80 substitutions of native pixel samples. Check the two table headings and the numbers and units in each picture’s alternative text. Check the selected key in the title, description and page text separately. For each native ruler label, probe inside the sheet. Require five matching pixels across at least two rows. Clearing the label or leaving five pixels in a single row must fail. These samples prove ink coverage. Check spelling in the inspection and SVG.

For [illustrated links](illustrated-links.md), [check arrows](../tools/check_arrows.py) expects 129 commands including 27 SVG and PNG pairs. Check two frame exports, three reversed connections, ten refusal pairs, 12 changed SVGs, four stale heads, six leftover wings and eight covered wings. The browser also checks a horizontal arrow in both themes and rejects six obscured strokes. The [native print check](../tools/check_print_view.py) keeps 28 calls and four stale wheels, then uses four calls to compare SVG and native output at 256 and 257 native strokes.

For [saved drawings](store.md#when-the-drawing-needs-a-correction), the [language check](../tools/check_store_language.py) makes 204 requests to three executables. Start with the normal reader. In a temporary copy, reduce the reader's limits to 28 source bytes, 8 bytes per name and a magnitude of 10. In a second copy also restore the condition that blocked recovery. Check exact bytes on both sides of the limit, including a current drawing that fits after an edit whose previous spelling no longer fits. This is a test limit only. [The interruption check](../tools/check_recovery.py) also builds a history with 254 real fences and a final numeric edit. Check the exact comparison and permissions at revision 256, then pause, resume and ask for the earlier receipts at revision 258. In the disposable reader, omit one fence from the history in memory. Status, a later receipt, its retry and comparison must all refuse. Run the same requests with a visible fence, then reopen both sessions with the original program to check their sources and receipts.

## From a question to its answer

[The guide](../examples/README.md) leads from a question to a drawing, a setting and an answer. A row can go wrong while every link still works: it can lead to another drawing, or the answer can be false. [The check](../tools/check_examples.py) reads the guide, runs each setting on the file that the row links to, and lets the report [fill in the answer](../tools/example_answers.py). The guide has to say the same.

```mermaid
flowchart LR
 G["Row of the guide"] --> F["Linked file and setting"]
 F --> P["glide inspect"]
 K["At minute __."] --> W["At minute 5."]
 P --> W
 G --> A["Answer: At minute 5."]
 W --> C{"The same?"}
 A --> C
 C -->|No| X["Stop: an unsupported answer"]
 C -->|Yes| V["Export the SVG and open the viewer"]
```

*The guide is the only list of questions with their files and settings. The key has a blank for each number, each name in code and each yes or no, and only a report can fill it. The sentences about the refused key and the nearest settings work in the same way.*

**To add a drawing,** write its row in the guide and its answer with blanks in the key. The check names what is missing and shows what the program filled in. Its last line counts the rows, so change that line in `tools/verify.py` and `tools/test_verify.py` too. A new `.board` file needs no row, because the guide only links to [that reader](board.md).

**The decision (#67).** We compared three ways on the same rows.

| Way | Swapped rows | The same wrong value in the guide and the key | Size |
|---|---|---|---|
| A copy of every question, answer and paragraph, by file | Stops, because the guide differs from the copy | Passes. Five of five such edits went through in a draft that was never published | About 1,900 lines with its pictures, in that draft |
| Finished sentences, each with a test of the report | Stops, because the other drawing fails the test | Passes. Five of five went through [at 570f91f](https://github.com/hmdfrds/glideboard/blob/570f91fbd47ab1bdb479d7ed98addaf92253fed2/tools/example_answers.py), because nothing tied the sentence to its test | About 680 lines |
| Sentences with blanks that the report fills in. Chosen | Stops, because the other drawing fills in something else | Stops. The key refuses these outside a blank: a number, also in words from two to twelve, a name in code, yes, perhaps, and a No with a capital. It also refuses a blank that holds a plain fixed value | About 880 lines |

[doctest](https://docs.python.org/3/library/doctest.html) and [mdBook test](https://rust-lang.github.io/mdBook/cli/test.html) work in a similar way: the document is the input and the real program is the judge. doctest wants the output in the text, and a JSON report there would hide the answer from a reader.

- **An answer must belong to one drawing.** The answer of each row has to fail on every other drawing for the same reader, and on its own file without the setting. A few rows spell out what the file selects by itself. The check counts them.
- **A repeated request is no evidence.** The key, the input and the previewed value that a report repeats are taken out before the blanks are filled. The answers about the crank, the lantern and the two test suites measure the marks and not the calculation. One planted fault repeats the requested input and draws the first setting.
- **Pictures and commands stay with their drawing.** An SVG picture in the text and a pair of commands have to belong to a drawing of the same section, and a picture linked in an answer to its row.
- **The two large drawings.** June Bakery and Supper have to be refused as a picture without a window, with a reason and no file.

**What it cannot show.** A reviewer still reads the rest: the words between the blanks, the names of the links, the text that describes a picture and the paragraphs around the tables, except for the sentences that the check fills in or compares. About a third of the answers rest on the caption or the recorded values and not on a mark, and for the viewer the check shows only that each setting opens and changes the picture. Whether a drawing is right stays with its own checks. The picture of Gull Point comes from a desktop and is not drawn again. Nobody has yet tried the guide with new readers ([#17](https://github.com/hmdfrds/glideboard/issues/17)).

**What would change it.** Many rows that need long code of their own, or a stale drawing under a correct label in the viewer that no other check notices.

## Check that the verifier notices a wrong answer

Run `python tools/verify.py --group store --group models --group print` through the same queue. Each check starts with a real result and changes one part of a copy in memory. The original must pass. The copy must fail for the expected reason. Check the three result lines for eleven altered store reports, nine distinct model errors and four stale wheels.

| Group | What changes in the copy | What stays the same |
|---|---|---|
| [Store](../tools/check_store.py) | The effect of `init`, the undo rule for `fence`, the rule for a refused drawing, the byte and name limits, the numeric range, a numeric type, the flags on a fence reply, an extra source field or the type of the correction flag | The command names and argument order |
| [Models](../tools/check_sampling.py) | A pin or caption link disappears, references trade places, a call, caption or anchor borrows another span, or `rod` loses its declaration or a use | The crank geometry |
| [Print](../tools/check_print_view.py) | Dune’s eight vanes replace Reed’s five | Reed’s controls and caption |

Checking only the references that remain would miss a deletion. Comparing entire screenshots can accept a new caption over an old wheel. For the wheel, look for a fold where the other drawing has an open gap. Repeat at 320 and 960 in both themes. These pixels can detect a stale rotor in the saved image. A live change of selection needs a separate interaction check.

## Save a local record

Both `--records` and `--coverage` require a clean, full Git checkout at the commit under review. Use a normal worktree with no `skip-worktree` or `assume-unchanged` entries. Git must report no staged changes, unstaged changes, untracked files or dirty submodules. Choose a private, empty directory outside the checkout or under the ignored `.wt/` directory. Keep logs elsewhere.

For example, submit this command through the queue.

```sh
python tools/verify.py --group native --group author --records .wt/first
```

The verifier creates `native.json` after `native` passes and `author.json` after `author` passes. It refuses to overwrite either file. A failed command stops the run. The verifier also checks for changes to the package lock and checks the clean revision before saving each group. Native tests must report one unambiguous summary with equal, positive selected, executed and passed counts and zero failures, skips or refusals.

## Recover a partial run

Suppose the job stopped during `author`. Check what was saved.

```sh
python tools/verify.py --coverage .wt/first
```

With only a valid `native.json`, the command exits 1 and reports `"complete": false`. Its `missing` list contains the other five groups. On the same clean commit with the same runner settings, queue the following commands separately.

```sh
python tools/verify.py --group author --group observations --records .wt/second
python tools/verify.py --group print --group models --group store --records .wt/third
```

Then check all three directories together.

```sh
python tools/verify.py --coverage .wt/first .wt/second .wt/third
```

If a write was interrupted, a partial file can block the report. Preserve the original directory. Copy only intact records into a fresh directory and check it with `--coverage`. Rerun missing groups in a separate empty directory. Use the clean directories for the combined report. Each group may appear only once. After a source fix, start again on the new commit.

## Read the result

```mermaid
flowchart LR
 A["Clean commit"] --> B["Run a group"]
 B -->|Pass| C["Save the record"]
 B -->|Fail| D["Stop and inspect the log"]
 C --> E{"All six groups covered?"}
 E -->|No| F["Select a missing group"]
 F --> B
 E -->|Yes| G["Review the evidence"]
```

For `--coverage`, require exit 0, schema `glide-coverage/1` and `complete` true. On this PC confirm that `runner.renderer` is `warp`. Check `browser` separately. A missing summary or a nonzero exit leaves verification incomplete. Investigate any failed run even if earlier records exist.

Each `glide-verification/1` record must match the full commit ID, pinned Blood version, group and ordered step names. Records must agree with each other on Python version, operating system platform and renderer preference. The summary's `executed` count covers native Blood tests only. Unexpected directory entries, duplicate groups and malformed records stop the check.

Each integration client must report one final `PASS` line. The mechanism client reports two in order, one for the crank and one for the lantern. The unit test reports must show a positive count and a clean result. Every selected native test must run and pass. A success signal cannot establish which assertions ran inside a script. When saving records the verifier also checks the Git checkout after each command and at the end of each group.

Records are unsigned local summaries. A forged record can look valid. Matching settings cannot authenticate the compiler executable, linker, fonts or build environment. Git checks can miss ignored files and concurrent changes made and undone within a single command. For independent review, keep the exact revision, commands, fixtures, expected results and observed output. Record the available fonts for browser checks. Remove private details and local paths before sharing logs.

`tools/test_consumer.py` and `tools/test_board_headers.py` use saved fixtures only. Verify the [tagged board consumer](board.md#check-a-pinned-consumer) separately. Report browser, device and participant checks separately and mark any omitted check **Not run** with the reason.
