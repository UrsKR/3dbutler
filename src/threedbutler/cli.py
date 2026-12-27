"""The `3dbutler` command (SPEC-015; launchers, log file and the Dock on macOS: SPEC-016; the own window:
SPEC-039)."""

import argparse
import errno
import io
import json
import os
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
from . import window as own_window
from .dock import event_loop_factory
from .launchers import LauncherError, Launchers
from .settings import (
    DEFAULT_PORT,
    SettingsError,
    default_cache_dir,
    default_config_dir,
    load_settings,
)
from .system import show_error_dialog

HOST = "127.0.0.1"  # NFR-07: loopback only
LOG_NAME = "3dbutler.log"  # SPEC-016 LCH-09


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="3dbutler", description="Start 3D Butler and open it in its own window.")
    parser.add_argument("--port", type=int, help="port of the local user interface (default: from settings, else 8765)")
    shown = parser.add_mutually_exclusive_group()  # SPEC-039 WIN-07
    shown.add_argument("--browser", action="store_true", help="open the default browser instead of the window")
    shown.add_argument("--no-browser", action="store_true", help="start without opening a browser or a window")
    parser.add_argument("--library", type=Path, help="use this library folder for this run only")
    parser.add_argument("--version", action="version", version=f"3D Butler {__version__}")
    launcher = parser.add_mutually_exclusive_group()  # SPEC-016 LCH-06
    launcher.add_argument("--create-launcher", action="store_true",
                          help="create (or replace) the launcher for this system and exit")
    launcher.add_argument("--remove-launcher", action="store_true", help="remove the launcher and exit")
    parser.add_argument("--launched", action="store_true", help=argparse.SUPPRESS)  # LCH-09: used by launchers
    parser.add_argument("--packaged", action="store_true", help=argparse.SUPPRESS)  # SPEC-038 APP-03
    return parser


def probe_port(host: str, port: int) -> str:
    """'free', '3dbutler' (a 3D Butler is already running there) or 'other' (RUN-05). Raises OSError if the port
    cannot be used for another reason (RUN-10)."""
    try:
        with socket.create_connection((host, port), timeout=0.5):
            pass
    except OSError:
        return "free" if can_listen(host, port) else "other"
    try:
        with urllib.request.urlopen(f"http://{host}:{port}/api/health", timeout=1) as response:
            if json.loads(response.read().decode("utf-8")).get("app") == "3dbutler":
                return "3dbutler"
    except (OSError, ValueError, urllib.error.URLError):
        pass
    return "other"


def can_listen(host: str, port: int) -> bool:
    """RUN-10: False if a program has the port without answering. Raises OSError if it cannot be used at all."""
    with socket.socket() as attempt:
        if os.name != "nt":  # as the server does; on Windows this would take the port from another program
            attempt.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            attempt.bind((host, port))
        except OSError as error:
            if error.errno == errno.EADDRINUSE:
                return False
            raise
    return True


def port_state(port: int) -> tuple[str, str | None]:
    """RUN-05, RUN-10: what probe_port finds, and why 3D Butler cannot start with this port, or None."""
    if not 1 <= port <= 65535:
        return "unusable", f"port {port} cannot be used: a port is a number from 1 to 65535"
    try:
        state = probe_port(HOST, port)
    except OSError as error:
        return "unusable", f"port {port} cannot be used: {error.strerror or error}"
    return state, f"port {port} is used by another program" if state == "other" else None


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


def window_unavailable(reason: str) -> None:
    """WIN-09: said on the terminal, and so in the log file of a launched start (LCH-09)."""
    print(f"The window is not available ({reason}); 3D Butler opens in the browser.", file=sys.stderr, flush=True)


def window_stop_hint(platform: str, launched: bool) -> str:
    """RUN-04 with the window (WIN-04): on macOS closing the window only hides it."""
    how = 'with "Quit" in its Dock menu' if platform == "darwin" else "by closing the window"
    return f'Stop it {how} or with "Quit 3D Butler"' + ("." if launched else ", or press Ctrl+C.")


