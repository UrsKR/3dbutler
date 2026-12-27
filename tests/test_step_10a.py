"""Step 10a: the own window on macOS, and what all systems share (SPEC-039 WIN-01 to WIN-07, WIN-09, WIN-10;
AC-1 to AC-7, AC-9; SPEC-015 RUN-01, RUN-03, RUN-05 and SPEC-016 LCH-10 as changed 2026-12-20).

pywebview is replaced by a fake throughout (WIN-10); the window itself is checked by hand (SPEC-039, Tests).
"""

import http.server
import json
import sys
import threading
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import ClassVar

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler import cli, window
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

ROOT = Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8765"
URL = "http://127.0.0.1:8765/"


# --- a fake pywebview ----------------------------------------------------------------------------------

class FakeEvent:
    def __init__(self):
        self.handlers = []

    def __iadd__(self, handler):
        self.handlers.append(handler)
        return self


class FakeWindow:
    def __init__(self, title, url, **options):
        self.title, self.url, self.options = title, url, options
        self.events = type("Events", (), {})()
        self.events.closing = FakeEvent()
        self.events.loaded = FakeEvent()
        self.calls = []
        self.current_url = url

    def hide(self):
        self.calls.append("hide")

    def show(self):
        self.calls.append("show")

    def restore(self):
        self.calls.append("restore")

    def destroy(self):
        self.calls.append("destroy")

    def get_current_url(self):
        return self.current_url

    def load_page(self):
        """What pywebview does when the page has loaded (SPEC-039 decisions for 10b)."""
        for handler in self.events.loaded.handlers:
            handler()

    def close_by_user(self) -> bool:
        """What pywebview does when the user closes the window: ask the closing handlers."""
        return all(handler() is not False for handler in self.events.closing.handlers)


class FakeWebview:
    def __init__(self, on_start=None, fail=None, load=True):
        self.windows, self.started, self.on_start, self.fail = [], [], on_start, fail
        self.load = load  # False: the web view never loads the page
        self.settings = {"OPEN_EXTERNAL_LINKS_IN_BROWSER": True}

    def create_window(self, title, url, **options):
        created = FakeWindow(title, url, **options)
        self.windows.append(created)
        return created

    def start(self, *args, **options):
        if self.fail:
            raise self.fail
        self.started.append(options)
        if self.load:
            for shown in self.windows:
                shown.load_page()
        if self.on_start:
            self.on_start(self)

    class menu:  # mirrors pywebview: Menu and MenuAction are in webview.menu
        class Menu:
            def __init__(self, title, items):
                self.title, self.items = title, items

        class MenuAction:
            def __init__(self, title, function):
                self.title, self.function = title, function


def app_window(webview=None, platform="darwin", **kwargs):
    stopped, opened, delegates = [], [], []
    created = window.AppWindow(webview or FakeWebview(), URL, lambda: stopped.append(True), Path("/cache/webview"),
                               platform=platform, open_url=opened.append, mac_delegate=delegates.append, **kwargs)
    return created, stopped, opened, delegates


# --- the window (WIN-01, WIN-04 to WIN-06, WIN-10) ------------------------------------------------------

def test_one_window_titled_3d_butler_with_icon():
    """WIN-01, AC-1."""
    webview = FakeWebview()
    created, *_ = app_window(webview)
    created.run()
    (shown,) = webview.windows
    assert (shown.title, shown.url) == ("3D Butler", URL)
    (options,) = webview.started
    assert options["icon"].endswith("3dbutler.icns") and Path(options["icon"]).is_file()


@pytest.mark.parametrize(("platform", "suffix"), [("darwin", ".icns"), ("win32", ".ico"), ("linux", ".png")])
def test_icon_per_system(platform, suffix):
    icon = window.icon_path(platform)
    assert icon.suffix == suffix and icon.is_file()


def test_storage_kept_between_starts():
    """WIN-08, SPEC-044 COL-05: private mode off, storage in 3D Butler's cache folder (ADR-0004)."""
    webview = FakeWebview()
    created, *_ = app_window(webview)
    created.run()
    (options,) = webview.started
    assert options["private_mode"] is False
    assert options["storage_path"] == str(Path("/cache/webview"))


def test_external_links_open_in_the_browser():
    """WIN-03: links with target="_blank" go to the default browser (pywebview's setting, kept on)."""
    webview = FakeWebview()
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False
    app_window(webview)[0].run()
    assert webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] is True


