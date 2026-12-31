"""Present a pointer move before releasing a gauge under a wrapping caption."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
STAGES = ("before", "held", "released")
OTHER_SIZE = "Capture failed. The window did not open at the requested size. Choose another width or height."


def call(work, *args, stderr=None):
    env = dict(os.environ, BLOOD_JOBS="1", BLOOD_THREADS="1", BLOOD_TOOLCHAIN_AUTO="0",
               BLOOD_OFFLINE="1", GIT_TERMINAL_PROMPT="0")
    p = subprocess.run(args, cwd=work, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=stderr, env=env)
    if p.returncode:
        sys.stderr.buffer.write(p.stdout + (p.stderr or b""))
        raise ValueError(f"{Path(args[0]).name} exited with {p.returncode}.")
    return p


def run(work, *args):
    return call(work, *args).stdout


def index(records):
    expected = {f"{theme}-{count}-{stage}.png" for theme in ("light", "dark")
                for count in ("one", "ten") for stage in STAGES}
    assert len(records) == len(expected) and {r["file"] for r in records} == expected, "missing or duplicate capture"
    return {r["file"]: r for r in records}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_files(records, output):
    rows = index(records)
    for name, row in rows.items():
        assert row["sha256"] == digest(output / name), ("wrong capture", name)
    return rows


def capture(source, output, mode):
    output.mkdir()
    with tempfile.TemporaryDirectory(prefix="drag-") as folder:
        work = Path(folder).resolve()
        if run(work, "blood", "--version").split()[1:2] != [b"0.0.28"]:
            raise ValueError("Use Blood 0.0.28.")
        shutil.copyfile(source / "workspace.blood", work / "workspace.blood")
        for package in ("pkg/glide", "cmd/view"):
            target = work / package
            target.mkdir(parents=True)
            for path in (source / package).glob("*.blood"):
                shutil.copyfile(path, target / path.name)
        # Retain the real entry point and its capabilities. Replace only the last
        # function in the temporary copy with the scripted headless input loop.
        entry = work / "cmd/view/main.blood"
        body = entry.read_bytes().replace(b"\r\n", b"\n")
        marker = b"\npub fn main() -> u8 needs { std.sys.Env, std.sys.Fs, std.sys.Stdio } {"
        prefix, found, tail = body.partition(marker)
        assert found and tail.rstrip().endswith(b"provide { ui.WindowHost } { display(mut s, launch) }\n}")
        assert b"\nfn " not in tail and b" fn " not in tail
        entry.write_bytes(prefix)
        with (work / "cmd/view/capture_drag.blood").open("xb") as f:
            f.write((ROOT / "tools/capture_drag.blood.in").read_bytes())
        run(work, "blood", "pkg", "lock", "--offline")
        lock = (work / "package.lock").read_bytes()
        exe = work / ("drag.exe" if os.name == "nt" else "drag")
        run(work, "blood", "build", "glideview.main", "-o", str(exe))
        assert (work / "package.lock").read_bytes() == lock
        shown = call(output, str(exe), mode, stderr=subprocess.PIPE)
        # One refusal in each of the four trials, from the real window.
        assert shown.stderr.decode("utf-8").splitlines() == [OTHER_SIZE] * 4, shown.stderr
        records = [json.loads(line) for line in shown.stdout.splitlines()]
    fresh = index(records)
    assert set(fresh) == {p.name for p in output.iterdir()}
    for name, row in fresh.items():
        row["sha256"] = digest(output / name)
    saved = output / "measurements.json"
    saved.write_bytes((json.dumps(records, indent=2) + "\n").encode("utf-8"))
    persisted = json.loads(saved.read_bytes())
    assert persisted == records
    rows = verify_files(persisted, output)
    for theme in ("light", "dark"):
        for references in ("one", "ten"):
            prefix = f"{theme}-{references}"
            data = [rows[f"{prefix}-{step}.png"] for step in STAGES]
            lost = mode == "original" and references == "ten"
            assert [r["drag"] for r in data] == [False, True, False]
            assert [r["value"] for r in data] == [0, 1000000, 0 if lost else 1000000]
            assert [r["temporary"] for r in data] == [False, True, not lost]
            for field in ("caption_h", "canvas_y"):
                initial, held, final = [r[field] for r in data]
                assert initial > 0
                assert (held > initial + 20 if lost else held == initial)
                assert (final > initial + 20 if references == "ten" and not lost else final == initial)
            print(mode, prefix, "canvas y", [r["canvas_y"] for r in data], "released", data[-1]["value"])
    # In the corrected viewer these two grips have the same value and
    # position. A caption mix-up still has to fail.
    substitutions = [("light-one-held.png", "light-ten-held.png")]
    if mode == "fixed":
        # Here even the page geometry matches. Releasing clears the live header.
        substitutions.extend((theme + "-one-released.png", theme + "-one-held.png")
                             for theme in ("light", "dark"))
    for other, target in substitutions:
        swapped = [dict(r, sha256=rows[other]["sha256"]) if r["file"] == target else r for r in persisted]
        try:
            verify_files(swapped, output)
        except AssertionError as error:
            if error.args != (("wrong capture", target),):
                raise
        else:
            raise AssertionError(f"Accepted {other} in place of {target}.")
    try:
        index(persisted[:-1] + persisted[:1])
    except AssertionError as error:
        if error.args != ("missing or duplicate capture",):
            raise
    else:
        raise AssertionError("Accepted a missing stage replaced with a duplicate.")
    print(mode, "rejected", len(substitutions), "picture substitutions and a duplicate stage")


def main():
    if not __debug__:
        raise SystemExit("Enable Python assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new folder for native captures")
    parser.add_argument("--before", type=Path, help="trusted checkout before the drag correction")
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    if args.before:
        capture(args.before.resolve(), args.output / "original", "original")
    capture(ROOT, args.output / "fixed", "fixed")
    print("PASS  Two themes and two captions. Native redraw before release, live ring and final value.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(f"Grip check failed. {error}")
