"""Fetch one verified Windows installer. PowerShell installs it after this process succeeds."""

from hashlib import sha256
import os
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

CURL = Path(os.environ["SystemRoot"]) / "System32" / "curl.exe"
COMMIT = "427981f4d5a53da52eaa1f70b75170bd23c2de46"
URL = f"https://raw.githubusercontent.com/anomalyco/blood/{COMMIT}/tools/install/install.ps1"
DIGEST = "d9d321a1b85fa34f6dd2ba8ebcf2ab4229d657381c043e84cebd7d6b281574df"


def fetch(destination):
    """Retry transport once. Only fresh, verified bytes may reach the installer path."""
    if destination.exists():
        raise FileExistsError("The installer path must be unused.")
    with TemporaryDirectory(dir=destination.parent) as work:
        candidate = Path(work) / "download"
        result = run([
            CURL, "--disable", "--proto", "=https", "--fail", "--silent", "--show-error",
            "--retry", "1", "--retry-max-time", "20", "--connect-timeout", "5", "--max-time", "15",
            "--output", str(candidate), "--write-out", "%{http_code}", URL,
        ], capture_output=True, timeout=40)
        if result.returncode or result.stdout != b"200":
            status = result.stdout.decode("ascii", errors="replace")
            raise RuntimeError(f"Blood installer download failed (curl {result.returncode}, HTTP {status}).")
        if not candidate.is_file() or not candidate.stat().st_size:
            raise ValueError("Missing Windows installer.")
        digest = sha256()
        with candidate.open("rb") as stream:
            for chunk in iter(lambda: stream.read(65536), b""):
                digest.update(chunk)
        if digest.hexdigest() != DIGEST:
            raise ValueError("Unexpected Blood installer digest.")
        candidate.rename(destination)


if __name__ == "__main__":
    version = run([CURL, "--disable", "--version"], capture_output=True, check=True, timeout=5)
    print(version.stdout.splitlines()[0].decode("ascii"))
    fetch(Path(os.environ["RUNNER_TEMP"]) / "install-blood.ps1")
    print(f"Verified Blood installer {COMMIT} sha256={DIGEST}")
