"""Step 8d: the downloadable macOS application (SPEC-038 APP-01 to APP-05, ADR-0003)."""

import runpy
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from threedbutler import cli
from threedbutler.launchers import Launchers
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

ROOT = Path(__file__).parent.parent
BASE = "http://127.0.0.1:8765"


# --- the application's entry module (APP-03, APP-04) -------------------------------------------------

def test_entry_module_starts_as_launched(monkeypatch):
    """APP-04: like a launcher (log file, dialog, Dock); APP-03: as the downloaded application."""
    calls = []
    monkeypatch.setattr(cli, "main", lambda argv: calls.append(argv) or 0)
    monkeypatch.setattr(sys, "argv", ["3D Butler"])
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(str(ROOT / "src" / "threedbutler_app" / "__main__.py"), run_name="__main__")
    assert exit_info.value.code == 0
    assert calls == [["--launched", "--packaged"]]


def test_entry_module_not_in_package():
    """The module belongs to the application only, not to the package installed with uv."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert project["tool"]["hatch"]["build"]["targets"]["wheel"]["packages"] == ["src/threedbutler"]


# --- --packaged hides the launcher section (APP-03) ----------------------------------------------------

def page_of(config_dir, tmp_path, packaged):
    library = tmp_path / "library"
    library.mkdir(exist_ok=True)
    save_settings(config_dir, Settings(library))
    app = create_app(config_dir, cache_dir=config_dir / "cache", packaged=packaged,
                     launchers=Launchers(platform="darwin", home=tmp_path / "home", python=Path("/p")))
    return TestClient(app, base_url=BASE).get("/settings").text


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


# --- the Briefcase configuration (ADR-0003) ----------------------------------------------------------

def test_briefcase_configuration():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    briefcase = project["tool"]["briefcase"]
    app = briefcase["app"]["threedbutler-app"]
    assert briefcase["bundle"] == "io.github.urskr"
    assert app["formal_name"] == "3D Butler"
    assert app["sources"] == ["src/threedbutler_app"]
    # 3D Butler and its dependencies, from this repository. With a path separator, so that Briefcase
    # recognises a local path and writes it as an absolute one (the Flatpak build moves the
    # requirements file; a plain "." failed there in 8f).
    assert app["requires"] == ["./"]
    icon = ROOT / app["icon"]
    assert icon.with_suffix(".icns").is_file() and icon.with_suffix(".ico").is_file()
    assert project["project"]["license"] == "GPL-3.0-or-later"


# --- the start check of a built application (APP-05) --------------------------------------------------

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


# --- the release workflow (APP-01, APP-02, APP-05) ----------------------------------------------------

def test_release_workflow():
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "release:\n    types: [published]" in workflow  # only for releases (APP-02)
    assert "macos-latest" in workflow
    assert "briefcase==0.4.8" in workflow  # pinned (ADR-0003)
    assert "package macOS app -p dmg --adhoc-sign" in workflow
    assert "smoke_test_app.py" in workflow  # APP-05 before attaching
    assert "gh release upload" in workflow
    assert workflow.index("smoke_test_app.py") < workflow.index("gh release upload")
