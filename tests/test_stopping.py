"""Stopping 3D Butler (specs/areas/settings.md, LCH-08, LCH-14, RUN-06)."""

import sys
import threading
import time

import pytest
from conftest import client_for, free_port

from threedbutler import cli
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

QUIT_FORM = '<form method="post" action="/quit" class="inline" data-confirm="Quit 3D Butler?" ' \
            'data-confirm-from="/quit/question" data-confirm-action="Quit">'


class FakeLoop:
    """Blocks in run() until stopped, like the macOS event loop; `action` plays the user's Dock choice."""

    def __init__(self, open_page, quit, action):
        self.open_page, self.quit, self.action = open_page, quit, action
        self.stopped = threading.Event()

    def run(self, on_ready):
        on_ready()
        self.action(self)
        assert self.stopped.wait(10), "the event loop was not stopped"

    def stop(self):
        self.stopped.set()


class FakeServer:
    def __init__(self):
        self.stopped = threading.Event()

    def run(self):
        self.stopped.wait(10)

    def stop(self):
        self.stopped.set()


def loop_playing(action, loops):
    def make_loop(open_page, quit):
        loops.append(FakeLoop(open_page, quit, action))
        return loops[-1]
    return make_loop


# --- "Quit 3D Butler" (LCH-08) ------------------------------------------------------------------------------

@pytest.mark.parametrize("path", ["/", "/settings"])
def test_quit_icon_in_top_bar(config_dir, library, path):
    page = client_for(config_dir, library).get(path).text
    bar = page[page.index('<header class="topbar">'):page.index("</header>")]
    assert QUIT_FORM in bar
    assert 'aria-label="Quit 3D Butler" title="Quit 3D Butler"' in bar
    assert bar.index('href="/settings"') < bar.index('action="/quit"')  # next to the settings icon


def test_quit_stops(config_dir, library):
    quits = []
    client = client_for(config_dir, library)
    client.app.state.quit = lambda: quits.append(True)
    response = client.post("/quit")
    assert response.status_code == 200
    assert "3D Butler has stopped. Start it again to continue." in response.text  # without JavaScript (LCH-08)
    assert 'class="topbar"' not in response.text  # its links would no longer work
    assert quits == [True]


# --- pages notice that it has stopped (LCH-14) --------------------------------------------------------------

def test_pages_check_liveness(config_dir, library):
    """LCH-14: every page loads the check and knows the instance that served it."""
    client = client_for(config_dir, library)
    instance = client.get("/api/health").json()["instance"]
    assert len(instance) >= 16
    for path in ("/", "/settings"):
        page = client.get(path).text
        assert f'data-instance="{instance}"' in page
        assert 'data-liveness-interval="5000"' in page
        assert "/static/liveness.js" in page


def test_instance_differs_per_start(config_dir, library):
    """LCH-14: a restarted 3D Butler is told apart from one that was only out of reach."""
    first = client_for(config_dir, library).get("/api/health").json()["instance"]
    second = client_for(config_dir, library).get("/api/health").json()["instance"]
    assert first != second


# --- the server ends in order (RUN-06) ----------------------------------------------------------------------

def test_server_stops_on_request(config_dir, library):
    """RUN-06, AC-SET-24: stop() ends the server after open requests."""
    save_settings(config_dir, Settings(library))
    app = create_app(config_dir, cache_dir=config_dir / "cache")
    server = cli.AppServer(app, "127.0.0.1", free_port())
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    assert app.state.quit == server.stop  # the web interface quits this server
    server.stop()
    thread.join(timeout=10)
    assert not thread.is_alive()


def test_serve_web_quit_ends_loop():
    """LCH-08: when the server stops ("Quit 3D Butler"), the process ends, too."""
    server, loops = FakeServer(), []
    cli.serve(server, "http://127.0.0.1:1/", loop_playing(lambda loop: server.stop(), loops))
    assert loops[0].stopped.is_set()


def test_serve_without_loop():
    """Windows, Linux and a start from the terminal: the server runs alone."""
    server = FakeServer()
    threading.Timer(0.1, server.stop).start()
    cli.serve(server, "http://127.0.0.1:1/", None)
    assert server.stopped.is_set()


# --- the Dock on macOS (LCH-08, WIN-02) ---------------------------------------------------------------------

def test_serve_dock_quit():
    """LCH-08: "Quit" in the Dock menu stops the server, then the event loop."""
    server, loops = FakeServer(), []
    cli.serve(server, "http://127.0.0.1:1/", loop_playing(lambda loop: loop.quit(), loops))
    assert server.stopped.is_set() and loops[0].stopped.is_set()


def test_serve_dock_click_opens_page(monkeypatch):
    """WIN-02: without a window, a click on the Dock icon opens the start page."""
    opened, loops = [], []
    monkeypatch.setattr(cli.webbrowser, "open", opened.append)
    cli.serve(FakeServer(), "http://127.0.0.1:1/",
              loop_playing(lambda loop: (loop.open_page(), loop.quit()), loops))
    assert opened == ["http://127.0.0.1:1/"]


def test_serve_loop_failure_falls_back(capsys):
    server = FakeServer()

    def broken(open_page, quit):
        raise RuntimeError("no Dock here")

    threading.Timer(0.1, server.stop).start()
    cli.serve(server, "http://127.0.0.1:1/", broken)
    assert server.stopped.is_set()
    assert "The Dock integration is not available: no Dock here" in capsys.readouterr().err


@pytest.mark.parametrize("platform,launched,expected", [
    ("darwin", True, True), ("darwin", False, False), ("win32", True, False), ("linux", True, False)])
def test_event_loop_only_for_macos_launcher(platform, launched, expected):
    """The Dock integration on macOS, for a start from the launcher; no tray icon anywhere."""
    from threedbutler.dock import event_loop_factory
    assert (event_loop_factory(platform, launched) is not None) == expected


@pytest.mark.skipif(sys.platform != "darwin", reason="the application delegate exists on macOS only")
def test_mac_delegate():
    """RUN-06, WIN-02: the server starts with the event loop; a request to terminate stops the server
    first; the Dock icon opens the start page."""
    import AppKit

    from threedbutler.dock import _mac_delegate_class

    calls = []
    delegate = _mac_delegate_class().alloc().init()
    delegate.on_ready = lambda: calls.append("ready")
    delegate.on_quit = lambda: calls.append("quit")
    delegate.on_reopen = lambda: calls.append("open")
    delegate.terminating = False
    delegate.applicationDidFinishLaunching_(None)
    assert delegate.applicationShouldTerminate_(None) == AppKit.NSTerminateLater
    assert delegate.terminating
    assert not delegate.applicationShouldHandleReopen_hasVisibleWindows_(None, False)
    assert calls == ["ready", "quit", "open"]
