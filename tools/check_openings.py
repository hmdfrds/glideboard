"""Replay the same edit in two disposable sessions and identify the undo that won."""

from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from check_store import check, original, run


class Session:
    def __init__(self, folder):
        self.folder = folder
        self.calls = Counter()
        created = self.expect("created", "init", data=original(), revision=1, applied=0)
        self.doc = created["document"]
        self.first = ("set", self.doc, 1, "setA", "later", "east", 5, 2)
        self.snapshot(1, original())

    def send(self, verb, *args, data=b""):
        self.calls[verb] += 1
        return run(self.folder, verb, *args, data=data)

    def expect(self, outcome, *args, data=b"", **fields):
        return check(self.send(*args, data=data), outcome, **fields)

    def snapshot(self, rev, source, undo=False):
        self.expect("current", "status", document=self.doc, revision=rev, editing=True,
                    can_compare=undo, can_undo=undo, needs_correction=False, can_set=True)
        result = self.send("source", self.doc, rev)
        assert result.returncode == 0 and not result.stderr and result.stdout == source, result

    def receipt(self, rev, op):
        result = self.send("receipt", self.doc, op)
        status = json.loads(result.stdout)["status"]
        assert status in ("absent", "committed"), status
        reply = check(result, status, document=self.doc, revision=rev, op=op)
        assert (reply["applied"] == 0) == (status == "absent"), reply
        return reply["applied"]

    def review(self, rev):
        self.snapshot(rev, original("2"), undo=True)
        reply = self.expect("compared", "compare", self.doc, rev, document=self.doc,
                            revision=rev, prior=rev - 1, can_undo=True, can_compare=True,
                            owner="later", name="east", start=104, before="+5.000", after="2")
        assert type(reply["prior"]) is int and type(reply["start"]) is int, reply
        return reply["document"], reply["revision"]

    def save(self, verb, doc, rev, op, *args):
        self.expect("saved", verb, doc, rev, op, *args, document=self.doc,
                    op=op, revision=rev + 1, applied=rev + 1)

    def repeat(self):
        # Hold the completed child's output. No open pipe or lock delays the next caller.
        delayed = self.send(*self.first)
        pin = self.review(2)
        self.save("undo", *pin, "firstUndo")
        self.snapshot(3, original())
        self.save("set", self.doc, 3, "setB", *self.first[4:])
        self.review(4)
        return delayed, ("undo", *pin, "oldUndo")

    def recover(self, delayed):
        # Other writes have stopped. A receipt alone cannot confirm the payload.
        check(delayed, "saved", document=self.doc, revision=2, op="setA", applied=2)
        self.snapshot(4, original("2"), undo=True)
        assert self.receipt(4, "setA") == 2
        self.expect("operation", *self.first[:-1], 3)
        self.expect("duplicate", *self.first, document=self.doc, revision=4, op="setA", applied=2)
        self.expect("revision", "compare", self.doc, 2)
        return ("undo", *self.review(4), "freshUndo")

    def finish(self, old, fresh, *, rewrite):
        assert old == ("undo", self.doc, 2, "oldUndo")
        assert fresh == ("undo", self.doc, 4, "freshUndo")
        assert self.receipt(4, "oldUndo") == self.receipt(4, "freshUndo") == 0
        if rewrite:
            # Faulty caller substitutes just the newer revision on the old request.
            self.save(old[0], old[1], fresh[2], old[3])
            self.snapshot(5, original())
            self.expect("comparison", "compare", self.doc, 5)
            self.expect("revision", *fresh)
        else:
            self.expect("revision", *old)
            assert self.review(4) == fresh[1:3]
            self.save(*fresh)
        self.snapshot(5, original())
        self.expect("comparison", "compare", self.doc, 5)

    def reviewed_undo_won(self):
        # Both final snapshots are identical. Read both names without knowing
        # which caller ran here, then confirm the winning request by replay.
        applied = self.receipt(5, "oldUndo"), self.receipt(5, "freshUndo")
        assert applied in ((0, 5), (5, 0)), applied
        winner = "freshUndo" if applied == (0, 5) else "oldUndo"
        self.expect("operation", "undo", self.doc, 2, winner)
        self.expect("duplicate", "undo", self.doc, 4, winner,
                    document=self.doc, revision=5, op=winner, applied=5)
        # An idempotent answer must leave the stored revision and spelling intact.
        self.snapshot(5, original())
        return winner == "freshUndo"


def verify():
    # Pin the UTF-8 byte offset independently of compare, including the BOM and CRLF.
    assert original()[104:110] == b"+5.000"
    assert original("2") == original()[:104] + b"2" + original()[110:]
    with TemporaryDirectory() as left, TemporaryDirectory() as right:
        correct, faulty = Session(left), Session(right)
        assert correct.doc != faulty.doc
        for here, other in ((correct, faulty), (faulty, correct)):
            here.expect("document", *other.first)
            assert here.receipt(1, "setA") == 0
            here.snapshot(1, original())

        first, old = correct.repeat()
        second, other_old = faulty.repeat()
        fresh = correct.recover(first)
        other_fresh = faulty.recover(second)
        # Same bytes, revision and inverse. Only the document IDs differ.
        correct.expect("document", *other_fresh)
        faulty.expect("document", *fresh)
        correct.finish(old, fresh, rewrite=False)
        faulty.finish(other_old, other_fresh, rewrite=True)
        assert correct.reviewed_undo_won()
        assert not faulty.reviewed_undo_won()

        expected = Counter(init=1, status=10, source=10, set=5, undo=6,
                           receipt=6, compare=6)
        assert correct.calls == faulty.calls == expected, (correct.calls, faulty.calls)
        calls = sum(correct.calls.values()) + sum(faulty.calls.values())
    print(f"PASS  {calls} calls, two stores, four wrong-document refusals and one rewritten undo detected.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2 or not Path(sys.argv[1]).is_absolute():
        raise SystemExit("Run python check_openings.py STORE_EXE with an absolute path and assertions.")
    verify()
