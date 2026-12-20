"""Start check for a built 3D Butler application (SPEC-038 APP-05, AC-2).

    python smoke_test_app.py [--timeout SECONDS] -- COMMAND [ARGUMENTS ...]

Starts COMMAND with isolated settings (a temporary library, configuration and cache, a free port),
waits until /api/health answers as 3D Butler, loads the start page; with --window, waits until it reports
its own window as shown (SPEC-039, POST /api/window/front, as a second start asks); then stops it with "Quit 3D Butler"
(POST /quit, as the web interface does) and checks that the process ends. Exit code 0 on success.
Uses only the standard library, so it runs before anything else is installed.
"""

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def health(port: int) -> dict | None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=2) as response:
            return json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError, urllib.error.URLError):
        return None


def window_shown(port: int) -> bool:
    request = urllib.request.Request(f"http://127.0.0.1:{port}/api/window/front", data=b"", method="POST")
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return bool(json.loads(response.read().decode("utf-8")).get("window"))
    except (OSError, ValueError, urllib.error.URLError):
        return False


def fail(message: str, base: Path) -> int:
    print(f"FAILED: {message}")
    log = base / "config" / "3dbutler.log"
    if log.exists():
        print("--- 3dbutler.log ---")
        print(log.read_text(encoding="utf-8", errors="replace"))
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--timeout", type=float, default=90, help="seconds to wait for the first answer")
    parser.add_argument("--window", action="store_true",
                        help="require 3D Butler's own window (SPEC-039); pass the command without --no-browser")
    parser.add_argument("--window-timeout", type=float, default=90, help="seconds to wait for the window")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("a command is required")

    base = Path(tempfile.mkdtemp(prefix="3dbutler-smoke-"))
    process = None
    try:
        (base / "library").mkdir()
        (base / "config").mkdir()
        port = free_port()
        settings = {"library_root": str(base / "library"), "port": port}  # SPEC-011 settings file
        (base / "config" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        env = {**os.environ, "THREEDBUTLER_CONFIG_DIR": str(base / "config"),
               "THREEDBUTLER_CACHE_DIR": str(base / "cache")}
        if os.name != "nt":
            env["BROWSER"] = "true"  # no browser window on the build machine; on Windows pass --no-browser
        process = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL)

        deadline = time.monotonic() + args.timeout
        answer = None
        while time.monotonic() < deadline and process.poll() is None:
            answer = health(port)
            if answer:
                break
            time.sleep(0.5)
        if not answer or answer.get("app") != "3dbutler":
            return fail(f"3D Butler did not answer on port {port} (exit code {process.poll()})", base)
        print(f"3D Butler answered: version {answer.get('version')}")

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=10) as response:
            if response.status != 200:
                return fail(f"the start page answered {response.status}", base)
        if args.window:
            deadline = time.monotonic() + args.window_timeout
            while not window_shown(port):
                if time.monotonic() > deadline or process.poll() is not None:
                    return fail(f"3D Butler did not show its window within {args.window_timeout:g} seconds", base)
                time.sleep(0.5)
            print("3D Butler showed its window")
        request = urllib.request.Request(f"http://127.0.0.1:{port}/quit", method="POST")
        with urllib.request.urlopen(request, timeout=10) as response:
            if response.status != 200:
                return fail(f"quitting answered {response.status}", base)
        try:
            process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            return fail("3D Butler did not stop within 30 seconds after quitting", base)
        print(f"3D Butler stopped (exit code {process.returncode})")
        return 0 if process.returncode == 0 else fail(f"exit code {process.returncode}", base)
    finally:
        if process is not None and process.poll() is None:
            process.kill()
            process.wait(timeout=10)
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