@pytest.mark.parametrize("platform", ["win32", "linux"])
def test_closing_quits_on_windows_and_linux(platform):
    """WIN-04, AC-4 (Q-176)."""
    webview = FakeWebview()
    created, stopped, *_ = app_window(webview, platform)
    created.run()
    assert webview.windows[0].close_by_user() is True
    assert stopped == [True]


def test_closing_hides_on_macos():
    """WIN-04, AC-4 (Q-176): the window hides; 3D Butler keeps running with its Dock icon."""
    webview = FakeWebview()
    created, stopped, *_ = app_window(webview, "darwin")
    created.run()
    shown = webview.windows[0]
    assert shown.close_by_user() is False
    assert shown.calls == ["hide"] and stopped == []


def test_quit_stops_server_and_closes_window():
    """WIN-05, AC-5; also "Quit" from the Dock (WIN-04): the window really closes then."""
    webview = FakeWebview()
    created, stopped, *_ = app_window(webview, "darwin")
    created.run()
    created.quit()
    shown = webview.windows[0]
    assert stopped == [True] and "destroy" in shown.calls
    assert shown.close_by_user() is True  # no hiding once quitting


def test_bring_to_front():
    """WIN-02, AC-2: restored if minimised, then to the front."""
    webview = FakeWebview()
    created, *_ = app_window(webview)
    created.run()
    created.bring_to_front()
    assert webview.windows[0].calls == ["restore", "show"]


def test_bring_to_front_before_the_window_exists_does_nothing():
    created, *_ = app_window()
    created.bring_to_front()  # no error


def test_open_in_browser_from_the_menu():
    """WIN-06, Q-214: the macOS application menu has "Open in browser", which opens the current page."""
    webview = FakeWebview()
    created, _, opened, _ = app_window(webview, "darwin")
    created.run()
    (menu,) = webview.started[0]["menu"]
    assert menu.title == "__app__"
    (action,) = menu.items
    assert action.title == "Open in browser"
    webview.windows[0].current_url = "http://127.0.0.1:8765/models/abc"
    action.function()
    assert opened == ["http://127.0.0.1:8765/models/abc"]


@pytest.mark.parametrize("platform", ["win32", "linux"])
def test_no_application_menu_elsewhere(platform):
    webview = FakeWebview()
    app_window(webview, platform)[0].run()
    assert webview.started[0]["menu"] == []


def test_mac_dock_delegate_installed_on_macos_only():
    """WIN-02, WIN-04 (ADR-0004): the Dock click and "Quit" go through 3D Butler's delegate."""
    created, _, _, delegates = app_window(platform="darwin")
    created.run()
    assert delegates == [created]
    created, _, _, delegates = app_window(platform="win32")
    created.run()
    assert delegates == []


def test_missing_dock_delegate_does_not_stop_the_window(capsys):
    """WIN-09 in small: without the Dock click the window still shows."""
    def failing(shown):
        raise ImportError("no Cocoa")

    webview = FakeWebview()
    window.AppWindow(webview, URL, lambda: None, Path("/c"), platform="darwin", mac_delegate=failing).run()
    assert len(webview.started) == 1
    assert "The Dock click is not available: no Cocoa" in capsys.readouterr().err


def test_ctrl_c_stops_the_server():
    """RUN-06: Ctrl+C in the terminal ends the window's loop; the server stops in order."""
    created, stopped, *_ = app_window(FakeWebview(fail=KeyboardInterrupt()))
    created.run()
    assert stopped == [True]


# --- loading pywebview (WIN-09) ---------------------------------------------------------------------------

def test_missing_pywebview_is_reported():
    def failing(name):
        raise ImportError("No module named 'webview'")

    with pytest.raises(window.WindowUnavailable, match="No module named 'webview'"):
        window.import_webview(importer=failing)


# --- the command (WIN-07, WIN-09, RUN-01, RUN-03, RUN-05) ---------------------------------------------------

@pytest.fixture
def calls(monkeypatch):
    recorded = {"server": [], "browser": [], "window": [], "front": []}
    monkeypatch.setattr(cli, "run_server", lambda app, host, port, **kwargs: recorded["server"].append(port))
    monkeypatch.setattr(cli, "open_browser", lambda url: recorded["browser"].append(url))
    monkeypatch.setattr(cli, "run_window", lambda app, host, port, webview, **kwargs: recorded["window"].append(port))
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "free")
    monkeypatch.setattr(window, "load_webview", lambda: FakeWebview())
    return recorded


