# Save one imported drawing

`glidestore` is a separate Blood experiment for [Glide 1](glide.md). An agent and a person can work from the same revision in a private local session. The [viewer](viewer.md) still previews changes in memory. [`glide set`](cli.md#which-scenes-change) still returns a proposal. Neither program writes an existing drawing.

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

A busy store can also return `unavailable`. An old revision never gains authority when the source changes back to the same bytes.

## Try the example

Build from the repository with Blood 0.0.25. Use the [shared PC queue](../HANDOFF.md#working-on-this-pc) on this machine. See [the verification script](../tools/verify.py) for a complete temporary build.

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
- Each successful change and control action consumes one revision and clears any previous comparison and undo. Only a new `set` creates another inverse. Source changes stop at revision 256. At that point `can_compare` can still be true while `can_undo` is false. Check `can_write` before saving. `editing` alone does not imply capacity.
- Controls have a separate upper bound of 9007199254740991, the largest exact safe JSON integer. One final pause stays available while active. Inspect `can_pause`, `pause_reversible`, `can_resume` and `can_fence`. The final pause may be permanent.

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

These tests cover cooperating clients and process termination. Filesystem rollback, disk failure, power interruption, untrusted directory writers, network shares, multiple accounts and arbitrary file saves remain outside the evidence. Keep other locations in proposal mode. See [#15](https://github.com/hmdfrds/glideboard/issues/15) and [#6](https://github.com/hmdfrds/glideboard/issues/6).
