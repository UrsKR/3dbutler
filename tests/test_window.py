"""The window of 3D Butler (specs/areas/settings.md, WIN-01 to WIN-09). pywebview is replaced by a fake."""

import inspect
import re
import threading
from pathlib import Path
from typing import ClassVar

import pytest
from conftest import BASE, make_model
from fastapi.testclient import TestClient
from project_files import ROOT
from window_fakes import FakeWebview

from threedbutler import cli, window
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

URL = "http://127.0.0.1:8765/"


def app_window(webview=None, platform="darwin", **kwargs):
    stopped, opened, delegates = [], [], []
    created = window.AppWindow(webview or FakeWebview(), URL, lambda: stopped.append(True), Path("/cache/webview"),
                               platform=platform, open_url=opened.append, mac_delegate=delegates.append, **kwargs)
    return created, stopped, opened, delegates


@pytest.fixture
def window_client(config_dir, library):
    save_settings(config_dir, Settings(library))
    application = create_app(config_dir, cache_dir=config_dir / "cache")
    return application, TestClient(application, base_url=BASE)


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


# --- what the window is told (WIN-01, WIN-03, WIN-06) -------------------------------------------------------

def test_one_window_titled_3d_butler_with_icon():
    """WIN-01, AC-SET-13."""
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
    """WIN-01, COL-05: private mode off, storage in 3D Butler's cache folder (ADR-0004)."""
    webview = FakeWebview()
    created, *_ = app_window(webview)
    created.run()
    (options,) = webview.started
    assert options["private_mode"] is False
    assert options["storage_path"] == str(Path("/cache/webview"))


def test_external_links_open_in_the_browser():
    """AC-SET-21, WIN-03: links with target="_blank" go to the default browser (pywebview's setting, kept on)."""
    webview = FakeWebview()
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False
    app_window(webview)[0].run()
    assert webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] is True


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


# --- closing and quitting (WIN-04, LCH-08, RUN-06) ----------------------------------------------------------

@pytest.mark.parametrize("platform", ["win32", "linux"])
def test_closing_quits_on_windows_and_linux(platform):
    """WIN-04, AC-SET-22 (Q-176)."""
    webview = FakeWebview()
    created, stopped, *_ = app_window(webview, platform)
    created.run()
    assert webview.windows[0].close_by_user() is True
    assert stopped == [True]


def test_closing_hides_on_macos():
    """WIN-04, AC-SET-22 (Q-176): the window hides; 3D Butler keeps running with its Dock icon."""
    webview = FakeWebview()
    created, stopped, *_ = app_window(webview, "darwin")
    created.run()
    shown = webview.windows[0]
    assert shown.close_by_user() is False
    assert shown.calls == ["hide"] and stopped == []


def test_quit_stops_server_and_closes_window():
    """LCH-08, AC-SET-23; also "Quit" from the Dock (WIN-04): the window really closes then."""
    webview = FakeWebview()
    created, stopped, *_ = app_window(webview, "darwin")
    created.run()
    created.quit()
    shown = webview.windows[0]
    assert stopped == [True] and "destroy" in shown.calls
    assert shown.close_by_user() is True  # no hiding once quitting


def test_ctrl_c_stops_the_server():
    """RUN-06: Ctrl+C in the terminal ends the window's loop; the server stops in order."""
    created, stopped, *_ = app_window(FakeWebview(fail=KeyboardInterrupt()))
    created.run()
    assert stopped == [True]


# --- bringing it to the front (WIN-02) ----------------------------------------------------------------------

def test_bring_to_front():
    """WIN-02, AC-SET-14: restored if minimised, then to the front."""
    webview = FakeWebview()
    created, *_ = app_window(webview)
    created.run()
    created.bring_to_front()
    assert webview.windows[0].calls == ["restore", "show"]


def test_bring_to_front_before_the_window_exists_does_nothing():
    created, *_ = app_window()
    created.bring_to_front()  # no error


def test_no_window_before_the_first_page_has_loaded():
    webview = FakeWebview(load=False)
    created, *_ = app_window(webview, platform="win32")
    created.run()
    assert created.bring_to_front() is False
    assert webview.windows[0].calls == []


