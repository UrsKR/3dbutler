"""SPEC-028 XPT-08: everything the application needs is part of the repository.

A `.gitignore` pattern `build/` once hid `vendor/three/build/` (three.js), so a fresh clone and the
built package had no 3D view.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(shutil.which("git") is None or not (ROOT / ".git").exists(), reason="needs a git checkout")
def test_no_application_file_is_ignored_by_git():
    ignored = subprocess.run(
        ["git", "ls-files", "--others", "--ignored", "--exclude-standard", "src"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.splitlines()
    assert [p for p in ignored if "__pycache__" not in p and not p.endswith(".pyc")] == []