def test_window_by_default(calls, capsys):
    """WIN-07, RUN-01, AC-1."""
    assert cli.main([]) == 0
    assert calls["window"] == [8765] and calls["browser"] == [] and calls["server"] == []
    out = capsys.readouterr().out
    assert "http://127.0.0.1:8765/" in out
    assert cli.window_stop_hint(sys.platform, launched=False) in out


def test_stop_hint_per_system():
    """RUN-04 with the window: closing quits on Windows and Linux; on macOS "Quit" in the Dock (WIN-04)."""
    assert cli.window_stop_hint("win32", launched=False) == (
        'Stop it by closing the window or with "Quit 3D Butler", or press Ctrl+C.')
    assert cli.window_stop_hint("darwin", launched=True) == 'Stop it with "Quit" in its Dock menu or with "Quit 3D Butler".'


def test_browser_option(calls):
    """WIN-07, AC-7."""
    assert cli.main(["--browser"]) == 0
    assert calls["browser"] == [URL] and calls["server"] == [8765] and calls["window"] == []


def test_no_browser_starts_the_server_only(calls):
    """WIN-07, RUN-03, AC-7."""
    assert cli.main(["--no-browser"]) == 0
    assert calls["server"] == [8765] and calls["browser"] == [] and calls["window"] == []


def test_options_exclude_each_other(calls, capsys):
    with pytest.raises(SystemExit):
        cli.main(["--browser", "--no-browser"])


def test_fall_back_to_the_browser(calls, monkeypatch, capsys):
    """WIN-09, AC-9: the reason is printed (and so in the log file of a launched start)."""
    def unavailable():
        raise window.WindowUnavailable("no web view")

    monkeypatch.setattr(window, "load_webview", unavailable)
    assert cli.main([]) == 0
    assert calls["browser"] == [URL] and calls["server"] == [8765] and calls["window"] == []
    assert "The window is not available (no web view); 3D Butler opens in the browser." in capsys.readouterr().err


def test_running_instance_brings_its_window_to_front(calls, monkeypatch, capsys):
    """WIN-02, RUN-05, LCH-10, AC-2."""
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "3dbutler")
    monkeypatch.setattr(cli, "request_front", lambda host, port: calls["front"].append(port) or True)
    assert cli.main([]) == 0
    assert calls["front"] == [8765] and calls["browser"] == [] and calls["server"] == []


def test_running_instance_without_window_opens_browser(calls, monkeypatch):
    """RUN-05: an instance started with --browser or --no-browser has no window."""
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "3dbutler")
    monkeypatch.setattr(cli, "request_front", lambda host, port: False)
    cli.main([])
    assert calls["browser"] == [URL]


def test_running_instance_with_browser_option(calls, monkeypatch):
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "3dbutler")
    monkeypatch.setattr(cli, "request_front", lambda host, port: pytest.fail("not asked"))
    cli.main(["--browser"])
    assert calls["browser"] == [URL]


def test_request_front_reads_the_answer():
    """WIN-02: the second start asks the running instance over 127.0.0.1."""
    answers = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            answers.append(self.path)
            body = json.dumps({"window": True}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.handle_request, daemon=True).start()
    assert cli.request_front("127.0.0.1", server.server_address[1]) is True
    assert answers == ["/api/window/front"]
    server.server_close()


def test_request_front_without_answer_is_false():
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    assert cli.request_front("127.0.0.1", port) is False


# --- running the window with the server (WIN-02, WIN-05, WIN-09) --------------------------------------------

class FakeServer:
    instances: ClassVar[list] = []

    def __init__(self, app, host, port):
        self.app, self.stopped = app, threading.Event()
        app.state.quit = self.stop
        FakeServer.instances.append(self)

    @property
    def started(self):
        return True

    def run(self):
        self.stopped.wait(5)

    def stop(self):
        self.stopped.set()


def fake_delegate_window(*args, **kwargs):
    return window.AppWindow(*args, mac_delegate=lambda shown: None, **kwargs)


@pytest.fixture
def app(config_dir, library, monkeypatch):
    save_settings(config_dir, Settings(library))
    monkeypatch.setattr(cli, "AppServer", FakeServer)
    FakeServer.instances.clear()
    return create_app(config_dir, cache_dir=config_dir / "cache")


def test_run_window_wires_quit_and_front(app, monkeypatch):
    """WIN-05: "Quit 3D Butler" closes the window; WIN-02: the server can bring the window to front."""
    seen = {}

    def on_start(webview):
        seen["quit"], seen["front"] = app.state.quit, app.state.window_front
        app.state.window_front()
        app.state.quit()

    webview = FakeWebview(on_start=on_start)
    cli.run_window(app, "127.0.0.1", 8765, webview, window_class=fake_delegate_window)
    shown = webview.windows[0]
    assert shown.calls[:2] == ["restore", "show"] and "destroy" in shown.calls
    assert FakeServer.instances[0].stopped.is_set()


