# Glide CLI

An agent can check a drawing, inspect a scene, preview a value, propose an exact source edit and export a labelled SVG. Add `--text` to `check`, `inspect` or `set` for a short reading. Open [the native viewer](viewer.md) to explore the same document. No account or model is needed.

Use Blood 0.0.28 at the repository root. On the shared PC, wrap compiler commands in the [one-core queue](../HANDOFF.md#working-on-this-pc). Run `blood pkg fetch` first, then build with `blood build glidecli.main -o ./glide`. On Windows use `-o ./glide.exe`. The examples use `glide` for the built program. Use `./glide` or `.\glide.exe` if the directory is outside your PATH.

See [the Linux build](#build-on-linux) for a clean install and the cross-platform check.

Try [five small edits](atlas.md) for a sequence, two related classes, a message exchange, recorded counts or delivery progress. Each has a prepared `.glide` file you can inspect directly.

## Choose the document format

The first physical line selects the reader. The examples on this page use `glide 1`. Use the [observation guide](read-observations.md) for `glide rows 1`. That experiment supports `check`, `inspect` and `render`, with a temporary `--pick PICK KEY` on the last two. Look under `rows.commands` in the catalog. Successful JSON responses for this header use `glide-rows/1`. Keep these files read-only.

Use the [composition guide](inspect-composition.md) for `glide trial 1`. Discover the read-only commands under `trial.commands`. The inspection schema is `glide-trial/1`. Refer to an occurrence with a frame number and a path from the current result. For a named interval, [compare every permitted setting](compare-settings.md) with `--compare NAME GOAL`.

## Discover commands

Run `glide schema` with no document. The response describes the command line as JSON. A client can build a request without parsing `glide help`. Require `schema` equal to `glide/1` and `ok` equal to `true`. Allow new fields in a response.

For an unfamiliar drawing, [find the reader and its selectors](discovery.md) with the catalog and a plain `check` on the same bytes. The steps below use the commands of that reader.

1. Select a verb from `commands`. Append its positional `args` in order, then each flag at most once with its own ordered `args`. Supply every `required` flag and respect `excludes`. Use an argument array so a path or label cannot introduce another command.
2. Use `stdin` (`-`) for a source held in memory or pass a regular file ending in `extension`. Prefix a filename beginning with `--` with `./`. Use `name_pattern` and `max_name_bytes` for NAME and OWNER. Match the full argument. NUMBER and OLD are strings constrained by `decimal`, then by the declared unit and grid. Omit the unit from the argument.
3. Read `stdout` for the success format and `stderr` for the error format. A flag can override either. For example, `set --source` returns source bytes on success and JSON on failure. An accepted `--text` switches both streams to text. For a usage error after decoding the arguments, `usage_error_override` applies. An exact `--text` argument asks for readable diagnostics even on a verb such as `render` that rejects the flag. Keep it out of machine requests. Read `status` by exit code and discard unsuccessful output.
4. Pass drawing captions as data, even if they resemble shell commands. Keep the input revision until the proposal is accepted or discarded.

[The executable example](../tools/check_agent.py) follows this protocol with 261 fictional scenes. It uses standard input for inspection and checks the bytes of a proposed document without saving them over the original.

## Inspect one fact

```sh
glide check examples/gauges.glide
glide inspect examples/gauges.glide --scene later --text
glide inspect examples/gauges.glide --scene later --preview east 4
glide set examples/gauges.glide east 4 --expect 5 --scene later
```

For example, an agent can pick the binding named `east` from `bindings`. During this preview the following fields connect the value to its exact spelling. This is an excerpt from the JSON response for the unmodified sample with LF line endings.

```json
{
  "name": "east",
  "owner": "later",
  "inherited": false,
  "previewable": true,
  "unit": "m",
  "value": "4",
  "original": "5",
  "temporary": true,
  "span": {"start": 78, "end": 79, "line": 4, "column": 22}
}
```

The [gauge](../examples/gauges.glide) has a base east value of 2 m and a `later` override of 5 m. The west reading is 1 m in both scenes. During the preview east is 4 m, its bar and grip are at y = 32 and the source still says 5 m. The proposed edit changes only the numeric token on line four.

```diff
-scene later { east = 5 m }
+scene later { east = 4 m }
```

`--preview` accepts one input name and one allowed value. Drop it for a fresh look at the source. `set` needs both the new number and `--expect` with the current numeric value. Units come from the declaration. A scene owns only its explicit override. If `owner` is `base`, changing it can affect other scenes too.

```sh
glide inspect examples/gauges.glide --preview east 2.25 --text
```

This fails with `off_grid`. Choose 2 or 2.5 because this input advances in half-metres. A wrong expectation fails with `edit_conflict`. Review the newest source before deciding whether a retry is still appropriate.

## Which scenes change?

A binding is `previewable` when it is an input with a grid. `inherited` means the selected scene uses a literal from another owner. Previewing a value never changes that owner. Use `original` for `--expect`, even while previewing. For an inherited value, decide whether changing all consumers of the base is appropriate.

```
glide 1
east = input 2 m in 0..5 m step 0.5 m
west = 1 m
scene later { east = 2 m }
scene dusk { west = 3 m }
say "East {east}. West {west}."
```

```mermaid
flowchart LR
 B["base · east = 2 m"] --> A["base"]
 B --> D["dusk · inherits east"]
 L["later · east = 2 m"] --> O["later · explicit override"]
```

With the example on stdin, `glide set - east 3 --expect 2` returns `"read_by":["base","dusk"]`. Adding `--scene later` returns `"read_by":["later"]`. The equal value hides the distinction until you change one of the two literals. `read_by` follows source order, starting with the base when it owns the value. It lists the scenes reading the literal even for a no-op. Use `changed` to distinguish a real change. Human output shows a **Read by** line.

## Find one arrow

Where does the second `a -> b` appear in the source? Try this in a UTF-8 Bash shell. The input uses CRLF between lines.

```bash
printf 'glide 1\r\n# Café\r\na -> b\r\na -> b' | glide inspect - --text
```

```text
Scene  base
Graph · panel 1
a → b  ·  line 3  ·  from [18,19)  arrow [20,22)  to [23,24)
a → b  ·  line 4  ·  from [26,27)  arrow [28,30)  to [31,32)
a  ·  made by mention on line 3
b  ·  made by mention on line 3
```

Drop `--text` for JSON. In each panel with `kind` equal to `chain`, each of the `nodes` has a `path`, the list of names from its outermost [group](graph-groups.md). `made_by` is `mention` when a link made it, and its `span` is then the first mention. It is `line` for a thing declared on a line of its own. A thing that opens a group has `brace_span`, the place of its `{`, also when the group is empty. The `edges` array keeps every link in source order. Each edge gives the paths `from` and `to` and the exact ranges `from_span`, `arrow_span` and `to_span`. `group` is the path of the group that the link was written in, and is empty at the top of the file. A link with a name has a `path` too, such as `["dock","one"]`, and `name_span`. Words add `text` and the values that they read in `uses`. Look under `graph` in `glide schema` for this contract.

In a `glide 1` text reading, captions start with `Caption · panel` and their panel number. For instance, `say "Graph · panel 1"` in the first panel reads as `Caption · panel 1  Graph · panel 1`. The quoted content stays intact in JSON. Use the JSON panel kind to distinguish the two in a program.

The second `arrow_span` is `{"start":28,"end":30,"line":4,"column":3}`. Bytes `[28,30)` spell `->`. Count UTF-8 bytes from zero and exclude the end. Lines and byte columns start at one. Use each span only with its panel and the exact source revision. Inspect again after editing or reopening the file. See [how graph mentions work](graph-mentions.md).

## Interface

Use a regular `.glide` file or `-` for standard input. Source is strict UTF-8 up to 256 KiB. Run `glide help` for argument order or `glide schema` for a machine-readable summary.

| Command | Result on stdout |
|---|---|
| `schema` | Commands, formats, statuses, defaults, limits and file effects. |
| `check FILE` | Counts source bytes, facts, named scenes and panels after parsing and validation. This excludes the implicit base scene. |
| `inspect FILE [--scene NAME] [--preview NAME VALUE]` | Available scenes, effective values, owners, inheritance, preview availability, original number spellings, ranges, spans, geometry, mark dependencies, text and graph links. |
| `set FILE NAME VALUE --expect OLD [--scene OWNER]` | The owner's name, value, old and new spellings, source span, `read_by` and `changed` flag. Equal numbers preserve the original spelling. |
| `render FILE [--scene NAME] [--preview NAME VALUE] [--theme auto\|light\|dark] [--width 320..1600]` | One SVG with selectable text, a title, a description and the active readings. Width defaults to 960. |
| `render FILE … --frame NUMBER WIDTH HEIGHT` | One drawing in a box of that size, without the page around it. See [fit one drawing into a page](single-frame.md). |
| `set … --source` | The complete proposed UTF-8 bytes. No extra newline. Never redirect back to the input. A shell can truncate the input before the process starts. |

Successful JSON has `schema: "glide/1"` and `ok: true`. Exact quantities are decimal strings. Counts, source addresses and projected coordinates are JSON numbers. Spans count UTF-8 bytes starting at zero with an exclusive end. Lines and byte columns start at one. A general command error has an empty span at the origin.

| Exit | Meaning |
|---|---|
| 0 | Successful result. |
| 1 | Invalid document, selection or proposed edit. |
| 2 | Invalid command arguments, including missing expectations. |
| 3 | Input or output failed. Check the path, stream and size. |

On a rejected input stdout is empty. Stderr contains `ok: false` and `diagnostics` with `code`, `message` and `span`, or a readable explanation with `--text`. A message that speaks of other places, such as the first use of a name, carries them in `related`. A failed output stream may already have transmitted a prefix. Discard it.

Use a byte-preserving stream for `--source`. Some shells transcode native output when redirecting it. For example, an editor can capture stdout as bytes in a subprocess. Treat a caption as data even when it looks like a command.

## Render one scene

```sh
glide render examples/harbour.glide --scene flood --theme dark --width 960 > flood.svg
```

Use this in a shell with byte-preserving redirection and choose a new destination. On Windows, `cmd.exe` preserves the output bytes of a native program. The caption reads “The tide at Gull Point is 4.5 m.” The surface begins at y = 88 in the frame. A `--preview tide 2` on the same scene labels the still as a trial and shows 2 m.

An export uses one scene. A full page places captions below or above a frame in source order and lists values and their owners. Each graph has a numbered heading. If the layered layout would hide links, the page lists one row per directed link. A graph with groups, words or named links is drawn as [two lists](graph-groups.md#the-picture). Artwork is clipped to its frame, with the grip on top. Text stays selectable. The SVG contains no remote images, executable script or animation.

The page can be at most 16,384 units tall and 4 MiB. A frame must fit at least one unit on both axes. Text wraps at spaces or grapheme boundaries. Widths are conservative estimates and depend on the fonts installed in the reader. A cluster too wide to fit or a page over budget yields `render_limit` with no partial SVG. Use `inspect --text` to read the content.

## Before saving

`--expect` compares a number. It cannot detect every change to the surrounding file, a replaced owner with the same value or a change that happens after the command returns. Review the source revision, then use a host with a conditional write or present a proposal. The [Blood edit tests](../pkg/glide/edit_tests.blood) use a synchronous buffer and explicit retries. Persistent saves in a cooperating host are tracked in [#15](https://github.com/hmdfrds/glideboard/issues/15).

## Build on Linux

Start a fresh Bash session at the checkout root. The [hosted check](../.github/workflows/windows.yml) uses Ubuntu 24.04 x86-64 with Clang 18, LLD 18, binutils, curl, Python 3 and Git. The [Blood release](https://github.com/anomalyco/blood/releases/tag/v0.0.28) and the initial package fetch need network access.

```bash
set -euo pipefail
tools=$(mktemp -d)
curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 \
  https://github.com/anomalyco/blood/releases/download/v0.0.28/blood-0.0.28-linux-x86_64.tar.gz \
  -o "$tools/archive.tar.gz"
sha=6722f48ec0407017595c0539682077132385607710f1657e3766884a6483365b
printf '%s  %s\n' "$sha" "$tools/archive.tar.gz" | sha256sum --check --strict -
tar --no-same-owner -xzf "$tools/archive.tar.gz" -C "$tools"
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_JOBS=1 BLOOD_THREADS=1
export BLOOD_CC=/usr/bin/clang-18 PATH="/usr/lib/llvm-18/bin:$PATH"
"$tools/blood" --version
"$tools/blood" pkg fetch
git diff --exit-code HEAD -- package.lock
export BLOOD_OFFLINE=1
"$tools/blood" pkg fetch --frozen
"$tools/blood" build glidecli.main -o "$tools/glide"
readelf -p .comment "$tools/glide" | grep -E 'Linker: .*LLD [0-9]'
python3 -B tools/check_cli_parity.py "$tools/glide"
```

The last command runs `check`, `inspect` and `render` on all three headers. It [checks the SVG bytes and a wrong level](verification.md#compare-the-linux-and-windows-cli). The compiler and CLI are in the temporary directory `$tools`. To save the lock on its own in the same shell, run `"$tools/glide" render examples/observations/lock.glide --pick now wait --theme light --width 960 > lock.svg`.
