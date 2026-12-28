# Repeat checks after an interruption

Run `python tools/verify.py` for all six default groups. To split the work across shorter sessions, select groups and save a local record as each passes. A later run builds fresh binaries and runs every group you select, even if a previous run passed.

Use [Python 3.9+, Blood 0.0.21 and a compatible native toolchain](../CONTRIBUTING.md#verify-locally). On the shared PC, **submit every build or test run manually through the [one-core queue](../HANDOFF.md#working-on-this-pc)**. Substitute the entire verification command for `blood test` in that recipe. Set `BLOOD_UI_FORCE_WARP=1` inside the queue shell for every group. Wait for the previous job to finish. The verifier sets one job and one thread but does not enter the queue.

## Find a group

```sh
python tools/verify.py --list
```

Run the examples from the checkout root. `--list` and `--coverage` never invoke Blood. The `glide-verification-plan/1` object from `--list` gives the exact steps for this revision in run order.

| Group | What a failure can affect |
|---|---|
| `native` | Verifier and record tests, saved fixtures for the consumer and board headers, and native Blood tests |
| `author` | Agent and human commands, discovery, SVG, viewer, [board SVG](board-svg.md#check-it) |
| `observations` | Typed tables, selected cells, missing data and choices |
| `print` | Composition, [label boundaries](label-edges.md), repeated artwork, fixed paint and drawing order |
| `models` | Sampling, moving parts, conditions and linked explanations |
| `store` | Glide 1 private sessions, conflicts and recovery |

Each run checks the Blood version, fetches locked dependencies, type-checks the workspace and builds only the programs it needs. Groups in one run share temporary binaries. Use `--offline` if all locked dependencies are cached. Include `print` to use `--browser-shell PATH` for [composition prints](inspect-composition.md#recheck-text-in-a-browser), [observation outlines](read-observations.md) and [board pictures](board-svg.md#check-it). With this option the print record requires all three browser checks.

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
