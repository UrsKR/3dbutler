"""Step 10b: the own window in the Windows application (SPEC-039 decisions for 10b; WIN-02, WIN-11; Q-217 to
Q-219).

pywebview is replaced by the fake of step 10a (WIN-10); the window in the built application is checked by the
release workflow's start check on the build machine (Q-217).
"""

import inspect
import re
import subprocess
import sys
import textwrap
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from test_step_10a import FakeServer, FakeWebview, app_window, fake_delegate_window

from threedbutler import cli

ROOT = Path(__file__).resolve().parent.parent
SMOKE = ROOT / ".github" / "scripts" / "smoke_test_app.py"


# --- WIN-02: a window counts once it has loaded its first page -------------------------------------------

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


def test_pywebview_has_the_loaded_event():
    """The fake's `loaded` event mirrors pywebview's (ADR-0004)."""
    pytest.importorskip("webview")
    from webview.window import Window

    assert "self.events.loaded = Event(" in inspect.getsource(Window.__init__)


@pytest.fixture
def app(tmp_path):
    from threedbutler.settings import Settings, save_settings
    from threedbutler.web.app import create_app

    FakeServer.instances.clear()
    (tmp_path / "library").mkdir()
    save_settings(tmp_path / "config", Settings(tmp_path / "library"))
    return create_app(tmp_path / "config", cache_dir=tmp_path / "cache")


@pytest.fixture(autouse=True)
def fake_server(monkeypatch):
    monkeypatch.setattr(cli, "AppServer", FakeServer)
    FakeServer.instances.clear()


# --- the start check with a window (APP-05, Q-217) ---------------------------------------------------------

FAKE_APP = textwrap.dedent('''
    """Stands in for a built 3D Butler: health, the window answer, quit."""
    import json, os, sys, threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    port = json.load(open(os.path.join(os.environ["THREEDBUTLER_CONFIG_DIR"], "settings.json")))["port"]
    window_after = int(sys.argv[1])  # the window counts from this request on; -1: never
    asked = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def answer(self, body):
            data = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self.answer({"app": "3dbutler", "version": "0"} if self.path == "/api/health" else {})

        def do_POST(self):
            if self.path == "/api/window/front":
                asked.append(True)
                self.answer({"window": window_after >= 0 and len(asked) > window_after})
            elif self.path == "/quit":
                self.answer({})
                threading.Thread(target=server.shutdown).start()

    server = HTTPServer(("127.0.0.1", port), Handler)
    server.serve_forever()
''')


def run_smoke(tmp_path, *options, window_after):
    fake = tmp_path / "fake_app.py"
    fake.write_text(FAKE_APP, encoding="utf-8")
    return subprocess.run([sys.executable, str(SMOKE), *options, "--", sys.executable, str(fake), str(window_after)],
                          capture_output=True, text=True, check=False, timeout=120)


def test_start_check_with_window_waits_for_the_window(tmp_path):
    result = run_smoke(tmp_path, "--window", window_after=2)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "3D Butler showed its window" in result.stdout
    assert "3D Butler stopped" in result.stdout


def test_start_check_with_window_fails_without_one(tmp_path):
    # only the wait for the window is short: a slow build machine may need long for the first answer
    result = run_smoke(tmp_path, "--window", "--window-timeout", "3", window_after=-1)
    assert result.returncode != 0
    assert "did not show its window" in result.stdout


def test_start_check_without_window_option_does_not_ask(tmp_path):
    result = run_smoke(tmp_path, window_after=-1)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "window" not in result.stdout


# --- the release workflow, README, version ----------------------------------------------------------------

def windows_job() -> str:
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    match = re.search(r"\n  windows:\n(.*?)(?=\n  \w[\w-]*:\n|\Z)", workflow, re.DOTALL)
    assert match
    return match.group(1)


def test_release_checks_the_window_on_windows():
    """WIN-11, Q-217: the built application shows its window before the installer is attached."""
    job = windows_job()
    (line,) = [entry for entry in job.splitlines() if "smoke_test_app.py --window" in entry]
    following = job[job.index(line):].split("\n      - ", 1)[0]
    assert '"build/threedbutler-app/windows/app/src/3D Butler.exe"' in following
    assert "--no-browser" not in following
    assert job.index("smoke_test_app.py --window") < job.index("gh release upload")


def test_readme_windows_window():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.split("## Downloading the application (Windows)", 1)[1].split("\n## ", 1)[0]
    assert "its own window" in section
    assert "Closing the window stops 3D Butler" in section
    assert "WebView2" in section
    assert "Open in browser" in section


def test_version_and_release_notes():
    """Q-219: a new version, because the answer to a second start changed."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert tuple(int(part) for part in project["project"]["version"].split(".")) >= (0, 10, 1)
    metainfo = ROOT / "src" / "threedbutler_app" / "io.github.urskr.threedbutler-app.metainfo.xml"
    assert "0.10.1" in [release.get("version") for release in ET.parse(metainfo).getroot().iter("release")]

