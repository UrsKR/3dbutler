"""Step 8e: the downloadable Windows application (SPEC-038 APP-01 to APP-06, decisions for 8e)."""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent.parent


def windows_job() -> str:
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    match = re.search(r"\n  windows:\n(.*?)(?=\n  \w[\w-]*:\n|\Z)", workflow, re.DOTALL)
    assert match, "the release workflow has a job 'windows'"
    return match.group(1)


def test_installer_for_current_user_only():
    """Decision 8e: no "just me or all users" question, no administrator rights."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    windows = project["tool"]["briefcase"]["app"]["threedbutler-app"]["windows"]
    assert windows["system_installer"] is False


def test_release_workflow_windows_job():
    """APP-01, APP-02, APP-05: built on Windows, checked, attached only for a release."""
    job = windows_job()
    assert "runs-on: windows-latest" in job
    assert "briefcase==0.4.8" in job  # the same pinned version as on macOS (ADR-0003)
    assert "package windows app -p msi --adhoc-sign" in job
    assert "smoke_test_app.py" in job
    assert "build/threedbutler-app/windows/app/src/3D Butler.exe" in job
    assert "--no-browser" in job
    assert "if: github.event_name == 'release'" in job
    assert "gh release upload" in job and "dist/3D-Butler-*.msi" in job
    assert job.index("smoke_test_app.py") < job.index("gh release upload")


def test_readme_windows_download():
    """APP-06: download, install, the system's warning, start and stop."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.split("## Downloading the application (Windows)", 1)[1].split("\n## ", 1)[0]
    assert "3D-Butler-<version>.msi" in section
    assert "Windows protected your PC" in section
    assert "Start menu" in section
    assert "quit icon" in section
