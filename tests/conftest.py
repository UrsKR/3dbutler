"""Shared fixtures.

Tests never touch the user's real collection or real settings (CLAUDE.md):
every test gets a temporary library and a temporary configuration directory.
"""

import json
import uuid
from pathlib import Path

import pytest

SIDECAR = "3dbutler.json"
STL_BYTES = b"solid cube\nendsolid cube\n"


def make_model(root: Path, rel: str, title: str | None = None, files=("model.stl",), **fields) -> Path:
    """Create a model directory with a sidecar, as an existing library would have it."""
    directory = root / rel
    directory.mkdir(parents=True, exist_ok=True)
    for name in files:
        (directory / name).write_bytes(STL_BYTES)
    data = {
        "schema_version": 1,
        "id": fields.pop("id", str(uuid.uuid4())),
        "title": title if title is not None else Path(rel).name.strip(),
        "created_at": fields.pop("created_at", "2026-01-01T00:00:00+00:00"),
        "updated_at": fields.pop("updated_at", "2026-01-01T00:00:00+00:00"),
    }
    data.update(fields)
    (directory / SIDECAR).write_text(json.dumps(data, indent=2), encoding="utf-8")
    return directory


def snapshot(root: Path) -> dict:
    """Paths, sizes and modification times of everything below root."""
    return {
        str(p.relative_to(root)): (p.stat().st_size, p.stat().st_mtime_ns)
        for p in sorted(root.rglob("*"))
    }


@pytest.fixture
def library(tmp_path: Path) -> Path:
    root = tmp_path / "library"
    root.mkdir()
    return root


@pytest.fixture
def config_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "config"
    directory.mkdir()
    return directory


@pytest.fixture(autouse=True)
def isolated_config(tmp_path: Path, monkeypatch):
    """Make sure no test can read or write the real user configuration or cache."""
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(tmp_path / "isolated-config"))
    monkeypatch.setenv("THREEDBUTLER_CACHE_DIR", str(tmp_path / "isolated-cache"))  # LIB-09
