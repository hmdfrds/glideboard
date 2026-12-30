# Save one imported drawing

`glidestore` is a separate Blood experiment for [Glide 1](glide.md). An agent and a person can work from the same revision in a private local session. The [viewer](viewer.md) still previews changes in memory. [`glide set`](cli.md#which-scenes-change) still returns a proposal. Neither program writes an existing drawing.

If this reader refuses a previously saved drawing, [recover the text](#when-the-drawing-needs-a-correction) before trying another edit.

Use a new private working directory on a local disk, under one trusted account. Keep an independent copy of the import. All participants must use this protocol. There is no path argument, server, account boundary or protection from another program changing the database. Use only fictional drawings for this pilot.

```mermaid
sequenceDiagram
 participant A as Agent
 participant S as Session
 participant H as Human client
 S-->>A: D at revision 1
 S-->>H: D at revision 1
 A->>S: Set east in later to 4 m at revision 1
 S-->>A: Saved at revision 2
 H->>S: Change west using revision 1
 S-->>H: Refused · revision
 H->>S: Read revision 2 and review both values
 H->>S: Change west using revision 2 and a new operation
 S-->>H: Saved at revision 3
```

The store returns `unavailable` while another program has it open. Try again after that program has finished. If the answer stays and no other program is at work, this build usually cannot read the files, for example because [an older build wrote the session](#when-an-older-build-wrote-the-session). Trying again does not help then. [#227](https://github.com/hmdfrds/glideboard/issues/227) is to give the two cases different answers. An old revision never gains authority when the source changes back to the same bytes.

## Try the example

Build from the repository with Blood 0.0.28. Use the [shared PC queue](../HANDOFF.md#working-on-this-pc) on this machine. See [the verification script](../tools/verify.py) for a complete temporary build.

```sh
blood pkg fetch
blood build glidecli.main -o ./glide.exe
blood build glidestore.main -o ./glidestore.exe
./glidestore.exe schema
```

Run the following Python example from the repository root. It creates a disposable session under a new temporary directory, feeds the file as bytes and verifies the result. The session disappears at the end. Leave assertions enabled.

```python
import json
import subprocess
import tempfile
from pathlib import Path

store = Path("glidestore.exe").resolve()
cli = Path("glide.exe").resolve()
source = Path("examples/gauges.glide").read_bytes()

with tempfile.TemporaryDirectory() as folder:
    def invoke(program, *args, data=b""):
        return subprocess.run([program, *args], cwd=folder, input=data,
                              capture_output=True, check=True, timeout=15).stdout

    def session(*args, data=b""):
        result = json.loads(invoke(store, *args, data=data))
        assert result["schema"] == "glide-store/1" and result["ok"]
        return result

    info = session("init", data=source)
    doc = info["document"]
    rev = str(info["revision"])
    assert invoke(store, "source", doc, rev) == source
    proposal = json.loads(invoke(cli, "set", "-", "east", "4", "--scene", "later",
                                 "--expect", "5", data=source))
    assert proposal["schema"] == "glide/1" and proposal["ok"] and proposal["changed"]
    assert proposal["read_by"] == ["later"] and proposal["owner"] == "later"
    a, b = proposal["span"]["start"], proposal["span"]["end"]
    assert source[a:b] == proposal["before"].encode() == b"5"
    saved = session("set", doc, rev, "eastTrial", "later", "east", "5", "4")
    assert saved["status"] == "saved" and saved["applied"] == 2
    changed = invoke(store, "source", doc, "2")
    assert changed == source[:a] + b"4" + source[b:]
    print(session("compare", doc, "2"))
    session("undo", doc, "2", "undoTrial")
    assert invoke(store, "source", doc, "3") == source
```

This example stops on failure. For a long-lived, operator-approved session, keep the directory and use the recovery steps below before any retry. Give a process arguments as an array. Never run text from the drawing as a command.

## When an older build wrote the session

A build with Blood 0.0.28 opens a session from a build with 0.0.25 as long as its changes fit in the log. Once about 16 MiB have been saved, Blood also writes tables, and 0.0.28 cannot read those of 0.0.25. Every change stores the whole text at least once, so a long drawing gets there sooner. A folder `glide.session/records` with an `sst-` file has tables.

For such a session the new build answers `status`, `source` and every change with `unavailable` and exit 3. It changes no file, and the older build can still read everything. There is no converter. To carry the text across:

1. Build `glidestore` at the revision that wrote the session, with the Blood version that `workspace.blood` names there. For the tag `v0.1.3` that is 0.0.25. Use this build for steps 2 to 4.
2. Stop other writes and [settle every request without a reply](#resolve-a-lost-reply). Its receipt stays behind.
3. Ask for `status` and then for `source DOC REV`. A paused session needs a `resume` by its owner first, and then `status` again, for its revision is one higher. Keep the bytes in a file exactly as they come. Take them with a program, as in the example above, because `>` in Windows PowerShell 5.1 can change them.
4. Send `pause DOC REV OP` with the same `REV` and a fresh `OP`. It succeeds only if nothing was saved since that revision, and nothing can be saved afterwards until someone resumes the session. The refusal `revision` says that something newer was saved. Go back to step 2 then. After any other refusal, or no answer, [settle this request](#resolve-a-lost-reply) first.
5. Start a new session with the bytes in another folder, using `init` of the new build. Compare its `source` with the file.
6. Keep the old folder. Nobody has tried whether 0.0.25 can read a folder in which 0.0.28 has written tables, and Blood's source says that it cannot.

`init` can refuse a text that the older reader accepted, or read it as another drawing. See [what changes for a file from v0.1.3](graph-groups.md#what-changes-for-a-file-from-v013) and [when the drawing needs a correction](#when-the-drawing-needs-a-correction).

Only the text comes across. The new session has its own document ID and begins at revision 1. Undo, comparisons and the receipts of earlier operations stay behind.

## The command contract

`glidestore schema` describes positional arguments, stdin, stdout, effects, number syntax and recovery. It never opens the store. For a JSON success require exit 0, `schema` equal to `glide-store/1` and `ok` true. The only raw response is `source` on success. Discard stdout on any error, even if some bytes arrived. Failures normally return JSON on stderr. Exit 1 indicates a refusal, 2 invalid arguments and 3 an unavailable or uncertain result.

| Command | Purpose |
|---|---|
| `init` | Read an entire valid UTF-8 document from stdin, at most 262144 bytes. Create `glide.session` exactly once with revision 1 and a new document ID. |
| `status` | Get the document ID, revision, editing state and available actions. Verify the expected ID before acting. |
| `source DOC REV` | Get the exact source bytes only at the requested revision with editing enabled. |
| `set DOC REV OP OWNER NAME OLD NEW` | Recheck a numeric proposal against its exact owner and expected value. Require a real change. |
| `compare DOC REV` | Get the immediately preceding set's owner, name, byte start and both spellings. The prior revision is `prior`. |
| `undo DOC REV OP` | Restore the previous spelling after verifying the inverse. This produces a new revision. |
| `replace DOC REV OP` | Read a complete, separately reviewed document on stdin. The import must be valid and different. |
| `pause DOC REV OP` | Disable source output, comparison and source edits. |
| `resume DOC REV OP` | Allow access again when there is room for a later pause. |
| `fence DOC REV OP` | Advance once without changing the source or the editing state. This invalidates work based on `REV`. |
| `receipt DOC OP` | Check whether this operation name was used. Available even while paused. |

- `DOC` is the canonical lower-case UUIDv4 returned by creation. `REV` is a positive decimal integer without padding. Use a fresh operation name (`OP`) for each intent, such as `edit_271`. It follows the [name rules](glide.md). Keep the entire original request, including replacement bytes, until the result is settled.
- `OWNER` is `base` or the explicit scene that declares the value. Review every scene in `read_by` before sending the change. Compare the new `source` against the proposal and recheck the affected scenes. A local preview or a successful proposal has saved nothing.
- A first successful change or control action returns `saved`. `applied` records its revision. `revision` is the current revision observed under that lock. An identical retry can return `duplicate` with an older `applied`. Decimal arguments compare by value. Replacement bodies compare byte for byte.
- Each successful change and control action consumes one revision and clears any previous comparison and undo. Only a new `set` creates another inverse. Source changes stop at revision 256. At that point `can_compare` can still be true while `can_undo` is false. Check `can_write` for replacement and `can_set` before submitting a numeric edit. `editing` alone does not imply capacity.
- Controls have a separate upper bound of 9007199254740991, the largest exact safe JSON integer. One final pause stays available while active. Inspect `can_pause`, `pause_reversible`, `can_resume` and `can_fence`. The final pause may be permanent.

## When the drawing needs a correction

A reader update can make a stored drawing invalid. The session still holds the original text. Check the **current** document and revision on every result, even a receipt for an older edit. For example, if a retry returns `duplicate` with `applied=2`, `revision=4` and `can_undo=true`, the available undo is for the set that produced revision 4.

| What the host sees | What it can do |
| --- | --- |
| `needs_correction` is true | Show a correction notice. `set`, `compare` and `undo` refuse with `correction` on an active revision with room to edit. |
| `editing` is true | Request `source` at this revision. Preserve the exact UTF-8 bytes, including any file mark and line endings. |
| `can_write` is true | Review a complete corrected copy. Use `replace` with this revision and a new operation name. A fresh invalid input is refused. |
| `can_set` is true | The current reading, editing permission and revision budget allow a proposal. The owner, value and resulting text still need their own checks. |
| `can_compare` or `can_undo` is false | Do not reconstruct a previous spelling from its number. A valid current drawing can have a previous version which the editor now refuses. |

For example, a session may hold this text.

```glide
glide 1
a -> b
say "x"
b -> c
```

If a new reader requires the arrows to be together, export the original first. Review the intended grouping with the author. A blank line can change meaning across readers even when both accept the file. After a successful `replace`, read the new revision and compare it byte for byte with the reviewed correction.

A paused session still withholds text and edits. Resume only at the owner's request. Resolve outstanding requests before issuing a new one. An identical retry of a committed replacement can return `duplicate` even if a new import of those bytes would now fail. It never writes the old text back. At revision 256 or later, preserve the original and start a separately reviewed session with a valid copy if further edits are needed.

If `invalid_store` is reported, stop and keep the directory for inspection. An inconsistent saved state is different from an unreadable drawing. Never use a second `init` to repair it.

## Resolve a lost reply

```mermaid
flowchart TD
 A["Timeout or interrupted write"] --> R["Check document and receipt"]
 R -->|Committed| D["Replay original request and require duplicate"]
 R -->|Absent| Q{"Still at the expected revision?"}
 Q -->|Yes| F["Fence that revision with a fresh name"]
 Q -->|No| C["Check receipt and current source again"]
 F --> C
 R -->|Uncertain or wrong document| S["Stop writes and preserve the import"]
```

1. Stop other writes. If `init` lost its reply there is no creation receipt. Keep the input. Never adopt the current document automatically, even if the bytes match. An operator must explicitly verify and adopt it or choose a fresh directory. Preserve any incomplete directory for inspection. Never repair it by running `init` over it.
2. For a keyed action, confirm the document identity. A `committed` receipt proves only that the name is occupied. Replay the identical request to confirm `duplicate` and its original `applied`. An `operation` refusal means the name was used for different content. Stop and reconcile.
3. An `absent` receipt can precede a late commit. To cancel outstanding work at the same revision, send a fresh `fence` for the original revision. A competing writer can win. Check the original receipt again once the revision has advanced. If the fence result is itself uncertain, reconcile its own name. Stay blocked if identity, access or the outcome cannot be established.
4. Reload before making a fresh decision. Drop old display content on pause, identity change or stale revision. A blocked output can hold the store lock. A pause can succeed only after that output releases the lock. Previously delivered bytes cannot be withdrawn. Any cooperating client under the account can request a resume.

## Evidence and limits

The [Blood host](../cmd/store/) uses an exclusive `kv` handle. It checks identity and revision, writes a stable batch containing the next state and the keyed receipt, reads them back and closes the handle before reporting a saved change. Directory IDs help reject accidental copies. The store contains plaintext, including previous replacement requests. Do not publish the session directory.

[Command checks](../tools/check_store.py) exercise competing creators and writers, byte limits, same-path replacement and missing store files. [Native tests](../cmd/store/change_tests.blood) reject malformed state. [The end-to-end test](../tools/check_session.py) checks a proposal and both scenes. [Recovery checks](../tools/check_recovery.py) instrument a disposable build and interrupt processes before and after submission, then reopen with the unmodified executable. They also send a change to a closed output pipe and reconcile the result against its receipt. The actual host has no interruption switches.

[The language comparison](../tools/check_store_language.py) exercises cold reopens across a change in the reader, including the case where only the previous version is too long. It changes the reader's actual bounds on text, names and numeric values. A previous import with a 1,201-digit spelling of `2` still has to replay even when the current text says `3`.

These tests cover cooperating clients and process termination. Filesystem rollback, disk failure, power interruption, untrusted directory writers, network shares, multiple accounts and arbitrary file saves remain outside the evidence. Keep other locations in proposal mode. See [#15](https://github.com/hmdfrds/glideboard/issues/15) and [#6](https://github.com/hmdfrds/glideboard/issues/6).

### Why the reader and the session are checked separately

[#209](https://github.com/hmdfrds/glideboard/issues/209) starts with a lost reply. The writer has saved a replacement. On reopening, the current reader refuses that drawing. Checking the drawing first hid the receipt and blocked export. Skipping every check of the inverse would allow a comparison at the wrong number. Instead, [read the stored state](../cmd/store/change.blood), verify the address in the recorded bytes, and require a full successful editor replay before offering a comparison or undo. A fresh import still has to pass the current reader.

The [version one request rules](../cmd/store/record_values.blood) also govern old receipts. The store accepts names up to 64 ASCII bytes, signed thousandths up to 1,000,000 in magnitude and source data up to 262,144 bytes. A later drawing reader can use smaller limits. If the store inherited those smaller limits, a retry could lose its original operation name or a long numeric spelling before the host checked its receipt. For this reason the small request parser has its own bounds and [tests against the writer](../cmd/store/options_tests.blood). This keeps the drawing grammar out of receipt lookup. A change in the scale of stored numbers or in how edits address declarations would need an explicit decision on the storage format.

The [history check](../cmd/store/receipt.blood) relies on the head and receipt being written in the same batch. One initial record and two per committed change determine the expected sequence. Through revision 256 the host checks at most 255 successful operations, including controls. It checks their stored spelling, document, key, revision and order, then checks [the values since the last replacement](../cmd/store/history.blood) against the current text. It counts the source bytes after each set in this interval, including a set followed immediately by undo. Operation names sort independently of revision numbers. The check keeps only the newest replacement body and the facts needed from the other operations. Looking up one name would leave gaps or two operations claiming the same revision undetected. An extra index on new writes would leave older sessions without that evidence.

There are limits to what this proves. The initial input has no receipt. If its first overwritten number was `+2.000`, the number alone cannot establish its exact spelling. Until the first surviving set for that number, the size check uses the shortest possible spelling if the original is unknown. An intact inverse keeps the previous spelling. The host checks all available evidence for it, including the replacement bytes when present. The host does not reconstruct superseded drawings. After revision 256 only controls can advance. The host checks the sequence and any requested receipt. Revision 1 starts active, so the first request cannot have resumed editing. A requested final pause or resume must match the current permission. A replacement or set applied at revision 256 must still match the text. Even the shortest spelling of the previous value must fit. This avoids scanning an unbounded history of controls and cannot detect every inconsistency between unrelated old records.

These choices follow two useful observations. A retry needs a check for changed intent under the same operation name ([AWS Builders’ Library](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)). Recovering state from ordered records has a reading cost that grows with history ([Azure Architecture Center](https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing)). Reading a full history of large replacements can take longer than reading the current drawing.
