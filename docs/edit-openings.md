# Which copy did I edit?

Open the following text in A and B. Both start at revision 1. Confirm a change to 2.5 in A, switch to B and let the confirmation arrive.

```text
glide 1
x=+1.000
```

Only A should change. When B makes its own identical edit, both copies read `x=2.5` at revision 2. A’s result still cannot move focus in B or choose which change B undoes.

```mermaid
sequenceDiagram
  participant A as Copy A
  participant H as Host
  participant B as Copy B
  A->>H: Review x at revision 1
  B->>H: Review x at revision 1
  H--xB: A's confirmation, leave B pending
  H->>A: Confirm A once
  H->>B: Confirm B once
  A--xB: Reply at 2 belongs to A
  B->>H: Review Undo of B at 2
  H->>B: Restore B's original spelling
```

*Two independent edits in a test host. The desktop viewer only previews values.*

## Decision for callers

Keep [the reader](../pkg/glide/edit.blood) free of publication state. It can answer which declaration would change, what would replace it and which scenes read it. Only the host knows which copy is live and can check permission and publish in one turn.

This removes the experimental `glide.EditBuffer` and `glide.EditReply` from the library. The CLI, private store and viewer already use the proposal or snapshot APIs. The separate `board` and `boardview` packages are unaffected.

| Previous call | What the host does now |
|---|---|
| `EditBuffer.open`, `snapshot` | Keep the original bytes and a fresh opening identity. Use `EditSnapshot { revision, doc }` with `glide.read(source)` for `Grab`. |
| `replace`, `allow_edits` | Discard pending reviews, replies, focus and undo rights on any permission change or source replacement, even with identical bytes. Preserve invalid work in progress for correction. |
| `apply` | Retain the typed `Edit`. Review `glide.propose_text(source, edit)` and its ordered `read_by`. Recompute inside the host’s conditional update on the same opening and revision. A refusal or an unchanged value leaves the source alone. |
| `current` | Accept a reply only for the live request that produced it. Keep the undo address with the committed edit. A delivered reply never chooses a new write. |

Without an atomic check and update, [offer the proposal for review](glide.md#reading-from-blood) and leave the source untouched. This experiment supplies no file writer.

## What distinguishes the designs

- **Revision alone.** The [old synchronous buffer](../pkg/glide/single_buffer_tests.blood) assumes the caller already chose the right copy. Sending A’s edit to B can succeed. An equal token at the same byte offset can even have different readers. With `x` overridden in dawn, editing the base affects dusk. Move the equal override to dusk and it affects dawn instead. Both edits have two readers.
- **Opening and revision.** Give that buffer the [graph test’s opening number](../pkg/glide/graph_opening_tests.blood). A’s request can no longer write B or a reopened A. Delivering a change twice fails the second time because the revision advanced. But an unchanged edit succeeds twice in A. The host still needs a way to consume the confirmation once.
- **A UI ticket.** [Blood’s registry](https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/ui/authority/contract.blood#L24-L73) distinguishes service completion from current input rights. Moving or disabling an ancestor changes the right. A ticket can still be consumed. Keep the right recorded at submission. Pairing a delayed ticket with a fresh right after re-enabling the parent admits the stale completion. [The comparison](../cmd/view/registry_tests.blood) also starts two independent registries. With the same window number both can issue identical rights and tickets. Use one authority wherever deliveries can cross.
- **One pending review per opening.** The [test host](../cmd/view/opening_tests.blood) assigns a fresh opening number from one live queue. Each copy starts requests at 1. The destination checks opening, revision and pending request before consuming anything. Cancellation frees that slot. Confirming even an unchanged value consumes the request once. A reply can update focus once and only on its original copy.

The host checks the original text, the proposed bytes, span, both spellings and ordered readers before publication. A fresh request has its own number even after cancellation. A copied message works only until the first copy is consumed. Exhaustion stops new work while invalidation still works. Replacement in this test is a synchronous host action. A queued replacement needs its own revision and permission checks.

An empty queue can still have a live window. If the next queue starts numbering from zero, a new window may get A’s number. Both windows can then issue a first request with identical credentials. Keep one allocator across communicating windows. When replacing it, carry forward the last assigned number. Restart numbering only after retiring **all** earlier openings and excluding every old message and credential. These checks assume cooperating callers.

[Queued input](../cmd/view/queued_input_tests.blood) needs the same check **before** UI dispatch. An old move can change a newer drag on the same track. This host allows one drag at a time. While it holds a grip it refuses another press through either the raw or typed input route. Release or cancel before pressing again. With the origin recorded before queuing, the newer drag continues through 3 and 3.5 to 4 m. [An edit-capable grip](../pkg/glide/gesture_tests.blood) can request a change even with no intermediate movement. A viewer grip only previews. This is a scripted comparison. It cannot attribute a raw event that first arrives after the switch.

## What a board host still needs

Suppose a drag starts on card `a` and the host reopens the same bytes before release. [`State.take`](../pkg/boardview/boardview.blood) returns early on equal text. It cannot tell that a new opening should cancel the old drag. [The drag review](https://github.com/hmdfrds/glideboard/issues/57) needs the host to discard that release before dispatch.

[`board.applied`](../pkg/board/write.blood) checks edits against the supplied text. Its arguments carry no opening or revision. [A typed proposal](https://github.com/hmdfrds/glideboard/issues/97) needs to keep the original target and affected scenes through review. Today `State.write` updates the view before returning `Write`. [The proposed board view](https://github.com/hmdfrds/glideboard/issues/98) would wait for the host to acknowledge a new revision. These are comparisons with the separate board reader. Its behaviour is unchanged here.

## Why the final text is insufficient

Give A `x=-0.000` and B `x=+0.000`. Let each confirm the change to `2.5`. Now both have identical bytes, revision 2 and request number 1. In the test host, swapping the acknowledgements or undo requests must fail. A’s undo must restore the minus sign and B’s the plus sign.

[The store check](../tools/check_openings.py) uses two disposable sessions. In each, A changes `+5.000` to `2` at revision 1. Its saved reply is delayed. B reviews and undoes that edit at 2, then repeats it at 3. Revisions 2 and 4 have the same source and token inverse. Their prior revisions differ.

Stop other writers before [recovery](store.md#resolve-a-lost-reply). Replaying A’s original request reports a duplicate applied at 2 while the document is at 4. An undo against 2 must fail. The two trials differ in whose undo is submitted against 4.

| Trial | Original bytes at 5 | Old undo applied | Fresh undo applied |
|---|---|---|---|
| B reviews 4 and requests a new undo | Yes | Absent | 5 |
| Faulty caller replaces 2 with 4 on A’s old undo | Yes | 5 | Absent |

The check reads both receipts, replays only the committed request to confirm its payload and rechecks the resulting revision and bytes. Operation names distinguish the two requests. They cannot prove who was at the keyboard.

## Repeat and limits

Run `python tools/verify.py --group native --group store` following [the verification guide](verification.md). The store comparison expects 88 commands, including four wrong-document refusals and one detected substitution. All source bytes, including the byte order mark, accent, line endings and missing final newline, must round-trip.

[Issue #202](https://github.com/hmdfrds/glideboard/issues/202) tests the caller boundary. [The editor work](https://github.com/hmdfrds/glideboard/issues/182) still needs real host integration, device input, persistence and conversion. Reopen this choice if a host needs multiple simultaneous reviews per opening or cannot retain one authority across all communicating views. Compare that host against these same deliveries before expanding the API.
