"""Exercise the two board packages outside the workspace, starting with an empty cache."""

import argparse
import hashlib
from itertools import islice
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from verify import native_count

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tools" / "board_consumer"
REPO = "https://github.com/hmdfrds/glideboard.git"
VERSION = "0.1.3"
CONSUMER_TESTS = 92
PACKAGES = ("board", "boardview")
# Full PNGs of Blood 0.0.28 on Server 2022, drawn beside those of 0.0.25 in one run. See docs/verification.md.
WINDOWS_2022 = {
    "light": "ef17f3e4871e1f1496a9c660a47868b14760b82870ac00d9ad1bc5d13c8697b8",
    "dark": "6cebed52409015378420fe3b8cc163d7917d00431b13ebae34d4b0d956d748a4",
}


def check_lock(lock, commit, version, tag, hashes):
    # Only inspect fields of the flat LockedDep records Blood 0.0.28 emitted.
    seen = {}
    for item in lock.decode("utf-8").split("LockedDep {")[1:]:
        fields = re.findall(r'^\s*(\w+): "([^"\r\n]*)"', item, re.MULTILINE)
        dep = dict(fields)
        if len(fields) != len(dep) or "rev" in dep or "name" not in dep:
            raise SystemExit("Unexpected lock fields.")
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
        seen[name] = dep["hash"]
    if set(seen) != set(PACKAGES):
        raise SystemExit("Both board packages must resolve from the same repository.")
    return seen


def grants(lock):
    """Pair each permission with the dependency that receives it."""
    found = {}
    for item in lock.decode("utf-8").split("LockedDep {")[1:]:
        fields = re.findall(r'^\s*(\w+): "([^"\r\n]*)"', item, re.MULTILINE)
        dep = dict(fields)
        name = dep.get("name")
        if not name or name in found or len(fields) != len(dep):
            raise SystemExit("Missing or repeated dependency name or field.")
        rows = [row.strip() for row in item.splitlines()
                if row.lstrip().startswith(("allow_", "caps:", "grants:"))]
        # check_lock handles the two Glideboard pins. Bind callback access to
        # the exact installed Blood packages, including the two content hashes.
        pin = ()
        if name in ("ui", "diff"):
            pin = tuple(dep.get(k) for k in ("url", "path", "version", "commit", "hash"))
            if not all(pin):
                raise SystemExit(f"Incomplete pin for {name}.")
        found[name] = (pin, rows)
    return {key: value for key, value in found.items() if value[1]}


def check_permissions(lock):
    # The viewer's other dependencies, such as kv with file access, have
    # no permission in the caller. Only these three may receive grants.
    workspace = grants((ROOT / "package.lock").read_bytes())
    expected = {"boardview": ((), ["allow_ffi: true"])}
    for name in ("ui", "diff"):
        pin, rows = workspace.get(name, ((), []))
        if len(rows) != 2 or rows[0] != "allow_ffi: true" or not rows[1].startswith("allow_callbacks: ["):
            raise SystemExit(f"Review the {name} callbacks in the workspace lock.")
        expected[name] = (pin, rows)
    if grants(lock) != expected:
        raise SystemExit("Caller pins or permissions differ from the reviewed diff, ui and boardview grants.")


def check_caps(manifest):
    """The caller and both board manifests each declare an empty capability list."""
    if len(re.findall(rb"\bcaps\s*:", manifest)) != 1 or not re.search(rb"(?m)^[ \t]*caps: \[\][ \t]*\r?$", manifest):
        raise SystemExit("Expected an explicit empty capability list.")


def match_sources(checkout, cache, hashes):
    """Compare the published Blood sources, including manifests, with the tested tree."""
    def sources(folder):
        return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*.blood") if p.is_file()}

    for name in PACKAGES:
        wanted = sources(checkout / "pkg" / name)
        folder = cache / hashes[name].removeprefix("blake3:")
        if folder.resolve().parent != cache.resolve():
            raise SystemExit(f"Unexpected cache location for {name}.")
        actual = sources(folder)
        if "package.blood" not in wanted or actual != wanted:
            raise SystemExit(f"The fetched {name} sources differ from this checkout.")
        check_caps(actual["package.blood"])
        if any((folder / path).samefile(checkout / "pkg" / name / path) for path in actual):
            raise SystemExit(f"The fetched {name} aliases a checkout file.")
        print(f"{name} matches {len(wanted)} checked-out source files.", flush=True)


def check_report(report):
    try:
        count = native_count(report)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    if count != CONSUMER_TESTS:
        raise SystemExit(f"Expected {CONSUMER_TESTS} external board tests, saw {count}.")


