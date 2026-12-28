"""Exercise the Windows installer transport against a loopback server. No script runs."""

from hashlib import sha256
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep
from unittest.mock import patch

import windows_installer as installer

BODY = b"Fictional sample. Inert text.\n"
OK = 200, BODY
BUSY = 503, b"busy"
BAD = 200, b"other text"
# Repeat the last response on unexpected requests. Request counts must still match.
CASES = [
    ("first", [OK], [200], None),
    ("once", [BUSY, OK], [503], RuntimeError),
    ("recover", [BUSY, OK], [503, 200], None),
    ("unavailable", [BUSY], [503, 503], RuntimeError),
    ("missing", [(404, b"missing"), OK], [404], RuntimeError),
    ("redirect", [(302, BODY), OK], [302], RuntimeError),
    ("copy", [(203, BODY)], [203], RuntimeError),
    ("range", [(206, BODY)], [206], RuntimeError),
    ("empty", [(200, b"")], [200], ValueError),
    ("truncated", [OK], [200], RuntimeError),
    ("timeout", [OK, OK], [200, 200], None),
    ("wrong", [BAD, OK], [200], ValueError),
    ("recover wrong", [BUSY, BAD, OK], [503, 200], ValueError),
    ("delay", [(429, b"later"), OK], [429], RuntimeError),
]


class Reply(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        plan, seen = self.server.plan, self.server.seen
        code, body = plan[min(len(seen), len(plan) - 1)]
        seen.append(code)
        self.send_response(code)
        if code == 302:
            self.send_header("Location", "/other")
        if code == 429:
            self.send_header("Retry-After", "120")
        # A truncated transfer can have exactly the expected digest.
        self.send_header("Content-Length", str(len(body) + int(self.server.test == "truncated")))
        self.end_headers()
        if self.server.test == "timeout" and len(seen) == 1:
            self.wfile.write(body[:4])
            sleep(1.5)
            return
        self.wfile.write(body)


def compare(server, target):
    requests = {}

    def local(args, **kwargs):
        assert args[:4] == [installer.CURL, "--disable", "--proto", "=https"]
        assert args[-1] == installer.URL and kwargs["timeout"] == 40
        assert "--fail" in args and args[args.index("--connect-timeout") + 1] == "5"
        assert args[args.index("--retry-max-time") + 1] == "20"
        assert all(flag not in args for flag in ("--location", "--insecure", "--retry-all-errors"))
        url = f"http://127.0.0.1:{server.server_port}/sample"
        args = [*args[:3], "=http", "--noproxy", "*", *args[4:-1], url]
        if server.test == "once":
            retry = args.index("--retry") + 1
            assert args[retry] == "1"
            args[retry] = "0"
        if server.test == "timeout":
            # Keep the same code and shorten only this transfer's wait.
            limit = args.index("--max-time") + 1
            assert args[limit] == "15"
            args[limit] = "1"
        result = subprocess.run(args, **kwargs)
        if server.test == "copy":
            assert result.returncode == 0 and result.stdout == b"203"
            assert Path(args[args.index("--output") + 1]).read_bytes() == BODY
        server.result = result.returncode, result.stdout
        return result

    with (
        patch.object(installer, "run", side_effect=local) as runs,
        patch.object(installer, "DIGEST", sha256(BODY).hexdigest()),
    ):
        for name, plan, expected, error in CASES:
            server.plan, server.seen = plan, []
            server.test = name
            start = monotonic()
            try:
                installer.fetch(target)
            except (ValueError, RuntimeError) as exc:
                assert type(exc) is error, (name, exc)
                if name.endswith("wrong"):
                    assert "digest" in str(exc)
                assert not target.exists()
            else:
                assert error is None and target.read_bytes() == BODY
                target.unlink()
            assert server.seen == expected and runs.call_count == 1, (name, server.seen)
            runs.reset_mock()
            assert not list(target.parent.iterdir())
            assert name not in requests, name
            requests[name] = len(server.seen)
            elapsed = monotonic() - start
            code, status = server.result
            assert status == str(expected[-1]).encode("ascii")
            if name == "delay":
                assert elapsed < 20, elapsed
            if name == "truncated":
                assert code == 18, code
            print(f"Installer {name} {server.seen} curl {code} in {elapsed:.3f}s")

    return requests


def complete(requests):
    """Check the work observed by the server independently of the case list."""
    once = {"first", "once", "missing", "redirect", "copy", "range", "empty", "truncated", "wrong", "delay"}
    twice = {"recover", "unavailable", "timeout", "recover wrong"}
    return (requests.keys() == once | twice and
            all(requests[name] == 1 for name in once) and
            all(requests[name] == 2 for name in twice))


def check_files(target):
    # A false zero exit by itself must not count as a downloaded file.
    with patch.object(installer, "run", return_value=subprocess.CompletedProcess([], 0, b"200")):
        try:
            installer.fetch(target)
        except ValueError as exc:
            assert "Missing" in str(exc) and not target.exists()
        else:
            raise AssertionError("missing file accepted")
    target.write_bytes(BODY)
    with patch.object(installer, "run") as runs:
        try:
            installer.fetch(target)
        except FileExistsError:
            assert not runs.called and target.read_bytes() == BODY
        else:
            raise AssertionError("stale output accepted")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    with HTTPServer(("127.0.0.1", 0), Reply) as server, TemporaryDirectory() as folder:
        worker = Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        worker.start()
        try:
            target = Path(folder) / "sample.txt"
            counts = compare(server, target)
            check_files(target)
        finally:
            server.shutdown()
            worker.join()
    assert complete(counts), counts
    # Other cases can still pass when the recovery test disappears.
    assert not complete({key: n for key, n in counts.items() if key != "recover"})
    print(f"PASS  Windows installer transport, {len(counts)} cases and {sum(counts.values())} requests, "
          "fresh bytes and digest refusal.")
