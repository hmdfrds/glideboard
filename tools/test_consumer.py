"""Negative controls for the dependencies and captures of the board caller."""

import contextlib
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from check_consumer import (
    REPO, ROOT, VERSION, WINDOWS_2022, check_capture, check_lock, check_report, match_sources,
)

COMMIT = "1" * 40
HASHES = ("blake3:" + "a" * 64, "blake3:" + "b" * 64)


def record(name, digest, tag):
    fields = {"name": name, "url": REPO, "path": f"pkg/{name}", "version": VERSION,
              "commit": COMMIT, "hash": digest}
    if tag:
        fields["ref"] = f"refs/tags/v{VERSION}"
    ffi = "  allow_ffi: true\n" if name == "boardview" else ""
    return "LockedDep {\n" + "".join(f'  {key}: "{value}"\n' for key, value in fields.items()) + ffi + "}\n"


class BoardPins(unittest.TestCase):
    def inspect(self, contents, tag=True):
        with contextlib.redirect_stdout(io.StringIO()):
            check_lock(contents.encode(), COMMIT, VERSION, tag, HASHES)

    def test_direct_pair(self):
        for tag in (True, False):
            pair = record("board", HASHES[0], tag) + record("boardview", HASHES[1], tag)
            self.inspect(pair, tag)
            with self.assertRaises(SystemExit):
                self.inspect(pair, not tag)

    def test_ambiguous_pins(self):
        pair = record("board", HASHES[0], False) + record("boardview", HASHES[1], False)
        for name in ("commit", "rev"):
            with self.subTest(field=name), self.assertRaisesRegex(SystemExit, "lock fields"):
                self.inspect(pair.replace("}", f'  {name}: "{COMMIT}"\n}}', 1), False)

    def test_candidate_must_match_the_external_source_files(self):
        hashes = dict(zip(("board", "boardview"), HASHES))
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp)
            cache = root / "cache"
            for name, digest in hashes.items():
                folder = cache / digest.removeprefix("blake3:")
                for path in (root / "pkg" / name, folder):
                    path.mkdir(parents=True)
                    (path / "package.blood").write_bytes(name.encode())
                    (path / "source.blood").write_bytes(b"reviewed")
            match_sources(root, cache, hashes)
            for name, digest in hashes.items():
                folder = cache / digest.removeprefix("blake3:")
                for change in ("missing", "different", "extra"):
                    with self.subTest(package=name, change=change):
                        path = folder / ("shadow.blood" if change == "extra" else "source.blood")
                        if change == "missing":
                            path.unlink()
                        else:
                            path.write_bytes(b"stale")
                        with self.assertRaisesRegex(SystemExit, f"fetched {name} sources"):
                            match_sources(root, cache, hashes)
                        if change == "extra":
                            path.unlink()
                        else:
                            path.write_bytes(b"reviewed")

    def test_only_boardview_has_a_direct_ffi_grant(self):
        first = record("board", HASHES[0], True)
        second = record("boardview", HASHES[1], True)
        grant = "  allow_ffi: true\n"
        with self.assertRaisesRegex(SystemExit, r"^Unexpected FFI grant for board\.$"):
            self.inspect(first.replace("}\n", grant + "}\n") + second)
        with self.assertRaisesRegex(SystemExit, r"^Unexpected FFI grant for boardview\.$"):
            self.inspect(first + second.replace(grant, ""))

    def test_reject_a_mixed_or_incomplete_pair(self):
        first = record("board", HASHES[0], True)
        second = record("boardview", HASHES[1], True)
        for name, entry in (("board", first), ("boardview", second)):
            other = second if name == "board" else first
            for old, new in ((COMMIT, "2" * 40), (REPO, "https://example.invalid/other.git"), ("pkg/", "shadow/"),
                             ("refs/tags/", "refs/heads/"), (VERSION, "0.0.0"),
                             ("blake3:" + ("a" if name == "board" else "b") * 64, "blake3:" + "c" * 64)):
                with self.subTest(package=name, field=old):
                    with self.assertRaisesRegex(SystemExit, f"Unexpected pin for {name}"):
                        self.inspect(entry.replace(old, new, 1) + other)
            for broken in (entry, entry + other + entry):
                with self.assertRaises(SystemExit):
                    self.inspect(broken)


class BoardReport(unittest.TestCase):
    def test_one_complete_consumer_result(self):
        report = "ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0\n"
        check_report(report)
        for bad in (report.replace("picked=1", "picked=2"), report + report,
                    report.replace("=1", "=2"), report.replace("refused=0", "refused=1")):
            with self.subTest(report=bad), self.assertRaises(SystemExit):
                check_report(bad)


class BoardCaptures(unittest.TestCase):
    def test_desktop_and_hosted_references_are_separate(self):
        pictures = ROOT / "docs" / "design" / "pictures"
        for theme in ("light", "dark"):
            png = (pictures / f"board-variable-{theme}.png").read_bytes()
            previous = (pictures / f"board-{theme}.png").read_bytes()
            with self.subTest(theme=theme), contextlib.redirect_stdout(io.StringIO()):
                check_capture(theme, png, False)
                with self.assertRaises(SystemExit):
                    check_capture(theme, previous, False)
                with self.assertRaises(SystemExit):
                    check_capture(theme, png, True)
                with self.assertRaises(SystemExit):
                    check_capture(theme, png[:-1], False)

    def test_hosted_reference_covers_every_byte_and_the_selected_theme(self):
        digest = hashlib.sha256(b"sample").hexdigest()
        with patch.dict(WINDOWS_2022, light=digest), contextlib.redirect_stdout(io.StringIO()):
            check_capture("light", b"sample", True)
            with self.assertRaises(SystemExit):
                check_capture("light", b"Sample", True)
            with self.assertRaises(SystemExit):
                check_capture("dark", b"sample", True)


if __name__ == "__main__":
    unittest.main()
