"""The `3dbutler` command (SPEC-015; launchers, log file and the Dock on macOS: SPEC-016)."""

import argparse
import io
import json
import socket
import sys
import threading
import traceback
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

from . import __version__
from .dock import event_loop_factory
from .launchers import LauncherError, Launchers
from .settings import SettingsError, default_config_dir, load_settings
from .system import show_error_dialog

HOST = "127.0.0.1"  # NFR-07: loopback only
LOG_NAME = "3dbutler.log"  # SPEC-016 LCH-09


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="3dbutler", description="Start 3D Butler and open it in the browser.")
    parser.add_argument("--port", type=int, help="port of the local user interface (default: from settings, else 8765)")
    parser.add_argument("--no-browser", action="store_true", help="start without opening a browser")
    parser.add_argument("--library", type=Path, help="use this library directory for this run only")
    parser.add_argument("--version", action="version", version=f"3D Butler {__version__}")
    launcher = parser.add_mutually_exclusive_group()  # SPEC-016 LCH-06
    launcher.add_argument("--create-launcher", action="store_true",
                          help="create (or replace) the launcher for this system and exit")
    launcher.add_argument("--remove-launcher", action="store_true", help="remove the launcher and exit")
    parser.add_argument("--launched", action="store_true", help=argparse.SUPPRESS)  # LCH-09: used by launchers
    parser.add_argument("--packaged", action="store_true", help=argparse.SUPPRESS)  # SPEC-038 APP-03
    return parser


def probe_port(host: str, port: int) -> str:
    """'free', '3dbutler' (a 3D Butler is already running there) or 'other' (RUN-05)."""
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


class AppServer:
    """The web server; stop() ends it after the requests in progress (RUN-06, SPEC-016 LCH-08)."""

    def __init__(self, app, host: str, port: int):
        import uvicorn

        self._server = uvicorn.Server(uvicorn.Config(app, host=host, port=port, log_level="warning"))
        app.state.quit = self.stop  # LCH-08: "Quit 3D Butler" in the web interface

    @property
    def started(self) -> bool:
        return self._server.started

    def run(self) -> None:
        self._server.run()

    def stop(self) -> None:
        self._server.should_exit = True


def serve(server, url: str, make_loop) -> None:
    """Runs the server; on macOS from the launcher, the event loop for the Dock (LCH-04) runs on the main
    thread and the server beside it. Elsewhere the server runs alone (Q-179)."""
    loop = None
    if make_loop is not None:
        try:
            loop = make_loop(lambda: webbrowser.open(url), server.stop)
        except Exception as error:  # noqa: BLE001 - without the Dock, "Quit" in the web interface remains
            print(f"The Dock integration is not available: {error}", file=sys.stderr, flush=True)
    if loop is None:
        server.run()
        return

    def run_then_end_loop():
        try:
            server.run()
        finally:
            loop.stop()  # AC-7: the process ends with the server

    thread = threading.Thread(target=run_then_end_loop, name="3dbutler-server")
    try:
        loop.run(thread.start)
    except Exception as error:  # noqa: BLE001
        print(f"The Dock integration is not available: {error}", file=sys.stderr, flush=True)
    if thread.ident is None:  # the loop failed before the server started
        server.run()
    else:
        thread.join()


def run_server(app, host: str, port: int, launched: bool = False) -> None:
    serve(AppServer(app, host, port), f"http://{host}:{port}/", event_loop_factory(launched=launched))


def launchers() -> Launchers:
    return Launchers()


def launcher_command(args) -> int:
    """LCH-06, AC-2: create or remove the launcher, print what was done and exit."""
    place = launchers()
    try:
        if args.create_launcher:
            print(f"Launcher created: {place.create()}")
            print(f"It starts 3D Butler with {place.python}.")
        else:
            removed = place.remove()
            print(f"Launcher removed: {removed}" if removed else "There is no launcher to remove.")
    except LauncherError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


class LaunchLog:
    """LCH-09: without a terminal, output goes to the log file, replaced at each start.

    Output is held back until it is clear that this start runs a server or fails; a start that only
    opens the browser on a running 3D Butler (LCH-10) leaves that instance's log alone.
    """

    def __init__(self, path: Path):
        self.path = path
        self.failure: str | None = None
        self._buffer = io.StringIO()
        self._file = None
        sys.stdout = sys.stderr = self._buffer

    def open(self) -> None:
        if self._file is not None:
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._file = open(self.path, "w", encoding="utf-8", buffering=1)  # noqa: SIM115 - open for the run
        except OSError:
            return
        self._file.write(self._buffer.getvalue())
        sys.stdout = sys.stderr = self._file


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.create_launcher or args.remove_launcher:
        return launcher_command(args)
    if not args.launched:
        return start(args)
    log = LaunchLog(default_config_dir() / LOG_NAME)
    try:
        code = start(args, log)
    except Exception:  # noqa: BLE001 - LCH-09: whatever stops a launched start is reported
        log.open()
        traceback.print_exc()
        show_error_dialog(f"3D Butler stopped because of an error. Details are in {log.path}.")
        return 1
    if code != 0:
        log.open()
        show_error_dialog(f"3D Butler cannot start: {log.failure or 'see the log file'}. "
                          f"Details are in {log.path}.")
    return code


def start(args, log: LaunchLog | None = None) -> int:
    """SPEC-015: start the server and open the browser."""
    if args.library and not args.library.is_dir():  # RUN-07: never created
        print(f"The library {args.library} does not exist or is not a directory.", file=sys.stderr)
        if log:
            log.failure = f"the library {args.library} does not exist"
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
        print(f"3D Butler is already running at {url}")
        if not args.no_browser:
            open_browser(url)
        return 0
    if log:
        log.open()
    if state == "other":
        print(f"Port {port} is used by another program. Start with --port <number> to use a different one.",
              file=sys.stderr)
        if log:
            log.failure = f"port {port} is used by another program"
        return 1

    from .web.app import create_app

    app = create_app(config_dir, library_override=args.library, packaged=args.packaged)
    print(f"3D Butler is running at {url}", flush=True)
    if log:  # LCH-09: no terminal, so no Ctrl+C
        where = ' or with "Quit" in its Dock menu' if event_loop_factory(launched=True) else ""
        print(f'Stop it with "Quit 3D Butler" in the web interface{where}.', flush=True)
    else:
        print("Press Ctrl+C to stop.", flush=True)
    if not args.no_browser:
        open_browser(url)
    run_server(app, HOST, port, launched=log is not None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
