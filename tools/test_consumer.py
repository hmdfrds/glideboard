"""Negative controls for the dependencies and captures of the board caller."""

import contextlib
import hashlib
import io
import os
import re
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from check_consumer import (
    REPO, ROOT, VERSION, WINDOWS_2022, check_caps, check_capture, check_lock, check_permissions, check_report, match_sources,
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
                    (path / "package.blood").write_bytes(b"caps: []\n")
                    (path / "source.blood").write_bytes(b"reviewed")
            match_sources(root, cache, hashes)
            for name, digest in hashes.items():
                folder = cache / digest.removeprefix("blake3:")
                linked = folder / "source.blood"
                linked.unlink()
                os.link(root / "pkg" / name / "source.blood", linked)
                with self.subTest(package=name), self.assertRaisesRegex(SystemExit, "aliases a checkout"):
                    match_sources(root, cache, hashes)
                linked.unlink()
                linked.write_bytes(b"reviewed")
                # A case-only change may compare equal as a Path on Windows.
                source = folder / "source.blood"
                source.unlink()
                renamed = folder / "Source.blood"
                renamed.write_bytes(b"reviewed")
                with self.subTest(package=name), self.assertRaisesRegex(SystemExit, f"fetched {name} sources"):
                    match_sources(root, cache, hashes)
                renamed.unlink()
                source.write_bytes(b"reviewed")
                match_sources(root, cache, hashes)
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

    def test_every_grant_in_the_fresh_caller(self):
        def entry(name, grant):
            return f'LockedDep {{\n  name: "{name}"\n  {grant}\n}}\n'

        workspace = (ROOT / "package.lock").read_text(encoding="utf-8")
        source = "".join("LockedDep {" + item for item in workspace.split("LockedDep {")[1:]
                         if 'name: "diff"' in item or 'name: "ui"' in item)
        ui = "blood_ui_live_relayout_cb"
        pair = record("board", HASHES[0], True) + record("boardview", HASHES[1], True)
        issued = source + pair
        check_permissions(issued.encode())
        for bad in (
            issued.replace(ui, ui + "_more"),
            issued.replace('"blood_diff_lines", ', ""),
            issued.replace("allow_ffi: true", "allow_ffi: false", 1),
            issued + entry("third", "allow_ffi: true"),
            issued + entry("third", f'allow_callbacks: ["{ui}"]'),
            issued + entry("third", "caps: [.Fs]"),
            issued + entry("kv", "caps: [.Fs]"),
            issued.replace("allow_callbacks:", "grants:", 1),
            issued + entry("ui", ""),
            source + pair.replace("allow_ffi: true", ""),
        ):
            self.assertNotEqual(issued, bad)
            with self.assertRaises(SystemExit):
                check_permissions(bad.encode())

    def test_same_permission_on_another_library_is_refused(self):
        deps = (ROOT / "package.lock").read_text(encoding="utf-8").split("LockedDep {")[1:]
        separate = {name: "LockedDep {" + next(d for d in deps if f'name: "{name}"' in d)
                    for name in ("ui", "diff")}
        pair = record("board", HASHES[0], False) + record("boardview", HASHES[1], False)
        for name, item in separate.items():
            rest = "".join(s for k, s in separate.items() if k != name) + pair
            check_permissions((item + rest).encode())
            for field, value in (("url", "https://example.invalid/other.git"), ("path", "other"),
                                 ("commit", "3" * 40), ("hash", HASHES[0]), ("version", "0.0.0")):
                bad = re.sub(rf'{field}: "[^"]+"', f'{field}: "{value}"', item, count=1)
                self.assertNotEqual(item, bad)
                with self.subTest(package=name, field=field), self.assertRaises(SystemExit):
                    check_permissions((bad + rest).encode())

    def test_no_direct_caps_for_either_package_or_the_caller(self):
        paths = [ROOT / "pkg" / name / "package.blood" for name in ("board", "boardview")]
        for path in paths + [ROOT / "tools/board_consumer/package.blood.in"]:
            data = path.read_bytes()
            check_caps(data)
            for change in (b"", b"caps: [.Fs]", b"caps: []\n    caps: [.Stdio]"):
                with self.subTest(path=path, change=change), self.assertRaises(SystemExit):
                    check_caps(data.replace(b"caps: []", change))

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


    def test_release_pair_matches_the_checker_default(self):
        for name in ("board", "boardview"):
            manifest = ROOT / "pkg" / name / "package.blood"
            with self.subTest(package=name):
                lines = [line.strip() for line in manifest.read_text(encoding="utf-8").splitlines()]
                self.assertEqual([line for line in lines if line.startswith("version:")],
                                 [f'version: "{VERSION}"'])

    def test_each_direct_record_needs_its_own_tag_even_at_the_same_commit(self):
        for name, i in (("board", 0), ("boardview", 1)):
            other = ("boardview", "board")[i]
            for tag in (False, True):
                with self.subTest(name=name, tag=tag), self.assertRaisesRegex(SystemExit, f"Unexpected pin for {name}"):
                    self.inspect(record(other, HASHES[1 - i], tag) + record(name, HASHES[i], not tag), tag)

    def test_old_release_and_mixed_pins_are_refused(self):
        first = record("board", HASHES[0], True)
        second = record("boardview", HASHES[1], True)
        pair = first + second
        for bad in (first.replace(VERSION, "0.1.2") + second,
                    first + second.replace(VERSION, "0.1.2"), pair.replace(VERSION, "0.1.2"),
                    pair.replace(f"refs/tags/v{VERSION}", "refs/tags/v0.1.2", 1),
                    record("board", HASHES[1], True) + record("boardview", HASHES[0], True)):
            with self.subTest(lock=bad), self.assertRaises(SystemExit):
                self.inspect(bad)


class BoardReport(unittest.TestCase):
    def test_one_complete_consumer_result(self):
        def summary(n):
            return f"ok listed=0 picked={n} executed={n} passed={n} failed=0 skipped=0 refused=0\n"

        expected = 92
        report = summary(expected)
        check_report(report)
        for bad in (summary(1), summary(expected - 1), summary(expected + 1), report + report,
                    report.replace("picked=92", "picked=93"), report.replace("executed=92", "executed=91"),
                    report.replace("passed=92", "passed=91"), report.replace("failed=0", "failed=1"),
                    report.replace("skipped=0", "skipped=1"), report.replace("refused=0", "refused=1")):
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
                    check_capture("dark" if theme == "light" else "light", png, False)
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
