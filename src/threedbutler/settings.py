"""Settings (SPEC-011): stored as JSON in the OS-specific user configuration directory."""

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

import platformdirs

APP_NAME = "3DButler"
SETTINGS_FILE = "settings.json"
DEFAULT_PORT = 8765
CONFIG_DIR_ENV = "THREEDBUTLER_CONFIG_DIR"


class SettingsError(Exception):
    """The settings file exists but cannot be read."""


@dataclass
class Settings:
    library_root: Path | None
    slicer_path: Path | None
    port: int = DEFAULT_PORT


def default_config_dir() -> Path:
    """SET-04; the environment variable allows isolated runs and tests."""
    override = os.environ.get(CONFIG_DIR_ENV)
    if override:
        return Path(override)
    return Path(platformdirs.user_config_dir(APP_NAME, appauthor=False))


def _path(value) -> Path | None:
    return Path(value) if value else None


def load_settings(config_dir: Path) -> Settings:
    path = config_dir / SETTINGS_FILE
    if not path.exists():
        return Settings(None, None, DEFAULT_PORT)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return Settings(
            library_root=_path(data.get("library_root")),
            slicer_path=_path(data.get("slicer_path")),
            port=int(data.get("port", DEFAULT_PORT)),
        )
    except (OSError, ValueError, TypeError, AttributeError) as error:
        raise SettingsError(f"{path}: {error}") from error


def save_settings(config_dir: Path, settings: Settings) -> None:
    config_dir.mkdir(parents=True, exist_ok=True)
    data = {
        "library_root": str(settings.library_root) if settings.library_root else None,
        "slicer_path": str(settings.slicer_path) if settings.slicer_path else None,
        "port": settings.port,
    }
    handle, temp_name = tempfile.mkstemp(prefix=".settings-", suffix=".tmp", dir=config_dir)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, ensure_ascii=False)
        os.replace(temp_name, config_dir / SETTINGS_FILE)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise


def validate_library_root(path: Path | None) -> str | None:
    """SET-07: None if valid, otherwise a message for the user."""
    if not path:
        return "Please enter the library directory."
    if not path.exists():
        return f"The directory {path} does not exist."
    if not path.is_dir():
        return f"{path} is not a directory."
    return None


def validate_slicer_path(path: Path | None) -> str | None:
    """SET-07: optional; must exist when given (an .app bundle is a directory)."""
    if not path:
        return None
    if not path.exists():
        return f"The slicer {path} does not exist."
    return None