def test_window_after_the_first_page_has_loaded():
    webview = FakeWebview(load=False)
    created, *_ = app_window(webview, platform="win32")
    created.run()
    webview.windows[0].load_page()
    assert created.bring_to_front() is True
    assert webview.windows[0].calls == ["restore", "show"]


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


def test_front_endpoint_without_window(window_client):
    _, http_client = window_client
    assert http_client.post("/api/window/front").json() == {"window": False}


def test_front_endpoint_with_window(window_client):
    application, http_client = window_client
    fronts = []
    application.state.window_front = lambda: fronts.append(True) or True
    assert http_client.post("/api/window/front").json() == {"window": True}
    assert fronts == [True]


# --- the window with the server (LCH-08, WIN-02, WIN-09) ----------------------------------------------------

def test_run_window_wires_quit_and_front(app, monkeypatch):
    """LCH-08: "Quit 3D Butler" closes the window; WIN-02: the server can bring the window to front."""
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


def test_front_endpoint_reports_what_the_window_answers(app):
    from fastapi.testclient import TestClient

    client = TestClient(app, base_url="http://127.0.0.1:8765")
    app.state.window_front = lambda: False  # the web view has not loaded a page (yet)
    assert client.post("/api/window/front").json() == {"window": False}
    app.state.window_front = lambda: True
    assert client.post("/api/window/front").json() == {"window": True}


def test_run_window_reports_no_window_until_loaded(app):
    seen = []

    def on_start(webview):
        seen.append(app.state.window_front())
        webview.windows[0].load_page()
        seen.append(app.state.window_front())
        app.state.quit()

    cli.run_window(app, "127.0.0.1", 8765, FakeWebview(on_start=on_start, load=False),
                   window_class=fake_delegate_window)
    assert seen == [False, True]
    assert FakeServer.instances[0].stopped.is_set()


# --- the pages in the window (WIN-03, WIN-06) ---------------------------------------------------------------

def test_open_in_browser_icon(window_client):
    """WIN-06, Q-214: a link to the current page that opens in the default browser, hidden until the page
    finds itself in the window (window-only.js)."""
    _, http_client = window_client
    page = http_client.get("/settings").text
    assert ('<a class="icon-link open-in-browser" href="http://127.0.0.1:8765/settings" target="_blank" '
            'hidden aria-label="Open in browser" title="Open in browser">') in page
    assert "window-only.js" in page
    script = (ROOT / "src" / "threedbutler" / "web" / "static" / "window-only.js").read_text(encoding="utf-8")
    assert "window.pywebview" in script and "pywebviewready" in script


def test_external_links_have_target_blank(window_client, library):
    """WIN-03: every link to another site opens outside the window (pywebview opens target="_blank" there)."""
    _, http_client = window_client
    make_model(library, "Home/Shelf", id="0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71",
               source_urls=["https://example.com/model"], license="CC BY 4.0")
    page = http_client.get("/models/0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71").text
    external = re.findall(r'<a [^>]*href="https?://(?!127\.0\.0\.1)[^"]*"[^>]*>', page)
    assert external, "the page should have external links"
    assert all('target="_blank"' in link for link in external), external


# --- pywebview itself (WIN-09) ------------------------------------------------------------------------------

def test_missing_pywebview_is_reported():
    def failing(name):
        raise ImportError("No module named 'webview'")

    with pytest.raises(window.WindowUnavailable, match="No module named 'webview'"):
        window.import_webview(importer=failing)


def test_fake_matches_pywebview():
    """The fake offers what the code uses of pywebview, where pywebview has it (found in the first real run)."""
    webview = pytest.importorskip("webview")
    menus = pytest.importorskip("webview.menu")
    for name in ("create_window", "start", "settings"):
        assert hasattr(webview, name)
    assert hasattr(menus, "Menu") and hasattr(menus, "MenuAction")
    assert "OPEN_EXTERNAL_LINKS_IN_BROWSER" in webview.settings


def test_pywebview_has_the_loaded_event():
    """The fake's `loaded` event mirrors pywebview's (ADR-0004)."""
    pytest.importorskip("webview")
    from webview.window import Window

    assert "self.events.loaded = Event(" in inspect.getsource(Window.__init__)
