"""Exercise local summaries in temporary folders. No Git process or compiler runs."""

import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.dont_write_bytecode = True
import verification_record as records

REV = "a" * 40
COMPILER = "0.0.28"
PLAN = {"native": ["check", "test"], "print": ["check_print_view"], "board_session": ["check_session"]}


class RecordTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.folder = self.root / "first"

    def add(self, group, folder=None, browser=False):
        folder = folder or self.folder
        records.prepare(folder, [group])
        records.record(folder, REV, COMPILER, group, PLAN[group], 31 if group == "native" else 0, browser)
        return folder / (group + ".json")

    def coverage(self, *folders):
        return records.coverage(list(folders) or [self.folder], REV, COMPILER, PLAN)

    @patch.object(records.subprocess, "run")
    def test_snapshot_requires_a_clean_checkout_and_a_commit(self, git):
        top = Mock(returncode=0, stdout=os.fsencode(self.root.as_posix()) + b"\r\n")
        head = Mock(returncode=0, stdout=REV.encode() + b"\n")
        clean = Mock(returncode=0, stdout=b"")
        git.side_effect = [top, head, clean, Mock(returncode=0, stdout=b"H tools/test.py\0")]
        self.assertEqual(records.snapshot(self.root), REV)
        self.assertEqual(git.call_args.args[0][-3:], ["ls-files", "-v", "-z"])
        self.assertTrue(all(call.kwargs["cwd"] == self.root for call in git.call_args_list))
        for tag in [b"h", b"S", b"s"]:
            git.side_effect = [top, head, clean, Mock(returncode=0, stdout=b"H visible\0" + tag + b" hidden\0")]
            with self.subTest(tag=tag), self.assertRaisesRegex(ValueError, "full checkout"):
                records.snapshot(self.root)
        for problem in ([head, Mock(returncode=0, stdout=b"?? draft\0")],
                        [head, Mock(returncode=0, stdout=b"M  staged\0")],
                        [Mock(returncode=0, stdout=b"short")], [Mock(returncode=1)], [OSError()]):
            git.side_effect = [top, *problem]
            with self.assertRaises(ValueError):
                records.snapshot(self.root)

    def test_ignored_copy_cannot_use_the_enclosing_repository_commit(self):
        self.folder.mkdir()

        def git(root, *args):
            self.assertEqual(root, self.folder)
            if "--show-toplevel" in args:
                return os.fsencode(self.root.as_posix()) + b"\n"
            if "rev-parse" in args:
                return REV.encode() + b"\n"
            if "status" in args:
                return b""
            self.fail(args)

        with patch.object(records, "_git", side_effect=git), self.assertRaisesRegex(ValueError, "root"):
            records.snapshot(self.folder)

    def test_split_groups_and_optional_browser(self):
        records.prepare(self.folder, list(PLAN))
        self.assertEqual(self.coverage()["missing"], list(PLAN))
        first = self.add("native")
        original = first.read_bytes()
        self.assertNotIn(str(self.root), original.decode())
        self.add("board_session")
        partial = self.coverage()
        self.assertFalse(partial["complete"])
        self.assertEqual(partial["missing"], ["print"])
        other = self.root / "second"
        self.add("print", other, browser=True)
        full = self.coverage(other, self.folder)
        self.assertEqual(full["schema"], "glide-coverage/1")
        self.assertTrue(full["complete"] and full["browser"])
        self.assertEqual((full["groups"], full["missing"], full["executed"]), (list(PLAN), [], 31))
        self.assertEqual(first.read_bytes(), original)
        self.add("print")
        self.assertTrue(self.coverage()["complete"])
        self.assertFalse(self.coverage()["browser"])
        with self.assertRaises(ValueError):
            self.coverage(self.folder, other)

    @patch.object(records.subprocess, "run")
    def test_preflight_checks_each_planned_file_inside_the_checkout(self, git):
        git.side_effect = [Mock(returncode=0), Mock(returncode=1)]
        with self.assertRaisesRegex(ValueError, r"print\.json"):
            records.preflight(self.root, self.folder, ["native", "print"], REV, COMPILER, PLAN)
        self.assertFalse(self.folder.exists())
        for call, group in zip(git.call_args_list, ("native", "print")):
            self.assertEqual(call.kwargs["cwd"], self.root)
            self.assertEqual(call.args[0][-4:], ["check-ignore", "--quiet", "--", f"./first/{group}.json"])
        git.side_effect = [Mock(returncode=128), Mock(returncode=0)]
        with self.assertRaisesRegex(ValueError, r"native\.json"):
            records.preflight(self.root, self.folder, ["native"], REV, COMPILER, PLAN)
        self.assertFalse(self.folder.exists())
        records.preflight(self.root, self.folder, ["native"], REV, COMPILER, PLAN)
        self.assertEqual(list(self.folder.iterdir()), [])

    @patch.object(records.subprocess, "run")
    def test_external_preflight_requires_compatible_prior_results(self, git):
        checkout = self.root / "checkout"
        checkout.mkdir()
        with patch.dict(os.environ, BLOOD_UI_FORCE_WARP="1"):
            prior = self.add("native")
            original = prior.read_bytes()
            records.preflight(checkout, self.folder, ["print"], REV, COMPILER, PLAN)
            with self.assertRaisesRegex(ValueError, "revision"):
                records.preflight(checkout, self.folder, ["print"], "b" * 40, COMPILER, PLAN)
            with self.assertRaisesRegex(ValueError, "steps"):
                records.preflight(checkout, self.folder, ["print"], REV, COMPILER, {**PLAN, "native": ["test"]})
        with patch.dict(os.environ, BLOOD_UI_FORCE_WARP="0"), self.assertRaisesRegex(ValueError, "runner"):
            records.preflight(checkout, self.folder, ["print"], REV, COMPILER, PLAN)
        git.assert_not_called()
        self.assertEqual(prior.read_bytes(), original)
        self.assertEqual(list(self.folder.iterdir()), [prior])

    @patch.object(records.subprocess, "run")
    def test_torn_group_is_named_and_recovery_preserves_the_original_directory(self, git):
        checkout = self.root / "checkout"
        checkout.mkdir()
        first = self.add("native")
        torn = self.folder / "print.json"
        torn.write_bytes(b'{"group":"private-input","steps":[')
        original = {file: file.read_bytes() for file in (first, torn)}
        with self.assertRaisesRegex(ValueError, r"print\.json") as failure:
            self.coverage()
        self.assertNotIn("private-input", str(failure.exception))
        self.assertNotIn(str(self.folder), str(failure.exception))
        with self.assertRaisesRegex(ValueError, r"print\.json"):
            records.preflight(checkout, self.folder, ["board_session"], REV, COMPILER, PLAN)
        git.assert_not_called()

        # Only complete files are copied. Validate the copy, then rerun the missing groups.
        saved = self.root / "saved"
        saved.mkdir()
        with (saved / first.name).open("xb") as out:
            out.write(original[first])
        self.assertEqual(self.coverage(saved)["missing"], ["print", "board_session"])
        fresh = self.root / "fresh"
        self.add("print", fresh)
        self.add("board_session", fresh)
        self.assertTrue(self.coverage(saved, fresh)["complete"])
        self.assertEqual({file: file.read_bytes() for file in self.folder.iterdir()}, original)

    def test_preflight_and_exclusive_creation_preserve_existing_bytes(self):
        records.prepare(self.folder, list(PLAN))
        target = self.folder / "print.json"
        target.write_bytes(b"other writer")
        with self.assertRaises(ValueError):
            records.record(self.folder, REV, COMPILER, "print", PLAN["print"], 0, False)
        with self.assertRaises(ValueError):
            records.prepare(self.folder, ["native", "print"])
        self.assertEqual(target.read_bytes(), b"other writer")
        self.assertEqual(list(self.folder.iterdir()), [target])

    def test_private_values_and_untrusted_names_are_not_used_as_paths(self):
        for group in ["../escape", "CON", "aux", "a/b", "a\\b", "n.json", ""]:
            with self.subTest(group=group), self.assertRaises(ValueError):
                records.prepare(self.folder, [group])
        self.assertFalse(self.folder.exists())
        records.prepare(self.folder, ["native"])
        for group, steps, n, browser in [("../escape", ["check"], 0, False), ("native", ["file/path"], 1, False),
                                         ("native", ["check"], 0, False), ("native", ["test"], True, False),
                                         ("native", ["test"], 1, True), ("print", ["print"], 2, False),
                                         ("print", ["print"], 0, 1), ("print", [], 0, False)]:
            with self.subTest(group=group, steps=steps), self.assertRaises(ValueError):
                records.record(self.folder, REV, COMPILER, group, steps, n, browser)
        self.assertEqual(list(self.folder.iterdir()), [])
        self.assertFalse((self.root / "escape.json").exists())

    def test_coverage_rejects_stale_mixed_incomplete_or_ambiguous_records(self):
        path = self.add("native")
        data = json.loads(path.read_bytes())
        self.add("print")
        changes = [{"schema": "wrong"}, {"revision": "b" * 40}, {"compiler": "0.0.20"},
                   {"group": "print"}, {"steps": ["test"]}, {"steps": ["test", "check"]},
                   {"executed": 0}, {"executed": True}, {"browser": True}, {"output": "private"},
                   {"runner": {}}, {"runner": dict(data["runner"], python="3.9.999")},
                   {"runner": dict(data["runner"], system="")}, {"runner": dict(data["runner"], node="host")}]
        for change in changes:
            path.write_bytes(json.dumps({**data, **change}).encode())
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.coverage()
        original = json.dumps(data).encode()
        for broken in [b"", b"\xff", b"[]", b"{", b'{"executed":31,' + original[1:],
                       original + b" " * records.MAX_BYTES]:
            path.write_bytes(broken)
            with self.subTest(length=len(broken)), self.assertRaisesRegex(ValueError, r"native\.json"):
                self.coverage()
            self.assertEqual(path.read_bytes(), broken)

    def test_regular_files_and_one_consistent_renderer_are_required(self):
        self.folder.mkdir()
        wrong = self.folder / "extra.json"
        wrong.write_bytes(b"{}")
        with self.assertRaises(ValueError):
            self.coverage()
        wrong.unlink()
        (self.folder / "native.json").mkdir()
        with self.assertRaises(ValueError):
            self.coverage()
        (self.folder / "native.json").rmdir()
        if os.name == "posix":
            link = self.folder / "native.json"
            link.symlink_to(self.root / "absent")
            with self.assertRaises(ValueError):
                self.coverage()
            with self.assertRaises(ValueError):
                records.prepare(self.folder, ["native"])
            link.unlink()
        with patch.dict(os.environ, BLOOD_UI_FORCE_WARP="1"):
            self.add("native")
        with patch.dict(os.environ, BLOOD_UI_FORCE_WARP="0"):
            self.add("print")
        with self.assertRaises(ValueError):
            self.coverage()


if __name__ == "__main__":
    unittest.main()