def check_capture(theme, png, windows_2022):
    digest = hashlib.sha256(png).hexdigest()
    print(theme, digest, flush=True)
    if windows_2022:
        matches = digest == WINDOWS_2022[theme]
    else:
        reference = ROOT / "docs" / "design" / "pictures" / f"board-variable-{theme}.png"
        matches = png == reference.read_bytes()
    if not matches:
        raise SystemExit(f"{theme} differs from the reference capture. Compare the host and fonts.")


def show_star(path):
    """Show the Seed icon for review. Only the full image decides the comparison."""
    from board_fixture import rgba_rows

    print("Seed icon at x=224..239, y=247..262")
    for row in islice(rgba_rows(path, (880, 472)), 247, 263):
        paper = row[4 * 222:4 * 222 + 3]
        line = ""
        for x in range(224, 240):
            delta = max(abs(row[4 * x + k] - paper[k]) for k in range(3))
            line += "#" if delta >= 64 else "+" if delta >= 16 else "."
        print(line)


def exercise(folder, commit, version, tag, hashes, windows_2022, match_checkout):
    env = dict(os.environ, BLOOD_PKG_CACHE=str(folder / "cache"),
               BLOOD_JOBS="1", BLOOD_THREADS="1", BLOOD_TOOLCHAIN_AUTO="0",
               BLOOD_NO_VERDICT_CACHE="1", BLOOD_TEST_VM="0", GIT_TERMINAL_PROMPT="0")
    client = folder / "caller"
    client.mkdir()
    for name in ("caller_tests.blood", "capture.blood"):
        shutil.copyfile(FIXTURE / name, client / name)
    pin = f'tag: "v{version}"' if tag else f'rev: "{commit}"'
    manifest = (FIXTURE / "package.blood.in").read_text(encoding="utf-8")
    contents = manifest.replace("PIN", pin).encode()
    check_caps(contents)
    (client / "package.blood").write_bytes(contents)

    lock = client / "package.lock"
    initial = None

    def run(*args):
        print("+", *args, flush=True)
        result = subprocess.run(args, cwd=client, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output = result.stdout.decode("utf-8", errors="replace")
        print(output.rstrip(), flush=True)
        if result.returncode:
            raise SystemExit(result.returncode)
        if initial is not None and lock.read_bytes() != initial:
            raise SystemExit(f"The lock changed during {args[0]}.")
        return output

    banner = run("blood", "--version").strip()
    if len(banner.splitlines()) != 1 or banner.split()[:2] != ["blood", "0.0.28"]:
        raise SystemExit("Use Blood 0.0.28.")
    run("blood", "pkg", "lock")
    initial = lock.read_bytes()
    resolved = check_lock(initial, commit, version, tag, hashes)
    check_permissions(initial)
    run("blood", "pkg", "fetch", "--frozen")
    if match_checkout:
        match_sources(ROOT, Path(env["BLOOD_PKG_CACHE"]), resolved)
    run("blood", "check")
    check_report(run("blood", "test"))
    binary = client / ("capture.exe" if os.name == "nt" else "capture")
    run("blood", "build", "boardproof.main", "-o", str(binary))
    if any((client / f"{theme}.png").exists() for theme in ("light", "dark")):
        raise SystemExit("Expected fresh capture paths.")
    run(str(binary))
    for theme in ("light", "dark"):
        path = client / f"{theme}.png"
        if windows_2022:
            show_star(path)
        check_capture(theme, path.read_bytes(), windows_2022)
    run("blood", "pkg", "lock", "--offline")
    if match_checkout:
        match_sources(ROOT, Path(env["BLOOD_PKG_CACHE"]), resolved)
    print("Checked", "tag" if tag else "commit", commit, "version", version,
          "source_match", match_checkout, "pinned_hashes", bool(hashes), flush=True)
    print(f"PASS  Independent board consumer, {CONSUMER_TESTS} native tests, both captures and offline lock.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("commit", help="expected full Git commit of both packages")
    parser.add_argument("--version", default=VERSION, help="expected package version, default %(default)s")
    parser.add_argument("--tag", action="store_true", help="request the version tag and verify the commit")
    parser.add_argument("--match-checkout", action="store_true", help="require identical board source files here and in the fresh caller")
    parser.add_argument("--windows-2022", action="store_true", help="require the hosted Windows 2022 PNG digests")
    parser.add_argument("--hashes", nargs=2, metavar=("BOARD", "BOARDVIEW"),
                        help="require both blake3: hashes from the reviewed revision")
    args = parser.parse_args()
    if not re.fullmatch("[0-9a-f]{40}", args.commit):
        parser.error("Supply a lowercase 40-digit Git commit.")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", args.version):
        parser.error("Supply the numeric package version without a leading v.")
    with tempfile.TemporaryDirectory(prefix="board-consumer-") as name:
        exercise(Path(name), args.commit, args.version, args.tag, args.hashes, args.windows_2022, args.match_checkout)


if __name__ == "__main__":
    main()
