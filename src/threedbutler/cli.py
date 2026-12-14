"""The `3dbutler` command (SPEC-015)."""

import argparse
import json
import socket
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

from . import __version__
from .settings import SettingsError, default_config_dir, load_settings

HOST = "127.0.0.1"  # NFR-07: loopback only


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="3dbutler", description="Start 3DButler and open it in the browser.")
    parser.add_argument("--port", type=int, help="port of the local user interface (default: from settings, else 8765)")
    parser.add_argument("--no-browser", action="store_true", help="start without opening a browser")
    parser.add_argument("--library", type=Path, help="use this library directory for this run only")
    parser.add_argument("--version", action="version", version=f"3DButler {__version__}")
    return parser


def probe_port(host: str, port: int) -> str:
    """'free', '3dbutler' (a 3DButler is already running there) or 'other' (RUN-05)."""
    try:
        with socket.create_connection((host, port), timeout=0.5):
            pass
    except OSError:
        return "free"
    try:
        with urllib.request.urlopen(f"http://{host}:{port}/api/health", timeout=1) as response:
            if json.loads(response.read().decode("utf-8")).get("app") == "3dbutler":
                return "3dbutler"
    except (OSError, ValueError, urllib.error.URLError):
        pass
    return "other"


def open_browser(url: str) -> None:
    """Open the browser as soon as the server accepts connections (in the background)."""
    parsed = urllib.parse.urlparse(url)

    def wait_and_open():
        for _ in range(100):
            try:
                with socket.create_connection((parsed.hostname, parsed.port), timeout=0.2):
                    break
            except OSError:
                threading.Event().wait(0.1)
        webbrowser.open(url)

    threading.Thread(target=wait_and_open, daemon=True).start()


def run_server(app, host: str, port: int) -> None:
    import uvicorn

    uvicorn.run(app, host=host, port=port, log_level="warning")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.library and not args.library.is_dir():  # RUN-07: never created
        print(f"The library {args.library} does not exist or is not a directory.", file=sys.stderr)
        return 1
    config_dir = default_config_dir()
    try:
        settings = load_settings(config_dir)
        port = args.port or settings.port
    except SettingsError as error:
        print(f"Warning: {error}. The settings page will let you fix this.", file=sys.stderr)
        port = args.port or 8765
    url = f"http://{HOST}:{port}/"

    state = probe_port(HOST, port)
    if state == "3dbutler":
        print(f"3DButler is already running at {url}")
        if not args.no_browser:
            open_browser(url)
        return 0
    if state == "other":
        print(f"Port {port} is used by another program. Start with --port <number> to use a different one.",
              file=sys.stderr)
        return 1

    from .web.app import create_app

    app = create_app(config_dir, library_override=args.library)
    print(f"3DButler is running at {url}", flush=True)
    print("Press Ctrl+C to stop.", flush=True)
    if not args.no_browser:
        open_browser(url)
    run_server(app, HOST, port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
