"""Build a small board proof from local sources in a disposable workspace."""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zlib

sys.dont_write_bytecode = True
from check_rows_view import unfilter

ROOT = Path(__file__).resolve().parents[1]


def run(work, *args, combined=False):
    env = dict(os.environ, BLOOD_JOBS="1", BLOOD_THREADS="1", BLOOD_TOOLCHAIN_AUTO="0",
               BLOOD_OFFLINE="1", BLOOD_NO_VERDICT_CACHE="1", BLOOD_TEST_VM="0", GIT_TERMINAL_PROMPT="0")
    result = subprocess.run(args, cwd=work, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        detail = (result.stderr + result.stdout).decode("utf-8", errors="replace").strip()
        raise ValueError(f"{Path(args[0]).name} exited with {result.returncode}.\n{detail}")
    return (result.stdout + result.stderr) if combined else result.stdout


def prepare(work, fixture, name, source=ROOT):
    """Use only board, boardview and the named proof. Leave the project lock untouched."""
    version = run(work, "blood", "--version").split()
    if len(version) < 2 or version[1] != b"0.0.28":
        raise ValueError("Use Blood 0.0.28.")
    shutil.copyfile(source / "workspace.blood", work / "workspace.blood")
    (work / "cmd").mkdir()
    for package, folder in (("board", source / "pkg" / "board"),
                            ("boardview", source / "pkg" / "boardview"),
                            (name, ROOT / "tools" / fixture)):
        dest = work / "pkg" / package
        dest.mkdir(parents=True)
        for path in folder.glob("*.blood"):
            shutil.copyfile(path, dest / path.name)
    run(work, "blood", "pkg", "lock", "--offline")
    return (work / "package.lock").read_bytes()


def build(work, lock, entry, *, release=False):
    binary = work / ("proof.exe" if os.name == "nt" else "proof")
    flags = ["--release"] if release else []
    run(work, "blood", "build", *flags, entry, "-o", str(binary))
    if (work / "package.lock").read_bytes() != lock:
        raise ValueError("The dependency lock changed during testing or compilation.")
    return binary


def rgba_rows(path, dimensions):
    """Require 8-bit RGBA, correct checksums and exactly the expected number of pixels."""
    raw = path.read_bytes()
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError(f"Missing PNG signature in {path.name}.")
    pos = 8
    compressed = bytearray()
    width, height = dimensions
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    while pos + 12 <= len(raw):
        length, tag = struct.unpack_from(">I4s", raw, pos)
        end = pos + 8 + length
        if end + 4 > len(raw) or zlib.crc32(raw[pos + 4:end]) != struct.unpack_from(">I", raw, end)[0]:
            raise ValueError(f"Damaged PNG chunk in {path.name}.")
        if pos == 8:
            if tag != b"IHDR" or raw[pos + 8:end] != header:
                raise ValueError(f"Expected non-interlaced RGBA8 at {dimensions} in {path.name}.")
        elif tag == b"IDAT":
            compressed.extend(raw[pos + 8:end])
        elif tag == b"IEND":
            if not compressed or length or end + 4 != len(raw):
                raise ValueError(f"Invalid PNG ending in {path.name}.")
            break
        elif tag[0] & 32 == 0:
            raise ValueError(f"Unexpected critical chunk {tag!r} in {path.name}.")
        pos = end + 4
    else:
        raise ValueError(f"Incomplete PNG in {path.name}.")

    stride = 1 + width * 4
    limit = height * stride
    stream = zlib.decompressobj()
    try:
        rows = stream.decompress(compressed, limit + 1)
    except zlib.error as error:
        raise ValueError(f"Broken PNG data in {path.name}.") from error
    if (len(rows) != limit or not stream.eof or stream.unused_data or stream.unconsumed_tail
            or any(kind > 4 for kind in rows[::stride])):
        raise ValueError(f"Invalid RGBA scanlines in {path.name}.")

    return unfilter(rows, width * 4, 4)