def run_window(app, host: str, port: int, webview, launched: bool = False, window_class=None) -> None:
    """SPEC-039: the server runs in a thread and is ready before the window shows its first page; the window's
    loop runs on the main thread (ADR-0004). If the window cannot be shown, the browser opens (WIN-09)."""
    url = f"http://{host}:{port}/"
    server = AppServer(app, host, port)
    thread = threading.Thread(target=server.run, name="3dbutler-server")
    thread.start()
    while not server.started and thread.is_alive():
        threading.Event().wait(0.05)
    shown = (window_class or own_window.AppWindow)(webview, url, server.stop, default_cache_dir() / "webview")
    app.state.quit = shown.quit  # WIN-05: "Quit 3D Butler" closes the window too
    app.state.window_front = shown.bring_to_front  # WIN-02
    try:
        shown.run()
    except Exception as error:  # noqa: BLE001 - WIN-09: no window, but 3D Butler keeps running
        app.state.quit, app.state.window_front = server.stop, None
        window_unavailable(str(error) or type(error).__name__)
        open_browser(url)
        thread.join()
        return
    server.stop()  # the window is closed for good: 3D Butler ends (WIN-04, WIN-05)
    thread.join()


def request_front(host: str, port: int) -> bool:
    """WIN-02: asks the running 3D Butler to bring its window to the front; False if it has none."""
    request = urllib.request.Request(f"http://{host}:{port}/api/window/front", data=b"", method="POST")
    try:
        with urllib.request.urlopen(request, timeout=2) as response:
            return bool(json.loads(response.read().decode("utf-8")).get("window"))
    except (OSError, ValueError, urllib.error.URLError):
        return False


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


def refuse(message: str, reason: str, log: LaunchLog | None) -> int:
    """3D Butler does not start: says why, on the terminal and for the dialog of a launched start (LCH-09)."""
    print(message, file=sys.stderr)
    if log:
        log.failure = reason
    return 1


def chosen_port(args, config_dir: Path) -> int:
    """RUN-02: the port of this start, else that of the settings."""
    try:
        port = load_settings(config_dir).port
    except SettingsError as error:  # SET-21
        print(f"Warning: {error} The settings page lets you fix this.", file=sys.stderr)
        port = DEFAULT_PORT
    return port if args.port is None else args.port


def already_running(args, port: int, url: str, log: LaunchLog | None) -> int:
    """RUN-05, WIN-02: shows the 3D Butler that runs already."""
    if args.library:  # RUN-07: the running one shows another library
        return refuse(f"3D Butler is already running at {url}. Quit it first, or start with --port <number> to use "
                      "this library beside it.", "3D Butler is already running with another library", log)
    print(f"3D Butler is already running at {url}")
    if args.browser or (not args.no_browser and not request_front(HOST, port)):
        open_browser(url)
    return 0


def window_for(args):
    """SPEC-039 WIN-07: the window by default; None for the browser, also if there is no window (WIN-09)."""
    if args.browser or args.no_browser:
        return None
    try:
        return own_window.load_webview()
    except own_window.WindowUnavailable as error:
        window_unavailable(str(error))
        return None


def run(app, args, port: int, url: str, launched: bool) -> None:
    """Runs 3D Butler in its window or for the browser until it is stopped, after saying how to stop it (RUN-04)."""
    webview = window_for(args)
    if webview is not None:
        print(window_stop_hint(sys.platform, launched=launched), flush=True)
        run_window(app, HOST, port, webview, launched=launched)
        return
    if launched:  # LCH-09: no terminal, so no Ctrl+C
        where = ' or with "Quit" in its Dock menu' if event_loop_factory(launched=True) else ""
        print(f'Stop it with "Quit 3D Butler" in the web interface{where}.', flush=True)
    else:
        print("Press Ctrl+C to stop.", flush=True)
    if not args.no_browser:
        open_browser(url)
    run_server(app, HOST, port, launched=launched)


def start(args, log: LaunchLog | None = None) -> int:
    """SPEC-015: start 3D Butler, or show the one that runs already; returns the exit code."""
    if args.library and not args.library.is_dir():  # RUN-07: never created
        return refuse(f"The library {args.library} does not exist or is not a folder.",
                      f"the library {args.library} does not exist", log)
    config_dir = default_config_dir()
    port = chosen_port(args, config_dir)
    url = f"http://{HOST}:{port}/"
    state, problem = port_state(port)
    if state == "3dbutler":
        return already_running(args, port, url, log)
    if log:
        log.open()
    if problem:
        return refuse(f"{problem[0].upper()}{problem[1:]}. Start with --port <number> to use a different one.",
                      problem, log)

    from .web.app import create_app

    app = create_app(config_dir, library_override=args.library, packaged=args.packaged)
    print(f"3D Butler is running at {url}", flush=True)
    run(app, args, port, url, launched=log is not None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
