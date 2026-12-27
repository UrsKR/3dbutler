"""The downloadable applications (specs/areas/distribution.md, APP-01 to APP-05)."""

import runpy
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
from conftest import BASE
from fastapi.testclient import TestClient
from project_files import ROOT, briefcase_app, pyproject

from threedbutler import cli
from threedbutler.launchers import Launchers
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

SMOKE = ROOT / ".github" / "scripts" / "smoke_test_app.py"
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


def page_of(config_dir, tmp_path, packaged):
    library = tmp_path / "library"
    library.mkdir(exist_ok=True)
    save_settings(config_dir, Settings(library))
    app = create_app(config_dir, cache_dir=config_dir / "cache", packaged=packaged,
                     launchers=Launchers(platform="darwin", home=tmp_path / "home", python=Path("/p")))
    return TestClient(app, base_url=BASE).get("/settings").text


def run_smoke(tmp_path, *options, window_after):
    fake = tmp_path / "fake_app.py"
    fake.write_text(FAKE_APP, encoding="utf-8")
    return subprocess.run([sys.executable, str(SMOKE), *options, "--", sys.executable, str(fake), str(window_after)],
                          capture_output=True, text=True, check=False, timeout=120)


# --- started like a launcher (APP-04, LCH-06) ---------------------------------------------------------------

def test_entry_module_starts_as_launched(monkeypatch):
    """APP-04: like a launcher (log file, dialog, Dock); APP-03: as the downloaded application."""
    calls = []
    monkeypatch.setattr(cli, "main", lambda argv: calls.append(argv) or 0)
    monkeypatch.setattr(sys, "argv", ["3D Butler"])
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(str(ROOT / "src" / "threedbutler_app" / "__main__.py"), run_name="__main__")
    assert exit_info.value.code == 0
    assert calls == [["--launched", "--packaged"]]


def test_settings_without_launcher_section(config_dir, tmp_path):
    assert '<section class="launcher"' not in page_of(config_dir, tmp_path, packaged=True)
    assert '<section class="launcher"' in page_of(config_dir, tmp_path, packaged=False)


def test_packaged_refuses_launcher_route(config_dir, tmp_path):
    library = tmp_path / "library"
    library.mkdir()
    save_settings(config_dir, Settings(library))
    app = create_app(config_dir, cache_dir=config_dir / "cache", packaged=True,
                     launchers=Launchers(platform="darwin", home=tmp_path / "home", python=Path("/p")))
    response = TestClient(app, base_url=BASE).post("/settings/launcher", data={"action": "create"})
    assert response.status_code == 404
    assert not (tmp_path / "home" / "Applications").exists()


def test_packaged_option(monkeypatch, tmp_path):
    """--packaged is hidden and reaches the web application."""
    apps = []
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.setattr(cli, "run_server", lambda app, host, port, **kwargs: apps.append(app))
    monkeypatch.setattr(cli, "open_browser", lambda url: None)
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "free")
    assert cli.main(["--packaged", "--no-browser"]) == 0
    assert apps[0].state.packaged is True
    assert "--packaged" not in cli.build_parser().format_help()


# --- how it is built (APP-01, APP-03) -----------------------------------------------------------------------

def test_briefcase_configuration():
    project = pyproject()
    briefcase = project["tool"]["briefcase"]
    app = briefcase["app"]["threedbutler-app"]
    assert briefcase["bundle"] == "io.github.urskr"
    assert app["formal_name"] == "3D Butler"
    assert app["sources"] == ["src/threedbutler_app"]
    # 3D Butler and its dependencies, from this repository. With a path separator, so that Briefcase
    # recognises a local path and writes it as an absolute one (the Flatpak build moves the
    # requirements file; a plain "." failed there).
    assert app["requires"] == ["./"]
    icon = ROOT / app["icon"]
    assert icon.with_suffix(".icns").is_file() and icon.with_suffix(".ico").is_file()
    assert project["project"]["license"] == "GPL-3.0-or-later"


def test_application_name():

    assert briefcase_app()["formal_name"] == "3D Butler"


def test_installer_for_current_user_only():
    """APP-03: no "just me or all users" question, no administrator rights."""
    windows = briefcase_app()["windows"]
    assert windows["system_installer"] is False


# --- the check of a built application (APP-05) --------------------------------------------------------------

def test_smoke_test_script(tmp_path):
    """APP-05: starts a 3D Butler, waits for the health check, quits it in the web interface."""
    result = subprocess.run([sys.executable, str(ROOT / ".github" / "scripts" / "smoke_test_app.py"), "--",
                             sys.executable, "-m", "threedbutler", "--no-browser"],
                            capture_output=True, text=True, check=False, timeout=180)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "3D Butler answered" in result.stdout and "3D Butler stopped" in result.stdout


def test_smoke_test_script_fails_for_broken_app(tmp_path):
    result = subprocess.run([sys.executable, str(ROOT / ".github" / "scripts" / "smoke_test_app.py"),
                             "--timeout", "5", "--", sys.executable, "-c", "raise SystemExit(3)"],
                            capture_output=True, text=True, check=False, timeout=120)
    assert result.returncode != 0
    assert "did not answer" in result.stdout + result.stderr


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