def test_run_window_falls_back_when_the_window_fails(app, monkeypatch, capsys):
    """WIN-09: the server keeps running and the browser opens."""
    opened = []
    monkeypatch.setattr(cli, "open_browser", lambda url: opened.append(url) or FakeServer.instances[0].stop())
    cli.run_window(app, "127.0.0.1", 8765, FakeWebview(fail=RuntimeError("no GUI backend")),
                   window_class=fake_delegate_window)
    assert opened == [URL]
    assert app.state.window_front is None
    assert "The window is not available (no GUI backend); 3D Butler opens in the browser." in capsys.readouterr().err


# --- the web part (WIN-02, WIN-03, WIN-06) -------------------------------------------------------------------

@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library))
    application = create_app(config_dir, cache_dir=config_dir / "cache")
    return application, TestClient(application, base_url=BASE)


def test_front_endpoint_without_window(client):
    _, http_client = client
    assert http_client.post("/api/window/front").json() == {"window": False}


def test_front_endpoint_with_window(client):
    application, http_client = client
    fronts = []
    application.state.window_front = lambda: fronts.append(True) or True
    assert http_client.post("/api/window/front").json() == {"window": True}
    assert fronts == [True]


def test_open_in_browser_icon(client):
    """WIN-06, Q-214: a link to the current page that opens in the default browser, hidden until the page
    finds itself in the window (window-only.js)."""
    _, http_client = client
    page = http_client.get("/settings").text
    assert ('<a class="icon-link open-in-browser" href="http://127.0.0.1:8765/settings" target="_blank" '
            'hidden aria-label="Open in browser" title="Open in browser">') in page
    assert "window-only.js" in page
    script = (ROOT / "src" / "threedbutler" / "web" / "static" / "window-only.js").read_text(encoding="utf-8")
    assert "window.pywebview" in script and "pywebviewready" in script


def test_external_links_have_target_blank(client, library):
    """WIN-03: every link to another site opens outside the window (pywebview opens target="_blank" there)."""
    _, http_client = client
    make_model(library, "Home/Shelf", id="0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71",
               source_urls=["https://example.com/model"], license="CC BY 4.0")
    page = http_client.get("/models/0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71").text
    import re
    external = re.findall(r'<a [^>]*href="https?://(?!127\.0\.0\.1)[^"]*"[^>]*>', page)
    assert external, "the page should have external links"
    assert all('target="_blank"' in link for link in external), external


# --- records ------------------------------------------------------------------------------------------------

def test_fake_matches_pywebview():
    """The fake offers what the code uses of pywebview, where pywebview has it (found in the first real run)."""
    webview = pytest.importorskip("webview")
    menus = pytest.importorskip("webview.menu")
    for name in ("create_window", "start", "settings"):
        assert hasattr(webview, name)
    assert hasattr(menus, "Menu") and hasattr(menus, "MenuAction")
    assert "OPEN_EXTERNAL_LINKS_IN_BROWSER" in webview.settings


def test_pywebview_is_a_dependency():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert any(d.startswith("pywebview") for d in project["project"]["dependencies"])


def test_release_builds_the_locked_proxy_tools_wheel():
    """ADR-0004: Briefcase installs wheels only; the release workflow builds proxy_tools at the locked version."""
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    (locked,) = [p["version"] for p in lock["package"] if p["name"] == "proxy-tools"]
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert workflow.count(f'"proxy_tools=={locked}" -w build/wheels') == 3  # macOS, Windows, Linux
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    app = project["tool"]["briefcase"]["app"]["threedbutler-app"]
    assert app["requirement_installer_args"] [:2] == ["--find-links", "build/wheels"]


def test_adr_records_the_decision():
    adr = (ROOT / "docs" / "adr" / "ADR-0004-own-window.md").read_text(encoding="utf-8")
    assert "pywebview" in adr and "SPEC-039" in adr


def test_version_and_release_notes():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    version = tuple(int(part) for part in project["project"]["version"].split("."))
    assert version >= (0, 10, 0)
    metainfo = ROOT / "src" / "threedbutler" / "io.github.urskr.threedbutler-app.metainfo.xml"
    releases = [release.get("version") for release in ET.parse(metainfo).getroot().iter("release")]
    assert "0.10.0" in releases
