"""Interrupt disposable copies of the store at named boundaries and reopen with the real build."""

import json
import os
import re
from pathlib import Path
import shutil
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

sys.dont_write_bytecode = True
from check_store import check, create, expect, original, receipt, save, snapshot

ROOT = Path(__file__).resolve().parents[1]

# Only a freshly copied test workspace gets this function. The normal
# executable has no pause hook, extra filesystem path or crash switch.
CHECKPOINT = """
priv fn checkpoint(name: str) needs { std.sys.Fs, std.sys.Clock } {
    let requested = try { std.sys.Fs.exists(name)? } catch { _ => false }
    if !requested { return }
    try { std.sys.Fs.write_atomic("entered", b"locked")? } catch { _ => return }
    std.sys.Clock.sleep(std.time.millis(30000i64))
}
"""


def instrument(folder):
    shutil.copyfile(ROOT / "workspace.blood", folder / "workspace.blood")
    # Carry the reviewed lock into the disposable workspace. Blood 0.0.25
    # keeps verified packages outside the checkout. Reuse the same cache and
    # require a frozen fetch before building without network access.
    lock = (ROOT / "package.lock").read_bytes()
    (folder / "package.lock").write_bytes(lock)
    for member in ("cmd", "pkg"):
        for source in (ROOT / member).glob("*/*.blood"):
            target = folder / source.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    code = folder / "cmd/store"
    manifest = code / "package.blood"
    original_caps = manifest.read_text(encoding="utf-8")
    assert original_caps.count("caps: [.Env,") == 1
    manifest.write_bytes(original_caps.replace("caps: [.Env,", "caps: [.Clock, .Env,").encode())
    pattern = r"((?:priv|pub) fn (?:dispatch|main|execute|open_store|operate|publish)\([^\n]+ needs \{ )"
    for filename in ("main.blood", "directory.blood", "store.blood"):
        part = code / filename
        wired, count = re.subn(pattern, r"\1std.sys.Clock, ", part.read_text(encoding="utf-8"))
        assert count == 2, filename
        part.write_bytes(wired.encode())
    path = code / "store.blood"
    contents = path.read_text(encoding="utf-8")
    publish = "db.write_batch_with(batch, .Stable)?"
    assert contents.count(publish) == 1
    contents = contents.replace(publish, 'checkpoint("before")\n        ' + publish + '\n        checkpoint("after")')
    path.write_bytes((contents + CHECKPOINT).encode())
    path = code / "directory.blood"
    send = "try { std.sys.Stdio.write_out(out.source)? }"
    contents = path.read_text(encoding="utf-8")
    assert contents.count(send) == 1
    path.write_bytes(contents.replace(send, 'checkpoint("output")\n            ' + send).encode())

    # In this copy only, let a named row go missing from the in-memory
    # history. The real writer creates every session in this comparison.
    path = code / "receipt.blood"
    contents = path.read_text(encoding="utf-8")
    at = "    let n = r.revision\n"
    assert contents.count(at) == 1 and "skipStep" not in contents
    path.write_bytes(contents.replace(at, '    if r.op == "skipStep" { return true }\n' + at).encode())

    binary = folder / ("interrupted.exe" if os.name == "nt" else "interrupted")
    env = dict(os.environ, BLOOD_JOBS="1", BLOOD_THREADS="1", BLOOD_TOOLCHAIN_AUTO="0")
    env["BLOOD_OFFLINE"] = "1"
    subprocess.run(["blood", "pkg", "fetch", "--frozen"], cwd=folder, env=env, check=True, stdin=subprocess.DEVNULL)
    subprocess.run(["blood", "build", "glidestore.main", "-o", str(binary)],
                   cwd=folder, env=env, check=True, stdin=subprocess.DEVNULL)
    assert (folder / "package.lock").read_bytes() == lock
    return binary


