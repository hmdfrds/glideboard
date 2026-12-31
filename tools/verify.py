"""Local verification for a clean checkout. Run inside the host's build queue."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
import verification_record as records

ROOT = Path(__file__).resolve().parents[1]
COMPILER = "0.0.28"


def verify(command, env):
    print("+", *command, flush=True)
    run = subprocess.run(
        command,
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    report = run.stdout.decode("utf-8", errors="replace")
    print(report, end="" if report.endswith("\n") else "\n", flush=True)
    if run.returncode:
        raise SystemExit(run.returncode)
    return report


# Keep the order stable. A step names either a Blood command or an in-tree
# Python check. Its arguments refer only to binaries built for this run.
TARGETS = {
    "glide": "glidecli", "glideview": "glideview", "order-proof": "glideorder",
    "glidestore": "glidestore", "boardsvg": "boardsvg", "glideatlas": "glideatlas",
}
CLI = ("glide",)
VIEW = ("glideview",)
BOTH = VIEW + CLI
BROWSER_CHECKS = {"check_print_browser": "glide", "check_rows_browser": "glide", "check_board_pictures": "boardsvg"}
GROUPS = {
    "native": {"test_verify": (), "test_record": (), "test_consumer": (),
               "test_board_headers": (), "test": ()},
    "author": {"smoke": CLI, "check_agent": CLI, "check_discovery": CLI, "check_svg": CLI, "check_single_frame": CLI,
               "check_cli_parity": CLI, "check_view": VIEW, "check_board_svg": ("boardsvg",),
               "check_examples": BOTH},
    "observations": {"check_rows": CLI, "check_rows_svg": CLI, "check_rows_view": BOTH,
                     "check_choices": CLI, "check_choices_view": BOTH, "check_rulers": CLI},
    "print": {"check_composition": CLI, "check_paint_scope": CLI, "check_reuse": CLI,
              "check_lessons": CLI, "check_art_svg": CLI,
              "check_print_view": BOTH, "check_arrows": BOTH,
              "check_measured": BOTH, "check_label_edges": BOTH, "check_frame_edges": BOTH,
              "check_weave": CLI, "check_weave_view": VIEW,
              "check_order": ("order-proof",), "check_atlas": ("glideatlas", "glide")},
    "models": {"check_sampling": CLI, "check_mechanism": CLI, "check_sampling_view": BOTH,
               "check_conditions": CLI, "check_branches_view": BOTH,
               "check_accounts": BOTH,
               "check_questions": CLI, "check_question_view": BOTH, "check_indigo": BOTH},
    "store": {"check_store": ("glidestore",), "check_openings": ("glidestore",),
              "check_session": ("glidestore", "glide"),
              "check_recovery": ("glidestore",), "check_store_language": ("glidestore",)},
}


def plan():
    return {name: ["check", *steps] for name, steps in GROUPS.items()}


def native_count(report):
    """Blood 0.0.28 prints exactly one complete native summary."""
    match = re.fullmatch(r"ok listed=0 picked=([0-9]+) executed=([0-9]+) passed=([0-9]+) "
                         r"failed=0 skipped=0 refused=0", report.strip())
    if match is None:
        raise ValueError("Missing, ambiguous or incomplete native summary.")
    picked, executed, passed = map(int, match.groups())
    if executed == 0 or picked != executed or executed != passed:
        raise ValueError("Every selected native test must run and pass.")
    return executed


EXACT_REPORTS = {
    "check_openings": "PASS  88 calls, two stores, four wrong-document refusals and one rewritten undo detected.",
    "check_store": "PASS  12 store verbs, 8 recovery rules, 11 altered reports, creation effect, undo rule, byte and revision limits, fence replay, competing creators and writers.",
    "check_recovery": "PASS  Real process interruption before and after writes, closed output, output exclusion, delayed writes with and without a fence, final pause. Missing history step refused. 254 real fences, last set and old receipts at revision 258.",
    "check_store_language": "PASS  204 store calls, 3 programs, exact source, receipts, correction and a refused prior.",
    "check_examples": "PASS  35 questions, 56 links, 4 command pairs, 626 other drawings and 21 unselected readings "
                      "told apart, 3 default settings, 147 CLI and 65 viewer calls, 28 controls.",
    "check_discovery": "PASS  200 calls, three readers, literal and observed comparisons, repair and missing evidence.",
    "check_cli_parity": "PASS  Three CLI exports matched and the changed lock was rejected.",
    "check_single_frame": "PASS  84 candidate calls for frame identity, fitting, readings and refusals.",
    "check_rulers": "PASS  Journey scales, keyed readings, paint origins, contrast and print legends.",
    "check_paint_scope": "PASS  105 calls, 32 outlines, 60 strokes, 50 with a local paint and 16 SVGs.",
    "check_print_view": "PASS  28 print and inspection calls, 4 stale wheels detected, "
                        "4 arrow budget probes at 256 and 257 strokes.",
    "check_measured": "PASS  128 calls, 6 focused arrows, 29 SVG/PNG pairs, 14 comparisons, 6 refusals on a hidden "
                      "record, 4 frame exports, 3 guide figures, 6 misleading readings, "
                      "4 false cell addresses and 80 pixel substitutions rejected.",
    "check_arrows": "PASS  129 calls, 27 SVG/PNG pairs, 2 frame SVGs, 3 reversals, 10 paired refusals. "
                    "Rejected 12 SVG changes, 4 stale heads, 6 leftover wings and 8 covered wings. "
                    "One link 46 bytes vs three lines 171 bytes. Fixed wings missed by 24 units.",
    "check_print_browser": "PASS  16 print layouts, 358 text boxes, 4 paint renders, "
                           "12 cover images and 2 hollow covers rejected. 2 arrow renders and 6 obscured strokes rejected.",
    "check_atlas": "PASS  Five atlas edits, both themes, source traces and wrong answers.",
    "check_accounts": "PASS  340 commands, two accounts, 184 altered prints and the borrowed sky.",
    "check_question_view": "PASS  59 commands, startup previews, printed scale, missing and incomplete questions.",
    "check_indigo": "PASS  220 commands, two seam drawings, three editions and 368 altered prints.",
    "check_questions": "PASS  111 commands, 30 park questions, 26 printed tables and a refused oversized print.",
}


def confirm_client(step, report):
    """Every local client has a completion signal beyond its exit status."""
    lines = report.strip().splitlines()
    if step.startswith("test_"):
        # unittest writes to stderr. Buffered fixture details can follow its result.
        summaries = [line for line in lines if line.startswith("Ran ")]
        outcomes = [line for line in lines if line.startswith(("OK", "FAILED"))]
        if (len(summaries) != 1 or not re.fullmatch(r"Ran [1-9][0-9]* tests? in [0-9]+(?:\.[0-9]+)?s", summaries[0])
                or outcomes != ["OK"] or lines.index(summaries[0]) > lines.index("OK")):
            raise ValueError(f"Missing or incomplete unit test result for {step}.")
    elif not lines or not re.fullmatch(r"PASS  \S.*", lines[-1]):
        raise ValueError(f"Missing completion message from {step}.")
    elif step in EXACT_REPORTS and lines[-1] != EXACT_REPORTS[step]:
        raise ValueError(f"Incomplete result from {step}.")
    elif step == "check_mechanism":
        # The client reports two independent experiments in sequence.
        results = [line.partition(",")[0] for line in lines if line.startswith("PASS  ")]
        if results != ["PASS  361 crank poses", "PASS  Seven lantern cues"]:
            raise ValueError("Expected both check_mechanism results.")
    elif any(line.startswith("PASS  ") for line in lines[:-1]):
        raise ValueError(f"Expected one final result from {step}.")


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--list", dest="listing", action="store_true", help="print the plan without building")
    action.add_argument("--coverage", nargs="+", action="extend", type=Path, metavar="DIR",
                        help="check all supplied directories against the clean revision without building")
    action.add_argument("--group", choices=GROUPS, action="append", help="run one group, repeat to select more")
    parser.add_argument("--records", type=Path, metavar="DIR", help="save one new local record per passed group")
    parser.add_argument("--offline", action="store_true", help="use cached locked dependencies only")
    parser.add_argument("--browser-shell", type=Path, help="measure prints, observation points and board pictures with a local Chromium headless shell")
    args = parser.parse_args(argv)
    if (args.listing or args.coverage) and (args.records or args.browser_shell or args.offline):
        parser.error("Use inspection options without run options.")
    if args.group and len(args.group) != len(set(args.group)):
        parser.error("Select a group only once per run.")
    args.groups = [name for name in GROUPS if not args.group or name in args.group]
    if args.browser_shell and ("print" not in args.groups or not args.browser_shell.is_file()):
        parser.error("Supply a local browser shell and include the print group.")
    return args


def run(args):
    # Respect the caller's PATH, native compiler and external resource guard.
    env = dict(os.environ, BLOOD_TOOLCHAIN_AUTO="0", BLOOD_JOBS="1", BLOOD_THREADS="1",
               BLOOD_NO_VERDICT_CACHE="1", BLOOD_TEST_VM="0", PYTHONDONTWRITEBYTECODE="1")
    # The Python checks use assertions. A parent shell may have disabled them.
    env.pop("PYTHONOPTIMIZE", None)
    fetch = ["blood", "pkg", "fetch"]
    if args.offline:
        env["BLOOD_OFFLINE"] = "1"
        fetch.append("--offline")
    pin = (ROOT / "workspace.blood").read_text(encoding="utf-8")
    pins = [line.strip() for line in pin.splitlines() if re.match(r"^\s*toolchain\b", line)]
    if pins != [f'toolchain: "{COMPILER}"'] or env.get("BLOOD_TOOLCHAIN", COMPILER) != COMPILER:
        raise ValueError("The workspace, environment and verification toolchain versions must agree.")
    if args.records:
        revision = records.snapshot(ROOT)
        records.preflight(ROOT, args.records, args.groups, revision, COMPILER, plan())
    lockfile = ROOT / "package.lock"
    locked = lockfile.read_bytes()

    def checked(command):
        report = verify(command, env)
        if lockfile.read_bytes() != locked:
            raise ValueError("The package lock changed during verification.")
        if args.records and records.snapshot(ROOT) != revision:
            raise ValueError("The checkout changed during verification.")
        return report

    version = checked(["blood", "--version"]).strip()
    if len(version.splitlines()) != 1 or version.split()[:2] != ["blood", COMPILER]:
        raise ValueError(f"Expected Blood {COMPILER} on PATH.")
    checked(fetch)
    checked(["blood", "check"])
    with tempfile.TemporaryDirectory(prefix="glide-build-") as folder:
        built = {}

        def binary(name):
            if name not in built:
                path = Path(folder) / (name + (".exe" if os.name == "nt" else ""))
                checked(["blood", "build", TARGETS[name] + ".main", "-o", str(path)])
                built[name] = str(path)
            return built[name]

        def client(step, *arguments):
            report = checked([sys.executable, "tools/" + step + ".py", *arguments])
            confirm_client(step, report)

        for group in args.groups:
            print(f"Running group {group}", flush=True)
            count = 0
            for step, deps in GROUPS[group].items():
                if step == "test":
                    count = native_count(checked(["blood", "test"]))
                else:
                    client(step, *(binary(dep) for dep in deps))
            browser = group == "print" and args.browser_shell is not None
            if browser:
                for step, name in BROWSER_CHECKS.items():
                    client(step, binary(name), str(args.browser_shell.resolve()))
            if args.records:
                if records.snapshot(ROOT) != revision:
                    raise ValueError("The checkout changed during verification.")
                records.record(args.records, revision, COMPILER, group, plan()[group], count, browser)
            print(f"Passed group {group}", flush=True)
    if lockfile.read_bytes() != locked:
        raise ValueError("The package lock changed during verification.")
    if args.records and records.snapshot(ROOT) != revision:
        raise ValueError("The checkout changed during verification.")
    print("PASS  " + ("All default groups" if len(args.groups) == len(GROUPS)
                      else "Selected groups only") + "  " + ", ".join(args.groups))


def main(argv=None):
    args = arguments(argv)
    if args.listing:
        print(json.dumps({"schema": "glide-verification-plan/1", "compiler": COMPILER, "groups": plan(),
                          "optional": {"print": list(BROWSER_CHECKS)}}))
    elif args.coverage:
        revision = records.snapshot(ROOT)
        summary = records.coverage(args.coverage, revision, COMPILER, plan())
        if records.snapshot(ROOT) != revision:
            raise ValueError("The checkout changed during the coverage check.")
        print(json.dumps(summary, sort_keys=True))
        if not summary["complete"]:
            raise SystemExit(1)
    else:
        run(args)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        print(f"Verification failed. {error}", file=sys.stderr)
        raise SystemExit(1)
