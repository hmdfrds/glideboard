"""Exercise the two board packages outside the workspace, starting with an empty cache."""

import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tools" / "board_consumer"
REPO = "https://github.com/hmdfrds/glideboard.git"
VERSION = "0.1.1"
PACKAGES = ("board", "boardview")
THEMES = ("light", "dark")


def check_lock(lock, commit, version, tag, hashes):
    # Only inspect fields of the flat LockedDep records Blood 0.0.21 emitted.
    seen = set()
    for item in lock.decode("utf-8").split("LockedDep {")[1:]:
        dep = dict(re.findall(r'^\s*(\w+): "([^"\r\n]*)"', item, re.MULTILINE))
        name = dep["name"]
        if name not in PACKAGES:
            if dep.get("url") == REPO:
                raise SystemExit(f"Unexpected Glideboard dependency {name}.")
            continue
        expected = {"url": REPO, "path": f"pkg/{name}", "version": version, "commit": commit,
                    "ref": f"refs/tags/v{version}" if tag else None}
        if hashes:
            expected["hash"] = hashes[PACKAGES.index(name)]
        if not re.fullmatch(r"blake3:[0-9a-f]{64}", dep.get("hash", "")):
            raise SystemExit(f"Missing or invalid package hash for {name}.")
        ffi = re.findall(r"^\s*allow_ffi: (true|false)\s*$", item, re.MULTILINE)
        if ffi != (["true"] if name == "boardview" else []):
            raise SystemExit(f"Unexpected FFI grant for {name}.")
        if name in seen or any(dep.get(k) != v for k, v in expected.items()):
            raise SystemExit(f"Unexpected pin for {name}.")
        print(name, dep["commit"], dep["hash"], flush=True)
        seen.add(name)
    if seen != set(PACKAGES):
        raise SystemExit("Both board packages must resolve from the same repository.")


def exercise(folder, commit, version, tag, hashes):
    env = dict(os.environ, BLOOD_PKG_CACHE=str(folder / "cache"),
               BLOOD_JOBS="1", BLOOD_THREADS="1", BLOOD_TOOLCHAIN_AUTO="0",
               BLOOD_NO_VERDICT_CACHE="1", BLOOD_TEST_VM="0", GIT_TERMINAL_PROMPT="0")
    client = folder / "caller"
    client.mkdir()
    for name in ("caller_tests.blood", "capture.blood"):
        shutil.copyfile(FIXTURE / name, client / name)
    pin = f'tag: "v{version}"' if tag else f'rev: "{commit}"'
    manifest = (FIXTURE / "package.blood.in").read_text(encoding="utf-8")
    (client / "package.blood").write_bytes(manifest.replace("PIN", pin).encode())

    def run(*args):
        print("+", *args, flush=True)
        result = subprocess.run(args, cwd=client, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output = result.stdout.decode("utf-8", errors="replace")
        print(output.rstrip(), flush=True)
        if result.returncode:
            raise SystemExit(result.returncode)
        return output

    if not re.search(r"\b0\.0\.21\b", run("blood", "--version")):
        raise SystemExit("Use Blood 0.0.21.")
    lock = client / "package.lock"
    run("blood", "pkg", "lock")
    initial = lock.read_bytes()
    check_lock(initial, commit, version, tag, hashes)
    run("blood", "check")
    report = run("blood", "test")
    if "executed=1 passed=1 failed=0 skipped=0 refused=0" not in report:
        raise SystemExit("The external consumer test must run and pass.")
    binary = client / ("capture.exe" if os.name == "nt" else "capture")
    run("blood", "build", "boardproof.main", "-o", str(binary))
    run(str(binary))
    captures = {theme: (client / f"{theme}.png").read_bytes() for theme in THEMES}
    for theme, png in captures.items():
        print(theme, hashlib.sha256(png).hexdigest(), flush=True)
    run("blood", "pkg", "lock", "--offline")
    if lock.read_bytes() != initial:
        raise SystemExit("The lock changed on the offline repeat.")
    return captures


def compare_captures(captures, expected):
    for theme in THEMES:
        if captures[theme] != expected[theme]:
            raise SystemExit(f"{theme} differs from the reference capture. Compare the host and fonts.")


def desktop():
    pictures = ROOT / "docs" / "design" / "pictures"
    return {theme: (pictures / f"board-{theme}.png").read_bytes() for theme in THEMES}


def describe_difference(captures):
    from board_fixture import rgba_rows

    for theme, data in captures.items():
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "caller.png"
            path.write_bytes(data)
            actual = list(rgba_rows(path, (880, 472)))
        reference = ROOT / "docs" / "design" / "pictures" / f"board-{theme}.png"
        expected = list(rgba_rows(reference, (880, 472)))
        points = [(x // 4, y) for y, (row, old) in enumerate(zip(actual, expected))
                  for x in range(0, len(row), 4) if row[x:x+4] != old[x:x+4]]
        print(theme, "different pixels", len(points), flush=True)
        for start, end in ((0, 200), (200, 472)):
            region = [(x, y) for x, y in points if start <= y < end]
            if region:
                xs, ys = zip(*region)
                peak = max(abs(actual[y][4*x+k] - expected[y][4*x+k]) for x, y in region for k in range(4))
                print("bounds", len(region), min(xs), min(ys), max(xs), max(ys), "peak channel change", peak)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("commit", help="expected full Git commit of both packages")
    parser.add_argument("--version", default=VERSION, help="expected package version, default %(default)s")
    parser.add_argument("--tag", action="store_true", help="request the version tag and verify the commit")
    parser.add_argument("--compare-v010", action="store_true", help="compare both published releases on the same host")
    parser.add_argument("--hashes", nargs=2, metavar=("BOARD", "BOARDVIEW"),
                        help="require both blake3: hashes from the reviewed revision")
    args = parser.parse_args()
    if not re.fullmatch("[0-9a-f]{40}", args.commit):
        parser.error("Supply a lowercase 40-digit Git commit.")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", args.version):
        parser.error("Supply the numeric package version without a leading v.")
    with tempfile.TemporaryDirectory(prefix="board-consumer-") as name:
        captures = exercise(Path(name), args.commit, args.version, args.tag, args.hashes)
    if args.compare_v010:
        with tempfile.TemporaryDirectory(prefix="board-control-") as name:
            control = exercise(Path(name), "271d425da746230e1de567723644f070d595e70a", "0.1.0", True, (
                "blake3:3d5677b72174d26c71459972a17899109ad92e6afde91aef06473702816ae5c3",
                "blake3:ef645c280c8fc3148f9a6bdb018937bc50f7053ea74cd2de92b959be112a67c1",
            ))
        describe_difference(captures)
        describe_difference(control)
        compare_captures(captures, control)
        print("Matched both tagged releases on this host.")
    compare_captures(captures, desktop())
    print("PASS  Independent board consumer, both captures and offline lock.")


if __name__ == "__main__":
    main()
