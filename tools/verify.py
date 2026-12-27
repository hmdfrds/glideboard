"""Local verification for a clean checkout. Run inside the host's build queue."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
COMPILER = "0.0.21"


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser-shell", type=Path, help="also measure the print examples with this local Chromium headless shell")
    args = parser.parse_args()
    # Respect the caller's PATH, native compiler and system resource guard.
    env = dict(
        os.environ,
        BLOOD_TOOLCHAIN_AUTO="0",
        BLOOD_JOBS="1",
        BLOOD_THREADS="1",
        BLOOD_NO_VERDICT_CACHE="1",
        BLOOD_TEST_VM="0",
        PYTHONDONTWRITEBYTECODE="1",
    )
    pin = (ROOT / "workspace.blood").read_text(encoding="utf-8")
    if f'toolchain: "{COMPILER}"' not in pin:
        raise SystemExit("Workspace and verification toolchain versions disagree.")
    if env.get("BLOOD_TOOLCHAIN", COMPILER) != COMPILER:
        raise SystemExit("Remove the BLOOD_TOOLCHAIN override or use the workspace version.")
    version = verify(["blood", "--version"], env).split()
    if len(version) < 2 or version[1] != COMPILER:
        raise SystemExit(f"Expected Blood {COMPILER} on PATH.")
    lockfile = ROOT / "package.lock"
    locked = lockfile.read_bytes()
    verify(["blood", "pkg", "fetch"], env)
    if lockfile.read_bytes() != locked:
        raise SystemExit("The package lock changed during verification.")
    verify(["blood", "check"], env)
    report = verify(["blood", "test"], env)
    counts = re.findall(r"\b(executed|failed|skipped|refused)=(\d+)\b", report)
    if not any(key == "executed" and int(n) > 0 for key, n in counts):
        raise SystemExit("No native tests ran.")
    if any(key != "executed" and int(n) for key, n in counts):
        raise SystemExit("Resolve or explain incomplete test coverage before release.")

    with tempfile.TemporaryDirectory(prefix="glide-build-") as folder:
        program = Path(folder) / ("glide.exe" if os.name == "nt" else "glide")
        verify(["blood", "build", "glidecli.main", "-o", str(program)], env)
        verify([sys.executable, "tools/smoke.py", str(program)], env)
        verify([sys.executable, "tools/check_agent.py", str(program)], env)
        verify([sys.executable, "tools/check_svg.py", str(program)], env)
        verify([sys.executable, "tools/check_rows.py", str(program)], env)
        verify([sys.executable, "tools/check_rows_svg.py", str(program)], env)
        verify([sys.executable, "tools/check_composition.py", str(program)], env)
        verify([sys.executable, "tools/check_reuse.py", str(program)], env)
        verify([sys.executable, "tools/check_art_svg.py", str(program)], env)
        if args.browser_shell is not None:
            verify([sys.executable, "tools/check_print_browser.py", str(program), str(args.browser_shell.resolve())], env)
        viewer = Path(folder) / ("glideview.exe" if os.name == "nt" else "glideview")
        verify(["blood", "build", "glideview.main", "-o", str(viewer)], env)
        verify([sys.executable, "tools/check_view.py", str(viewer)], env)
        verify([sys.executable, "tools/check_rows_view.py", str(viewer), str(program)], env)
        verify([sys.executable, "tools/check_print_view.py", str(viewer), str(program)], env)
        verify([sys.executable, "tools/check_weave.py", str(program)], env)
        verify([sys.executable, "tools/check_weave_view.py", str(viewer)], env)
        order = Path(folder) / ("order-proof.exe" if os.name == "nt" else "order-proof")
        verify(["blood", "build", "glideorder.main", "-o", str(order)], env)
        verify([sys.executable, "tools/check_order.py", str(order)], env)
        verify([sys.executable, "tools/check_sampling.py", str(program)], env)
        verify([sys.executable, "tools/check_mechanism.py", str(program)], env)
        verify([sys.executable, "tools/check_sampling_view.py", str(viewer), str(program)], env)
        verify([sys.executable, "tools/check_choices.py", str(program)], env)
        verify([sys.executable, "tools/check_choices_view.py", str(viewer), str(program)], env)
        verify([sys.executable, "tools/check_conditions.py", str(program)], env)
        verify([sys.executable, "tools/check_branches_view.py", str(viewer), str(program)], env)

        store = Path(folder) / ("glidestore.exe" if os.name == "nt" else "glidestore")
        verify(["blood", "build", "glidestore.main", "-o", str(store)], env)
        verify([sys.executable, "tools/check_store.py", str(store)], env)
        verify([sys.executable, "tools/check_session.py", str(store), str(program)], env)
        verify([sys.executable, "tools/check_recovery.py", str(store)], env)
    if lockfile.read_bytes() != locked:
        raise SystemExit("The package lock changed during verification.")


if __name__ == "__main__":
    try:
        main()
    except OSError as error:
        print(f"Verification failed. {error}", file=sys.stderr)
        raise SystemExit(1)