def interrupt(binary, folder, phase, args, data=b"", competing=()):
    (folder / phase).touch(exist_ok=False)
    # Kill only our own child while it holds the real exclusive store handle.
    with subprocess.Popen([binary, *map(str, args)], cwd=folder, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        try:
            child.stdin.write(data)
            child.stdin.close()
            deadline = time.monotonic() + 15
            while not (folder / "entered").exists():
                if child.poll() is not None:
                    raise AssertionError((phase, child.returncode, child.stderr.read(500)))
                if time.monotonic() >= deadline:
                    raise TimeoutError(phase)
                time.sleep(0.01)
            assert (folder / "entered").read_bytes() == b"locked"
            if competing:
                expect(folder, "unavailable", *competing)
            assert child.poll() is None, phase
        finally:
            if child.poll() is None:
                child.kill()
            child.wait(timeout=15)
        assert child.returncode != 0 and not child.stdout.read(), phase


def exercise(binary, folder, phase):
    doc = create(folder)
    request = ("set", doc, 1, "attempt", "later", "east", 5, 2)
    interrupt(binary, folder, phase, request, competing=("pause", doc, 1, "rival"))
    if phase == "before":
        snapshot(folder, doc, 1, original())
        receipt(folder, doc, 1, "attempt")
        save(folder, "fence", doc, 1, "resolve")
        expect(folder, "revision", *request)
        snapshot(folder, doc, 2, original())
    else:
        snapshot(folder, doc, 2, original("2"), undo=True)
        receipt(folder, doc, 2, "attempt", 2)
        expect(folder, "duplicate", *request, revision=2, applied=2)
        save(folder, "undo", doc, 2, "restore")
        snapshot(folder, doc, 3, original())


def closed_output(folder):
    # A writer can commit, yet fail to report success when its client has gone.
    # The pipe's read end is closed before launch. Keep stderr to inspect
    # the structured acknowledgement, then reconcile using a separate call.
    doc = create(folder)
    args = ["set", doc, "1", "unheard", "later", "east", "5", "2"]
    read, write = os.pipe()
    os.close(read)
    try:
        reply = subprocess.run([sys.argv[1], *args], cwd=folder, stdin=subprocess.DEVNULL,
                               stdout=write, stderr=subprocess.PIPE, timeout=15)
    finally:
        os.close(write)
    if os.name == "posix" and reply.returncode == -signal.SIGPIPE:
        # The platform may terminate the writer before stderr can be sent.
        assert not reply.stderr
    else:
        assert reply.returncode == 3, reply
        assert json.loads(reply.stderr) == {
            "ok": False, "schema": "glide-store/1", "status": "unknown", "code": "unknown",
        }
    receipt(folder, doc, 2, "unheard", 2)
    expect(folder, "duplicate", *args, revision=2, applied=2)
    snapshot(folder, doc, 2, original("2"), undo=True)


def pending(folder):
    doc = create(folder)
    with subprocess.Popen([sys.argv[1], "replace", doc, "1", "delayed"], cwd=folder, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        try:
            child.stdin.write(b"glide 1\n")
            child.stdin.flush()
            save(folder, "pause", doc, 1, "stop")
            output, errors = child.communicate(input=b'x = 3\nsay "{x}"', timeout=15)
            check(subprocess.CompletedProcess(child.args, child.returncode, output, errors), "revision")
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=15)
    receipt(folder, doc, 2, "delayed")
    save(folder, "resume", doc, 2, "allow")
    snapshot(folder, doc, 3, original())


def late_acceptance(folder, *, fence):
    doc = create(folder)
    new = original("4", comment="# Late response\r\n")
    args = ["replace", doc, "1", "late"]
    with subprocess.Popen([sys.argv[1], *args], cwd=folder, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        try:
            child.stdin.write(new[:12])
            child.stdin.flush()
            try:
                child.wait(timeout=0.1)
            except subprocess.TimeoutExpired:
                pass
            else:
                raise AssertionError("An incomplete request must wait for input.")
            # No result and even an absent receipt do not establish non-commit.
            receipt(folder, doc, 1, "late")
            if fence:
                save(folder, "fence", doc, 1, "resolve")
            out, err = child.communicate(input=new[12:], timeout=15)
            result = subprocess.CompletedProcess(child.args, child.returncode, out, err)
            if fence:
                check(result, "revision")
            else:
                check(result, "saved", applied=2)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=15)
    if fence:
        receipt(folder, doc, 2, "late")
        receipt(folder, doc, 2, "resolve", 2)
        expect(folder, "revision", *args, data=new)
        snapshot(folder, doc, 2, original())
    else:
        receipt(folder, doc, 2, "late", 2)
        expect(folder, "duplicate", *args, data=new, applied=2)
        snapshot(folder, doc, 2, new)


def missing_step(binary, folder, first):
    doc = create(folder)
    save(folder, "fence", doc, 1, first)
    request = ("set", doc, 2, "rise", "later", "east", 5, 4)
    save(folder, *request)
    snapshot(folder, doc, 3, original("4"), undo=True)
    for args, expected in (
        (("status",), "current"),
        (("receipt", doc, "rise"), "committed"),
        (request, "duplicate"),
        (("compare", doc, 3), "compared"),
    ):
        result = subprocess.run([binary, *map(str, args)], cwd=folder, input=b"",
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        if first == "skipStep":
            check(result, "invalid_store")
        else:
            applied = 3 if expected in ("committed", "duplicate") else 0
            check(result, expected, document=doc, revision=3, applied=applied, can_undo=True)
    # The stored bytes and both receipts are still present.
    snapshot(folder, doc, 3, original("4"), undo=True)
    receipt(folder, doc, 3, first, 2)
    receipt(folder, doc, 3, "rise", 3)


def ceiling(folder):
    # Reach the final editable revision with real requests and real receipts.
    # The names sort in the opposite order to their revisions.
    doc = create(folder)
    for revision in range(1, 255):
        save(folder, "fence", doc, revision, f"keep{255 - revision:03d}")
    receipt(folder, doc, 255, "keep254", 2)
    receipt(folder, doc, 255, "keep001", 255)
    save(folder, "set", doc, 255, "last", "later", "east", 5, 4)
    expect(folder, "compared", "compare", doc, 256, document=doc, revision=256, prior=255,
           can_compare=True, can_write=False, can_set=False, can_undo=False, can_pause=True,
           owner="later", name="east", before="+5.000", after="4", start=original().index(b"+5.000"))
    expect(folder, "limit", "set", doc, 256, "extra", "later", "east", 4, 3)
    save(folder, "pause", doc, 256, "stop")
    expect(folder, "paused", "source", doc, 257)
    expect(folder, "revision", "compare", doc, 256)
    expect(folder, "paused", "compare", doc, 257)
    save(folder, "resume", doc, 257, "back")
    expect(folder, "comparison", "compare", doc, 258)
    snapshot(folder, doc, 258, original("4"))
    receipt(folder, doc, 258, "last", 256)
    expect(folder, "duplicate", "set", doc, 255, "last", "later", "east", 5, 4,
           document=doc, applied=256, revision=258, can_write=False, can_compare=False)
    receipt(folder, doc, 258, "keep254", 2)
    expect(folder, "limit", "set", doc, 258, "extra", "later", "east", 4, 3)


def run_all():
    with TemporaryDirectory(prefix="glide-interrupt-") as temp:
        binary = instrument(Path(temp))
        for operation in ("keepStep", "skipStep"):
            with TemporaryDirectory() as scratch:
                missing_step(binary, Path(scratch), operation)
        with TemporaryDirectory() as scratch:
            ceiling(Path(scratch))
        with TemporaryDirectory() as scratch:
            closed_output(scratch)
        for fence in (False, True):
            with TemporaryDirectory() as scratch:
                late_acceptance(scratch, fence=fence)
        for phase in ("before", "after"):
            with TemporaryDirectory() as scratch:
                exercise(binary, Path(scratch), phase)
            with TemporaryDirectory() as scratch:
                folder = Path(scratch)
                interrupt(binary, folder, phase, ["init"], original())
                if phase == "before":
                    expect(folder, "invalid_store", "status")
                    expect(folder, "exists", "init", data=original())
                else:
                    info = expect(folder, "current", "status", revision=1)
                    snapshot(folder, info["document"], 1, original())
        with TemporaryDirectory() as scratch:
            folder = Path(scratch)
            doc = create(folder)
            interrupt(binary, folder, "output", ["source", doc, 1], competing=("pause", doc, 1, "paused"))
            save(folder, "pause", doc, 1, "paused")
            expect(folder, "paused", "source", doc, 2)
        with TemporaryDirectory() as scratch:
            pending(scratch)
        with TemporaryDirectory() as scratch:
            folder = Path(scratch)
            doc = create(folder)
            save(folder, "set", doc, 1, "move", "later", "east", 5, 2)
            interrupt(binary, folder, "output", ["compare", doc, 2], competing=("pause", doc, 2, "stop"))
            save(folder, "pause", doc, 2, "stop")
            expect(folder, "revision", "compare", doc, 2)
            expect(folder, "paused", "compare", doc, 3)
    print("PASS  Real process interruption before and after writes, closed output, output exclusion, delayed writes with and without a fence, final pause. Missing history step refused. 254 real fences, last set and old receipts at revision 258.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2 or not Path(sys.argv[1]).is_absolute():
        raise SystemExit("Run python check_recovery.py ABSOLUTE_EXE_PATH with assertions enabled.")
    run_all()
