"""Unsigned local summaries of successful verification groups. Never use them to skip a check."""

import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

SCHEMA = "glide-verification/1"
MAX_BYTES = 32 * 1024
FIELDS = {"schema", "revision", "compiler", "runner", "group", "steps", "executed", "browser"}
NAME = re.compile(r"[a-z][a-z0-9_]{0,63}")
VERSION = re.compile(r"[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}")


def _revision(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", value):
        raise ValueError("A full Git commit ID is required.")
    return value


def _git(root, *args):
    try:
        result = subprocess.run(["git", "--no-optional-locks", *args], cwd=root,
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError:
        raise ValueError("Cannot inspect the Git checkout.") from None
    if result.returncode:
        raise ValueError("Cannot inspect the Git checkout.")
    return result.stdout


def snapshot(root: Path) -> str:
    """Read HEAD and reject tracked, staged or untracked changes, including submodules."""
    # Git also works in ignored copies inside a checkout. Require the actual
    # worktree root, allowing Git for Windows to spell its path differently.
    top = Path(os.fsdecode(_git(root, "rev-parse", "--show-toplevel").rstrip(b"\r\n")))
    try:
        same_root = top.is_absolute() and top.samefile(root)
    except OSError:
        same_root = False
    if not same_root:
        raise ValueError("Verification records require the Git worktree root.")
    revision = _revision(_git(root, "rev-parse", "--verify", "HEAD^{commit}").strip().decode("ascii"))
    if _git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--ignore-submodules=none"):
        raise ValueError("Verification records require a clean Git checkout.")
    # A clean status can hide edits to paths marked assume-unchanged or skip-worktree.
    entries = _git(root, "ls-files", "-v", "-z").split(b"\0")
    if not entries[0] or any(not entry.startswith(b"H ") for entry in entries if entry):
        raise ValueError("Use a full checkout with all tracked files visible to Git.")
    return revision


def _group(name):
    if (not isinstance(name, str) or not NAME.fullmatch(name)
            or re.fullmatch(r"con|prn|aux|nul|com[0-9]|lpt[0-9]", name)):
        raise ValueError("Invalid verification group name.")
    return name


def _steps(steps):
    if (not isinstance(steps, list) or not steps
            or not all(isinstance(s, str) and NAME.fullmatch(s) for s in steps)
            or len(set(steps)) != len(steps)):
        raise ValueError("Expected a nonempty list of unique step IDs.")


def _linked(info):
    return bool(getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def _directory(folder):
    info = folder.lstat()
    if not stat.S_ISDIR(info.st_mode) or _linked(info):
        raise ValueError("Use a regular directory for verification records.")


def prepare(folder: Path, groups: list):
    """Preflight every requested name. A later race still fails at exclusive creation."""
    if isinstance(groups, str):
        raise ValueError("Supply a list of verification groups.")
    names = [_group(group) for group in groups]
    if not names or len(set(names)) != len(names):
        raise ValueError("Choose distinct verification groups.")
    try:
        folder.mkdir(parents=True, exist_ok=True)
        _directory(folder)
        if not os.access(folder, os.W_OK | os.X_OK):
            raise ValueError("The records directory is not writable.")
        for name in names:
            if os.path.lexists(folder / (name + ".json")):
                raise ValueError(f"Refusing to overwrite {name}.json.")
    except OSError:
        raise ValueError("Cannot prepare the records directory.") from None


def _runner():
    return {"python": ".".join(map(str, sys.version_info[:3])), "system": sys.platform,
            "renderer": "warp" if os.environ.get("BLOOD_UI_FORCE_WARP") == "1" else "default"}


def preflight(root: Path, folder: Path, groups: list, revision: str, compiler: str,
              expected: dict[str, list[str]]) -> None:
    """Check the destination and earlier groups before starting the toolchain."""
    if any(_group(group) not in expected for group in groups):
        raise ValueError("Unknown verification group.")
    try:
        relative = folder.resolve().relative_to(root.resolve())
    except ValueError:
        pass  # Outside this checkout.
    else:
        # Check each planned filename before creating any directory.
        for group in groups:
            path = (relative / (group + ".json")).as_posix()
            try:
                _git(root, "check-ignore", "--quiet", "--", "./" + path)
            except ValueError:
                raise ValueError(f"Cannot confirm Git ignores {group}.json. Use an ignored or external directory.") from None
    prepare(folder, groups)
    prior = coverage([folder], revision, compiler, expected)
    if prior["runner"] is not None and prior["runner"] != _runner():
        raise ValueError(f"The current runner differs from {prior['groups'][0]}.json. Use a new directory.")


def _validate(data, revision, compiler, group, steps):
    if not isinstance(data, dict) or set(data) != FIELDS or data["schema"] != SCHEMA:
        raise ValueError(f"Invalid record format for {group}.json.")
    if data["revision"] != revision or data["compiler"] != compiler:
        raise ValueError(f"Wrong revision or Blood compiler for {group}.")
    if data["group"] != group or data["steps"] != steps:
        raise ValueError(f"Wrong group or verification steps for {group}.")
    n, browser = data["executed"], data["browser"]
    if type(n) is not int or (n <= 0 if group == "native" else n != 0):
        raise ValueError(f"Invalid native test count for {group}.")
    if type(browser) is not bool or (browser and group != "print"):
        raise ValueError(f"Invalid browser result for {group}.")
    runner = data["runner"]
    if (not isinstance(runner, dict) or set(runner) != {"python", "system", "renderer"}
            or not isinstance(runner["python"], str) or not VERSION.fullmatch(runner["python"])
            or tuple(map(int, runner["python"].split("."))) < (3, 9)
            or not isinstance(runner["system"], str) or not NAME.fullmatch(runner["system"])
            or runner["renderer"] not in ("default", "warp")):
        raise ValueError(f"Invalid runner identity for {group}.")


def record(folder: Path, revision: str, compiler: str, group: str,
           steps: list[str], executed: int, browser: bool):
    """The caller checks revision and lock again before publishing a completed group."""
    _group(group)
    _steps(steps)
    _revision(revision)
    if not isinstance(compiler, str) or not VERSION.fullmatch(compiler):
        raise ValueError("Invalid Blood compiler version.")
    data = dict(schema=SCHEMA, revision=revision, compiler=compiler, runner=_runner(),
                group=group, steps=steps, executed=executed, browser=browser)
    _validate(data, revision, compiler, group, steps)
    encoded = (json.dumps(data, indent=2, sort_keys=True) + "\n").encode("utf-8")
    if len(encoded) > MAX_BYTES:
        raise ValueError("Record too large.")
    try:
        _directory(folder)
        with (folder / (group + ".json")).open("xb") as stream:
            stream.write(encoded)
    except OSError:
        raise ValueError(f"Cannot create {group}.json exclusively.") from None


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Repeated JSON field.")
    return result


def _read(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or _linked(info) or info.st_size > MAX_BYTES:
        raise ValueError("Expected a small regular verification record.")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(info, opened):
            raise ValueError("Verification record changed during opening.")
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) != info.st_size:
        raise ValueError("Verification record size changed during reading.")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        raise ValueError("Malformed verification record.") from None


def coverage(folders: list[Path], revision: str, compiler: str, expected: dict[str, list[str]]) -> dict:
    """Compare local records against the current plan. Only the plan supplies filenames."""
    _revision(revision)
    if not isinstance(compiler, str) or not VERSION.fullmatch(compiler):
        raise ValueError("Invalid Blood compiler version.")
    if not folders or not expected:
        raise ValueError("Supply at least one directory and one expected group.")
    allowed = {_group(group) + ".json": group for group in expected}
    for steps in expected.values():
        _steps(steps)
    found = {}
    runner = None
    try:
        for folder in folders:
            _directory(folder)
            with os.scandir(folder) as entries:
                for entry in entries:
                    group = allowed.get(entry.name)
                    if group is None:
                        raise ValueError("Unexpected entry in the records directory.")
                    if group in found:
                        raise ValueError(f"Duplicate verification group {group}.")
                    try:
                        data = _read(folder / (group + ".json"))
                    except (OSError, ValueError):
                        raise ValueError(f"Malformed or unreadable {group}.json. Keep it and rerun this group in a new directory.") from None
                    _validate(data, revision, compiler, group, expected[group])
                    if runner is not None and data["runner"] != runner:
                        raise ValueError(f"The runner in {group}.json differs from an earlier group.")
                    runner = data["runner"]
                    found[group] = data
    except OSError:
        raise ValueError("Cannot read verification records.") from None
    missing = [name for name in expected if name not in found]
    return {"schema": "glide-coverage/1", "complete": not missing, "missing": missing,
            "groups": [name for name in expected if name in found],
            "revision": revision, "compiler": compiler, "runner": runner,
            "executed": found.get("native", {}).get("executed", 0),
            "browser": found.get("print", {}).get("browser", False)}
