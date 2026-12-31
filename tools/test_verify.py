"""Exercise the verifier with a simulated compiler. No build or render runs here."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
import verify

SUMMARY = "ok listed=0 picked=9 executed=9 passed=9 failed=0 skipped=0 refused=0\n"
WORKSPACE = 'Workspace {\n    members: ["pkg/*", "cmd/*"]\n    toolchain: "0.0.28"\n}\n'
UNIT = "....\n----------------------------------------------------------------------\nRan 4 tests in 0.007s\n\nOK\n"
CRANK = "PASS  361 crank poses, both lengths, positive branch, extrema and impossible rod\n"
LANTERN = "PASS  Seven lantern cues, guide comparison from the inspected positions\n"
RULERS = "PASS  Journey scales, keyed readings, paint origins, contrast and print legends.\n"
ATLAS = "PASS  Five atlas edits, both themes, source traces and wrong answers.\n"
ACCOUNTS = "PASS  340 commands, two accounts, 184 altered prints and the borrowed sky.\n"
PREVIEWS = "PASS  59 commands, startup previews, printed scale, missing and incomplete questions.\n"
INDIGO = "PASS  220 commands, two seam drawings, three editions and 368 altered prints.\n"
QUESTIONS = "PASS  111 commands, 30 park questions, 26 printed tables and a refused oversized print.\n"
STORE_RECOVERY = "PASS  Real process interruption before and after writes, closed output, output exclusion, delayed writes with and without a fence, final pause. Missing history step refused. 254 real fences, last set and old receipts at revision 258.\n"
STORE_COMMANDS = "PASS  12 store verbs, 8 recovery rules, 11 altered reports, creation effect, undo rule, byte and revision limits, fence replay, competing creators and writers.\n"
STORE_LANGUAGE = "PASS  204 store calls, 3 programs, exact source, receipts, correction and a refused prior.\n"
GUIDE = ("PASS  35 questions, 56 links, 4 command pairs, 626 other drawings and 21 unselected readings "
         "told apart, 3 default settings, 147 CLI and 65 viewer calls, 42 controls.\n")
DISCOVERY = "PASS  200 calls, three readers, literal and observed comparisons, repair and missing evidence.\n"
FRAMES = "PASS  84 candidate calls for frame identity, fitting, readings and refusals.\n"
PAINT = "PASS  105 calls, 32 outlines, 60 strokes, 50 with a local paint and 16 SVGs.\n"
PRINTS = ("PASS  28 print and inspection calls, 4 stale wheels detected, "
          "4 arrow budget probes at 256 and 257 strokes.\n")
MEASURED = ("PASS  128 calls, 6 focused arrows, 29 SVG/PNG pairs, 14 comparisons, 6 refusals on a hidden "
            "record, 4 frame exports, 3 guide figures, 6 misleading readings, "
            "4 false cell addresses and 80 pixel substitutions rejected.\n")
ARROWS = ("PASS  129 calls, 27 SVG/PNG pairs, 2 frame SVGs, 3 reversals, 10 paired refusals. "
          "Rejected 12 SVG changes, 4 stale heads, 6 leftover wings and 8 covered wings. "
          "One link 46 bytes vs three lines 171 bytes. Fixed wings missed by 24 units.\n")
LAYOUTS = ("PASS  16 print layouts, 358 text boxes, 4 paint renders, "
           "12 cover images and 2 hollow covers rejected. 2 arrow renders and 6 obscured strokes rejected.\n")
EXPORTS = "PASS  Three CLI exports matched and the changed lock was rejected.\n"

# Independent expectation. Each argument names its build entry point, so swapping
# a viewer and a CLI or silently losing a check changes the observed sequence.
CLI, VIEW = "glidecli.main", "glideview.main"
STORE = "glidestore.main"
OPENINGS = "PASS  88 calls, two stores, four wrong-document refusals and one rewritten undo detected.\n"
REQUIRED = {
    "native": [("test_verify",), ("test_record",), ("test_consumer",), ("test_board_headers",), ("test",)],
    "author": [("smoke", CLI), ("check_agent", CLI), ("check_discovery", CLI), ("check_svg", CLI), ("check_single_frame", CLI),
               ("check_cli_parity", CLI), ("check_view", VIEW), ("check_board_svg", "boardsvg.main"),
               ("check_examples", VIEW, CLI)],
    "observations": [("check_rows", CLI), ("check_rows_svg", CLI), ("check_rows_view", VIEW, CLI),
                     ("check_choices", CLI), ("check_choices_view", VIEW, CLI), ("check_rulers", CLI)],
    "print": [("check_composition", CLI), ("check_paint_scope", CLI), ("check_reuse", CLI),
              ("check_lessons", CLI), ("check_art_svg", CLI),
              ("check_print_view", VIEW, CLI), ("check_arrows", VIEW, CLI),
              ("check_measured", VIEW, CLI),
              ("check_label_edges", VIEW, CLI), ("check_frame_edges", VIEW, CLI),
              ("check_weave", CLI), ("check_weave_view", VIEW),
              ("check_order", "glideorder.main"), ("check_atlas", "glideatlas.main", CLI)],
    "models": [("check_sampling", CLI), ("check_mechanism", CLI), ("check_sampling_view", VIEW, CLI),
               ("check_conditions", CLI), ("check_branches_view", VIEW, CLI),
               ("check_accounts", VIEW, CLI),
               ("check_questions", CLI), ("check_question_view", VIEW, CLI), ("check_indigo", VIEW, CLI)],
    "store": [("check_store", STORE), ("check_openings", STORE),
              ("check_session", STORE, CLI), ("check_recovery", STORE),
              ("check_store_language", STORE)],
}
EXPECTED_PLAN = {name: ["check", *(step[0] for step in steps)] for name, steps in REQUIRED.items()}


class Verification(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pin = self.root / "workspace.blood"
        self.pin.write_text(WORKSPACE, encoding="utf-8")
        self.lock = self.root / "package.lock"
        self.lock.write_bytes(b"locked")
        self.commands = []
        self.banner = "blood 0.0.28"
        self.report = SUMMARY
        self.stop_at = None
        self.reports = {}
        self.start(patch.object(verify, "ROOT", self.root))
        self.invoke = self.start(patch.object(verify.subprocess, "run", side_effect=self.command))
        self.preflight = self.start(patch.object(verify.records, "preflight"))
        self.start(patch.dict(os.environ, BLOOD_TOOLCHAIN="0.0.28", BLOOD_JOBS="32", BLOOD_THREADS="32",
                              PYTHONOPTIMIZE="1"))
        self.output = io.StringIO()
        self.start(contextlib.redirect_stdout(self.output))
        self.start(contextlib.redirect_stderr(self.output))

    def start(self, context):
        result = context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)
        return result

    def command(self, args, *, env, **kwargs):
        self.commands.append(args)
        self.assertEqual(env["BLOOD_THREADS"], "1")
        self.assertEqual(env["BLOOD_JOBS"], "1")
        self.assertEqual(env["BLOOD_NO_VERDICT_CACHE"], "1")
        self.assertEqual(env["BLOOD_TEST_VM"], "0")
        self.assertEqual(env["BLOOD_TOOLCHAIN_AUTO"], "0")
        self.assertNotIn("PYTHONOPTIMIZE", env)
        if args[0] == sys.executable:
            name = Path(args[1]).stem
            default = UNIT if name.startswith("test_") else "PASS  fixture\n"
            known = {"check_store": STORE_COMMANDS,
                     "check_recovery": STORE_RECOVERY,
                     "check_store_language": STORE_LANGUAGE,
                     "check_mechanism": CRANK + LANTERN, "check_cli_parity": EXPORTS,
                     "check_rulers": RULERS, "check_atlas": ATLAS, "check_accounts": ACCOUNTS,
                     "check_questions": QUESTIONS, "check_question_view": PREVIEWS,
                     "check_indigo": INDIGO, "check_paint_scope": PAINT, "check_print_browser": LAYOUTS,
                     "check_print_view": PRINTS, "check_arrows": ARROWS,
                     "check_measured": MEASURED, "check_openings": OPENINGS,
                     "check_discovery": DISCOVERY, "check_examples": GUIDE, "check_single_frame": FRAMES}
            text = self.reports.get(name, known.get(name, default))
        else:
            text = self.banner if args == ["blood", "--version"] else self.report if args == ["blood", "test"] else ""
        return subprocess.CompletedProcess(args, 9 if self.stop_at in args else 0, text.encode())

    def observed(self):
        """Resolve temporary paths using only earlier build commands from this invocation."""
        self.assertEqual(self.commands[:3], [["blood", "--version"], ["blood", "pkg", "fetch"], ["blood", "check"]])
        binaries, checks = {}, []
        for cmd in self.commands[3:]:
            if cmd[:2] == ["blood", "build"]:
                self.assertEqual(len(cmd), 5)
                self.assertEqual(cmd[3], "-o")
                self.assertNotIn(cmd[4], binaries)
                binaries[cmd[4]] = cmd[2]
            elif cmd == ["blood", "test"]:
                checks.append(("test",))
            else:
                self.assertEqual(cmd[:2], [sys.executable, f"tools/{Path(cmd[1]).stem}.py"])
                self.assertNotEqual(cmd[1], "tools/test.py")
                checks.append((Path(cmd[1]).stem, *(binaries[arg] for arg in cmd[2:])))
        self.assertCountEqual(binaries.values(), {target for check in checks for target in check[1:]})
        return checks

    def test_no_build_for_plan_or_bad_options(self):
        with patch.object(verify, "ROOT", self.root / "absent"):
            verify.main(["--list"])
        self.assertFalse((self.root / "absent").exists())
        self.assertEqual(json.loads(self.output.getvalue()), {
            "schema": "glide-verification-plan/1", "compiler": "0.0.28", "groups": EXPECTED_PLAN,
            "optional": {"print": ["check_print_browser", "check_rows_browser", "check_board_pictures"]},
        })
        for params in (["--group", "unknown"], ["--group", "print"] * 2, ["--group", "native", "--list"],
                       ["--list", "--records", "bad"], ["--group", "store", "--browser-shell", str(self.lock)],
                       ["--coverage", "bad", "--offline"], ["--coverage", "bad", "--group", "native"]):
            with self.assertRaises(SystemExit) as error:
                verify.main(params)
            self.assertNotEqual(error.exception.code, 0)
        self.invoke.assert_not_called()
        self.preflight.assert_not_called()

    def test_selected_groups_share_binaries_and_preserve_guard(self):
        verify.main(["--offline", "--group", "models", "--group", "observations"])
        self.assertIn(["blood", "pkg", "fetch", "--offline"], self.commands)
        self.assertEqual([c[2] for c in self.commands if c[:2] == ["blood", "build"]],
                         ["glidecli.main", "glideview.main"])
        self.assertEqual(self.commands.count(["blood", "check"]), 1)
        self.assertNotIn(["blood", "test"], self.commands)
        clients = [Path(c[1]).stem for c in self.commands if c[0] == sys.executable]
        self.assertEqual(clients, [s[0] for s in REQUIRED["observations"] + REQUIRED["models"]])
        self.assertIn("Selected groups only", self.output.getvalue())

    def test_default_and_independent_runs_have_the_same_required_checks(self):
        verify.main([])
        self.assertEqual(self.observed(), [step for group in REQUIRED.values() for step in group])
        self.assertIn("All default groups", self.output.getvalue())
        for group, expected in REQUIRED.items():
            with self.subTest(group=group):
                self.commands.clear()
                verify.main(["--group", group])
                self.assertEqual(self.observed(), expected)

    def test_losing_a_mandatory_client_changes_the_observed_plan(self):
        with patch.dict(verify.GROUPS["models"]):
            del verify.GROUPS["models"]["check_conditions"]
            verify.main(["--group", "models"])
        self.assertNotEqual(self.observed(), REQUIRED["models"])

    def test_recorded_runs_execute_the_same_inventory(self):
        self.start(patch.object(verify.records, "snapshot", return_value="a" * 40))
        for target in [None, *REQUIRED]:
            with self.subTest(target=target):
                self.commands.clear()
                folder = self.root / (target or "all")
                folder.mkdir()
                groups = [target] if target else list(REQUIRED)
                flags = ["--group", target] if target else []
                verify.main([*flags, "--records", str(folder)])
                self.assertEqual(self.observed(), [row for group in groups for row in REQUIRED[group]])
                self.assertEqual(sorted(p.stem for p in folder.iterdir()), sorted(groups))
                for group in groups:
                    data = json.loads((folder / f"{group}.json").read_bytes())
                    self.assertEqual(data["steps"], ["check", *(step[0] for step in REQUIRED[group])])
                    self.assertFalse(data["browser"])

    def test_zero_exit_alone_is_insufficient(self):
        self.start(patch.object(verify.records, "snapshot", return_value="a" * 40))
        write = self.start(patch.object(verify.records, "record"))
        for group, name, report in [
            ("store", "check_openings", ""),
            ("store", "check_openings", "PASS  fixture"),
            ("store", "check_openings", OPENINGS.replace("88", "87")),
            ("store", "check_openings", OPENINGS.replace("four wrong", "three wrong")),
            ("store", "check_openings", OPENINGS.replace("one rewritten", "no rewritten")),
            ("store", "check_openings", OPENINGS * 2),
            ("store", "check_openings", OPENINGS + OPENINGS.replace("88", "87")),
            ("store", "check_openings", OPENINGS.replace("88", "87") + OPENINGS),
            ("author", "check_cli_parity", ""),
            ("author", "check_cli_parity", "PASS  fixture"),
            ("author", "check_cli_parity", EXPORTS * 2),
            ("store", "check_recovery", ""),
            ("store", "check_recovery", "PASS  fixture"),
            ("store", "check_recovery", STORE_RECOVERY.replace("254 real", "253 real")),
            ("store", "check_recovery", STORE_RECOVERY.replace(" Missing history step refused.", "")),
            ("store", "check_recovery", STORE_RECOVERY * 2),
            ("store", "check_store", ""),
            ("store", "check_store", "PASS  fixture"),
            ("store", "check_store", STORE_COMMANDS.replace("8 recovery", "7 recovery")),
            ("store", "check_store", STORE_COMMANDS.replace("11 altered", "10 altered")),
            ("store", "check_store", STORE_COMMANDS * 2),
            ("store", "check_store_language", ""),
            ("store", "check_store_language", "PASS  fixture"),
            ("store", "check_store_language", STORE_LANGUAGE.replace("204 ", "203 ")),
            ("store", "check_store_language", STORE_LANGUAGE.replace("3 programs", "2 programs")),
            ("store", "check_store_language", STORE_LANGUAGE * 2),
            ("author", "check_examples", ""),
            ("author", "check_examples", "PASS  fixture"),
            ("author", "check_examples", GUIDE.replace("35 questions", "34 questions")),
            ("author", "check_examples", GUIDE.replace("626 other", "625 other")),
            ("author", "check_examples", GUIDE.replace("42 controls", "41 controls")),
            ("author", "check_examples", GUIDE * 2),
            ("author", "check_discovery", ""),
            ("author", "check_discovery", "PASS  fixture"),
            ("author", "check_discovery", DISCOVERY.replace("200 calls", "199 calls")),
            ("author", "check_discovery", DISCOVERY * 2),
            ("author", "check_single_frame", ""),
            ("author", "check_single_frame", "PASS  fixture"),
            ("author", "check_single_frame", FRAMES.replace("84", "83")),
            ("author", "check_single_frame", FRAMES * 2),
            ("observations", "check_rulers", ""),
            ("observations", "check_rulers", "PASS  fixture"),
            ("observations", "check_rulers", RULERS * 2),
            ("print", "check_atlas", ""),
            ("print", "check_atlas", "PASS  fixture"),
            ("print", "check_atlas", ATLAS * 2),
            ("models", "check_accounts", ""),
            ("models", "check_accounts", "PASS  104 checks"),
            ("models", "check_accounts", ACCOUNTS.replace("340", "339")),
            ("models", "check_accounts", ACCOUNTS.replace("184", "183")),
            ("models", "check_accounts", ACCOUNTS * 2),
            ("models", "check_question_view", ""),
            ("models", "check_question_view", "PASS  fixture"),
            ("models", "check_question_view", PREVIEWS.replace("59 ", "58 ")),
            ("models", "check_question_view", PREVIEWS * 2),
            ("models", "check_indigo", ""),
            ("models", "check_indigo", "PASS  fixture"),
            ("models", "check_indigo", INDIGO.replace("220 ", "219 ")),
            ("models", "check_indigo", INDIGO.replace("368 ", "367 ")),
            ("models", "check_indigo", INDIGO * 2),
            ("models", "check_questions", ""),
            ("models", "check_questions", "PASS  fixture"),
            ("models", "check_questions", QUESTIONS.replace("26 printed", "25 printed")),
            ("models", "check_questions", QUESTIONS * 2),
            ("models", "check_conditions", ""),
            ("models", "check_conditions", "PASS  preliminary\nstopped"),
            ("models", "check_mechanism", CRANK),
            ("models", "check_mechanism", LANTERN),
            ("models", "check_mechanism", CRANK * 2),
            ("models", "check_mechanism", LANTERN + CRANK),
            ("models", "check_conditions", "PASS  preliminary\nPASS  fixture"),
            ("native", "test_record", ""),
            ("native", "test_consumer", UNIT.replace("4 tests", "0 tests")),
            ("native", "test_board_headers", UNIT.replace("OK", "OK (skipped=1)")),
            ("native", "test_verify", UNIT * 2),
            ("print", "check_lessons", ""),
            ("print", "check_paint_scope", ""),
            ("print", "check_paint_scope", "PASS  fixture"),
            ("print", "check_paint_scope", PAINT.replace("105 calls", "104 calls")),
            ("print", "check_paint_scope", PAINT * 2),
            ("print", "check_print_view", ""),
            ("print", "check_print_view", "PASS  fixture\n"),
            ("print", "check_print_view", PRINTS.replace("28 print", "27 print")),
            ("print", "check_print_view", PRINTS.replace("4 stale", "3 stale")),
            ("print", "check_print_view", PRINTS.replace("4 arrow", "3 arrow")),
            ("print", "check_print_view", PRINTS * 2),
            ("print", "check_print_view", PRINTS + PRINTS.replace("4 stale", "3 stale")),
            ("print", "check_print_view", PRINTS.replace("4 stale", "3 stale") + PRINTS),
            ("print", "check_measured", ""),
            ("print", "check_measured", "PASS  fixture\n"),
            ("print", "check_measured", MEASURED.replace("128 calls", "127 calls")),
            ("print", "check_measured", MEASURED.replace("6 focused", "5 focused")),
            ("print", "check_measured", MEASURED.replace("29 SVG", "28 SVG")),
            ("print", "check_measured", MEASURED.replace("14 comparisons", "13 comparisons")),
            ("print", "check_measured", MEASURED.replace("6 refusals", "5 refusals")),
            ("print", "check_measured", MEASURED.replace("4 frame", "3 frame")),
            ("print", "check_measured", MEASURED.replace("3 guide", "2 guide")),
            ("print", "check_measured", MEASURED.replace("6 misleading", "5 misleading")),
            ("print", "check_measured", MEASURED.replace("4 false", "3 false")),
            ("print", "check_measured", MEASURED.replace("80 pixel", "79 pixel")),
            ("print", "check_measured", MEASURED * 2),
            ("print", "check_arrows", ""),
            ("print", "check_arrows", ARROWS.replace("129 calls", "128 calls")),
            ("print", "check_arrows", ARROWS.replace("27 SVG", "26 SVG")),
            ("print", "check_arrows", ARROWS.replace("10 paired", "9 paired")),
            ("print", "check_arrows", ARROWS.replace("4 stale", "3 stale")),
            ("print", "check_arrows", ARROWS.replace("6 leftover", "5 leftover")),
            ("print", "check_arrows", ARROWS.replace("8 covered", "7 covered")),
            ("print", "check_arrows", ARROWS * 2),
            ("print", "check_print_browser", ""),
            ("print", "check_print_browser", "PASS  16 image decodes, inline pages and 358 text boxes."),
            ("print", "check_print_browser", LAYOUTS.replace("12 cover", "11 cover")),
            ("print", "check_print_browser", LAYOUTS.replace("2 hollow", "1 hollow")),
            ("print", "check_print_browser", LAYOUTS.replace("2 arrow", "1 arrow")),
            ("print", "check_print_browser", LAYOUTS.replace("6 obscured", "5 obscured")),
            ("print", "check_print_browser", LAYOUTS * 2),
            ("print", "check_rows_browser", ""),
            ("print", "check_board_pictures", ""),
        ]:
            with self.subTest(name=name, report=report):
                self.reports = {name: report}
                flags = ["--browser-shell", str(self.lock)] if group == "print" else []
                with self.assertRaisesRegex(ValueError, name):
                    verify.main(["--group", group, "--records", str(self.root / "proof"), *flags])
                self.assertEqual(self.commands[-1][1], f"tools/{name}.py")
                write.assert_not_called()
        verify.confirm_client("test_board_headers", UNIT + "dark.png changed pixels\n")
        verify.confirm_client("check_mechanism", CRANK + LANTERN)
        verify.confirm_client("check_cli_parity", EXPORTS)
        verify.confirm_client("check_recovery", STORE_RECOVERY)
        verify.confirm_client("check_store", STORE_COMMANDS)
        verify.confirm_client("check_store_language", STORE_LANGUAGE)
        verify.confirm_client("check_discovery", DISCOVERY)
        verify.confirm_client("check_single_frame", FRAMES)
        verify.confirm_client("check_rulers", RULERS)
        verify.confirm_client("check_atlas", ATLAS)
        verify.confirm_client("check_accounts", ACCOUNTS)
        verify.confirm_client("check_openings", OPENINGS)
        verify.confirm_client("check_questions", QUESTIONS)
        verify.confirm_client("check_question_view", PREVIEWS)
        verify.confirm_client("check_indigo", INDIGO)
        verify.confirm_client("check_reuse", "same paths\nmore detail\nPASS  fixture\n")

    def test_temporary_revision_change_stops_at_the_build(self):
        def revision(root):
            self.assertEqual(root, self.root)
            return "b" * 40 if self.commands and self.commands[-1][:2] == ["blood", "build"] else "a" * 40

        self.start(patch.object(verify.records, "snapshot", side_effect=revision))
        write = self.start(patch.object(verify.records, "record"))
        with self.assertRaisesRegex(ValueError, "checkout changed"):
            verify.main(["--group", "author", "--records", str(self.root / "proof")])
        self.assertEqual(self.commands[-1][:2], ["blood", "build"])
        write.assert_not_called()

    def test_failed_board_check_stops_native_before_recording(self):
        self.start(patch.object(verify.records, "snapshot", return_value="a" * 40))
        write = self.start(patch.object(verify.records, "record"))
        native = REQUIRED["native"]
        for step in ("test_consumer", "test_board_headers"):
            with self.subTest(step=step):
                self.commands.clear()
                self.stop_at = f"tools/{step}.py"
                with self.assertRaises(SystemExit) as error:
                    verify.main(["--group", "native", "--records", str(self.root / "proof")])
                self.assertEqual(error.exception.code, 9)
                self.assertEqual(self.observed(), native[:native.index((step,)) + 1])
                write.assert_not_called()

    def test_browser_is_opt_in_for_print(self):
        verify.main(["--group", "print", "--browser-shell", str(self.lock)])
        cli, = [cmd[4] for cmd in self.commands if cmd[:4] == ["blood", "build", CLI, "-o"]]
        board, = [cmd[4] for cmd in self.commands if cmd[:4] == ["blood", "build", "boardsvg.main", "-o"]]
        self.assertEqual(self.commands[-4:], [
            [sys.executable, "tools/check_print_browser.py", cli, str(self.lock.resolve())],
            [sys.executable, "tools/check_rows_browser.py", cli, str(self.lock.resolve())],
            ["blood", "build", "boardsvg.main", "-o", board],
            [sys.executable, "tools/check_board_pictures.py", board, str(self.lock.resolve())],
        ])

    def test_recorded_browser_must_pass_before_publication(self):
        self.start(patch.object(verify.records, "snapshot", return_value="a" * 40))
        folder = self.root / "proof"
        folder.mkdir()
        flags = ["--group", "print", "--browser-shell", str(self.lock), "--records", str(folder)]
        for check in ["tools/check_print_browser.py", "tools/check_rows_browser.py", "tools/check_board_pictures.py"]:
            with self.subTest(check=check):
                self.stop_at = check
                with self.assertRaises(SystemExit) as error:
                    verify.main(flags)
                self.assertEqual(error.exception.code, 9)
                self.assertEqual(list(folder.iterdir()), [])
        self.stop_at = None
        verify.main(flags)
        record = json.loads((folder / "print.json").read_bytes())
        self.assertIs(record["browser"], True)
        self.assertEqual(record["steps"], EXPECTED_PLAN["print"])

    def test_native_summary_must_account_for_every_test(self):
        self.assertEqual(verify.native_count(SUMMARY), 9)
        for bad in ["", "ok\n", SUMMARY * 2, SUMMARY.replace("9", "0"), SUMMARY.replace("executed=9 ", ""),
                    SUMMARY + "failed:1\n", "unexpected banner\n" + SUMMARY, SUMMARY + "unexpected footer\n",
                    "failed=1\n" + SUMMARY, SUMMARY + "skipped=1\n", SUMMARY + "refused=1\n",
                    *[SUMMARY.replace(k + "=0", k + "=1") for k in ("failed", "skipped", "refused")],
                    *[SUMMARY.replace(k + "=9", k + "=8") for k in ("picked", "passed", "executed")]]:
            with self.subTest(report=bad), self.assertRaises(ValueError):
                verify.native_count(bad)

    def test_conflicting_counters_block_native_record_even_on_zero_exit(self):
        self.start(patch.object(verify.records, "snapshot", return_value="a" * 40))
        write = self.start(patch.object(verify.records, "record"))
        self.report += "failed=1\n"
        with self.assertRaises(ValueError):
            verify.main(["--records", str(self.root / "proof"), "--group", "native"])
        self.assertEqual(self.commands[-1], ["blood", "test"])
        write.assert_not_called()

    def test_active_workspace_pin_and_blood_identity(self):
        pin = 'toolchain: "0.0.28"'
        for decoy in ['// ' + pin + '\n    toolchain: "0.0.20"', pin + '\n    ' + pin]:
            self.pin.write_text(WORKSPACE.replace(pin, decoy), encoding="utf-8")
            with self.subTest(pin=decoy), self.assertRaises(ValueError):
                verify.main(["--group", "native"])
        self.pin.write_text(WORKSPACE, encoding="utf-8")
        with patch.dict(os.environ, BLOOD_TOOLCHAIN="0.0.20"), self.assertRaises(ValueError):
            verify.main(["--group", "native"])
        self.invoke.assert_not_called()
        for banner in ("other 0.0.28", "blood 0.0.21", "blood 0.0.28\nblood 0.0.20"):
            self.banner = banner
            self.commands.clear()
            with self.subTest(banner=banner), self.assertRaises(ValueError):
                verify.main(["--group", "native"])
            self.assertEqual(self.commands, [["blood", "--version"]])

    def test_stopped_group_cannot_write_success(self):
        self.start(patch.object(verify.records, "snapshot", return_value="a" * 40))
        write = self.start(patch.object(verify.records, "record"))
        self.stop_at = "tools/check_agent.py"
        with self.assertRaises(SystemExit) as error:
            verify.main(["--records", str(self.root / "proof"), "--group", "native", "--group", "author"])
        self.assertEqual(error.exception.code, 9)
        self.assertIn(self.stop_at, self.commands[-1])
        self.preflight.assert_called_once_with(self.root, self.root / "proof", ["native", "author"],
                                               "a" * 40, verify.COMPILER, EXPECTED_PLAN)
        write.assert_called_once()
        self.assertEqual(write.call_args.args[3:], ("native", EXPECTED_PLAN["native"], 9, False))
        output = self.output.getvalue()
        self.assertIn("PASS  fixture", output)
        self.assertIn("Passed group native", output)
        self.assertNotIn("Passed group author", output)
        self.assertNotIn("PASS  Selected groups only", output)
        self.assertNotIn("PASS  All default groups", output)

    def test_interrupt_preserves_only_the_finished_group(self):
        def interrupt(args, **kwargs):
            if "tools/check_conditions.py" in args:
                raise KeyboardInterrupt
            return self.command(args, **kwargs)

        self.invoke.side_effect = interrupt
        revision = "a" * 40
        self.start(patch.object(verify.records, "snapshot", return_value=revision))
        folder = self.root / "proof"
        folder.mkdir()
        with self.assertRaises(KeyboardInterrupt):
            verify.main(["--records", str(folder), "--group", "native", "--group", "models"])
        self.assertEqual(list(folder.iterdir()), [folder / "native.json"])
        summary = verify.records.coverage([folder], revision, verify.COMPILER, EXPECTED_PLAN)
        self.assertEqual((summary["groups"], summary["executed"]), (["native"], 9))
        self.assertIn("models", summary["missing"])
        self.assertFalse(summary["complete"])

    def test_changed_lock_or_head_stops_evidence(self):
        def change(args, **kwargs):
            if args == ["blood", "test"]:
                self.lock.write_bytes(b"changed")
            return self.command(args, **kwargs)

        write = self.start(patch.object(verify.records, "record"))
        snapshot = self.start(patch.object(verify.records, "snapshot", return_value="a" * 40))
        self.invoke.side_effect = change
        params = ["--records", str(self.root / "proof"), "--group", "native"]
        with self.assertRaisesRegex(ValueError, "package lock"):
            verify.main(params)
        self.invoke.side_effect = self.command
        snapshot.side_effect = ["a" * 40, "b" * 40]
        with self.assertRaisesRegex(ValueError, "checkout changed"):
            verify.main(params)
        write.assert_not_called()

    def test_coverage_rechecks_revision_before_printing_success(self):
        self.start(patch.object(verify.records, "snapshot", side_effect=["a" * 40, "b" * 40]))
        self.start(patch.object(verify.records, "coverage", return_value={"complete": True, "missing": []}))
        with self.assertRaisesRegex(ValueError, "checkout changed"):
            verify.main(["--coverage", str(self.root)])
        self.assertEqual(self.output.getvalue(), "")
        self.invoke.assert_not_called()
        self.preflight.assert_not_called()

    def test_repeated_coverage_keeps_the_earlier_changed_check_set(self):
        plan = EXPECTED_PLAN
        revision = "a" * 40
        self.start(patch.object(verify.records, "snapshot", return_value=revision))
        old, complete = self.root / "earlier", self.root / "complete"
        verify.records.prepare(complete, list(plan))
        for group, steps in plan.items():
            verify.records.record(complete, revision, verify.COMPILER, group, steps,
                                  9 if group == "native" else 0, False)
        verify.records.prepare(old, ["models"])
        earlier = [step for step in plan["models"] if step != "check_conditions"]
        self.assertNotEqual(earlier, plan["models"])
        verify.records.record(old, revision, verify.COMPILER, "models", earlier, 0, False)
        with self.assertRaisesRegex(ValueError, "steps"):
            verify.main(["--coverage", str(old), "--coverage", str(complete)])
        self.assertEqual(self.output.getvalue(), "")
        self.invoke.assert_not_called()

    def test_partial_coverage_is_read_only_and_nonzero(self):
        self.start(patch.object(verify.records, "snapshot", return_value="a" * 40))
        self.start(patch.object(verify.records, "coverage", return_value={"complete": False, "missing": ["store"]}))
        with self.assertRaises(SystemExit) as error:
            verify.main(["--coverage", str(self.root)])
        self.assertEqual(error.exception.code, 1)
        self.assertEqual(json.loads(self.output.getvalue())["missing"], ["store"])
        self.invoke.assert_not_called()


if __name__ == "__main__":
    unittest.main()
