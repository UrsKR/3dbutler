"""Settings (specs/areas/settings.md): stored as JSON in the OS-specific user configuration directory."""

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

import platformdirs

from . import __version__

APP_NAME = "3DButler"
SETTINGS_FILE = "settings.json"
DAMAGED_FILE = "settings-damaged.json"  # SET-21
DEFAULT_PORT = 8765
CONFIG_DIR_ENV = "THREEDBUTLER_CONFIG_DIR"
CACHE_DIR_ENV = "THREEDBUTLER_CACHE_DIR"
APPEARANCES = ("light", "dark", "system")  # APR-01; "system" is the default
VERSION_BEFORE_WHATS_NEW = "1.0.0"  # Q-270: settings without a last seen version


class SettingsError(Exception):
    """The settings file exists but cannot be read."""


@dataclass
class Settings:
    library_root: Path | None
    port: int = DEFAULT_PORT
    appearance: str = "system"
    system_cursor: bool = False  # INE-15: the hand of the system in place of the pen
    # NEW-02, NEW-05: new settings have seen the running version (no "What's new" on first start)
    last_seen_version: str = __version__
    guide_seen: bool = True  # GDE-01: False only from the first start until the dialog is closed
    page_guide_seen: bool = True  # GDE-01: the same for the box on a model's page
    sample_due: bool = False  # SET-42: from the first start with a new folder until the sample model is added


def default_config_dir() -> Path:
    """SET-04; the environment variable allows isolated runs and tests."""
    override = os.environ.get(CONFIG_DIR_ENV)
    if override:
        return Path(override)
    return Path(platformdirs.user_config_dir(APP_NAME, appauthor=False))


def default_cache_dir() -> Path:
    """LIB-09: caches (thumbnails) live outside the library; the environment variable allows isolated runs."""
    override = os.environ.get(CACHE_DIR_ENV)
    if override:
        return Path(override)
    return Path(platformdirs.user_cache_dir(APP_NAME, appauthor=False))


def _path(value) -> Path | None:
    return Path(value) if value else None


def _version(value) -> str:
    """Q-270: a missing or malformed last seen version counts as 1.0.0."""
    if isinstance(value, str) and value and all(part.isdigit() for part in value.split(".")):
        return value
    return VERSION_BEFORE_WHATS_NEW


def load_settings(config_dir: Path) -> Settings:
    path = config_dir / SETTINGS_FILE
    if not path.exists():
        return Settings(None, DEFAULT_PORT)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return Settings(
            library_root=_path(data.get("library_root")),  # a former "slicer_path" is ignored (Q-090)
            port=int(data.get("port", DEFAULT_PORT)),
            appearance=data.get("appearance") if data.get("appearance") in APPEARANCES else "system",
            system_cursor=data.get("system_cursor") is True,
            last_seen_version=_version(data.get("last_seen_version")),
            guide_seen=data.get("guide_seen") is not False,
            page_guide_seen=data.get("page_guide_seen") is not False,
            sample_due=data.get("sample_due") is True,
        )
    except OSError as error:
        raise SettingsError(f"The settings file {path} cannot be read: {error.strerror or error}.") from error
    except (ValueError, TypeError, AttributeError) as error:
        raise SettingsError(f"The settings file {path} is damaged.") from error


def _damaged(config_dir: Path) -> bool:
    try:
        load_settings(config_dir)
    except SettingsError:
        return True
    return False


def save_settings(config_dir: Path, settings: Settings) -> None:
    """SET-20: all or nothing; SET-21: a damaged file is kept under another name."""
    config_dir.mkdir(parents=True, exist_ok=True)
    data = {
        "library_root": str(settings.library_root) if settings.library_root else None,
        "port": settings.port,
        "appearance": settings.appearance,
        "system_cursor": settings.system_cursor,
        "last_seen_version": settings.last_seen_version,
        "guide_seen": settings.guide_seen,
        "page_guide_seen": settings.page_guide_seen,
    }
    if settings.sample_due:
        data["sample_due"] = True
    handle, temp_name = tempfile.mkstemp(prefix=".settings-", suffix=".tmp", dir=config_dir)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, ensure_ascii=False)
        path, kept = config_dir / SETTINGS_FILE, config_dir / DAMAGED_FILE
        damaged = _damaged(config_dir)
        if damaged:
            os.replace(path, kept)
        try:
            os.replace(temp_name, path)
        except OSError:
            if damaged:
                os.replace(kept, path)
            raise
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise


def folder_path(text: str) -> Path | None:
    """SET-07: what was entered as a path; "~" stands for the home folder."""
    text = text.strip()
    return Path(os.path.expanduser(text)) if text else None


def unreadable_reason(directory: Path) -> str | None:
    """Why the content of a folder cannot be read, or None (SET-17, LIB-11)."""
    try:
        os.scandir(directory).close()
    except OSError as error:
        return error.strerror or str(error)
    return None


def missing_directories(path: Path) -> list[Path]:
    """The directories that would have to be created for path, outermost first."""
    missing: list[Path] = []
    current = path
    while not current.exists() and current != current.parent:
        missing.append(current)
        current = current.parent
    return list(reversed(missing))


def _creation_problem(path: Path) -> str | None:
    """Why path cannot be created, or None (SET-17)."""
    ancestor = path
    while not ancestor.exists():
        if ancestor == ancestor.parent:
            return f"The folder {path} cannot be created: {ancestor} does not exist."
        ancestor = ancestor.parent
    if not ancestor.is_dir():
        return f"The folder {path} cannot be created: {ancestor} is not a folder."
    if not os.access(ancestor, os.W_OK | os.X_OK):
        return f"The folder {path} cannot be created: no permission to write in {ancestor}."
    return None


def validate_library_root(path: Path | None) -> str | None:
    """SET-07, SET-15, SET-17: None if the folder can be read or created, otherwise a message."""
    if not path:
        return "Please enter the library folder."
    if not path.is_absolute():  # it would depend on where 3D Butler was started (Q-470)
        return "Please enter the complete path."
    if path.exists():
        if not path.is_dir():
            return f"{path} is not a folder."
        reason = unreadable_reason(path)
        return f"The folder {path} cannot be read: {reason}." if reason else None
    return _creation_problem(path)


def library_root_notice(path: Path | None) -> str | None:
    """SET-15: which directories will be created on save, or None."""
    if not path or path.exists() or _creation_problem(path):
        return None
    names = ", ".join(str(d) for d in missing_directories(path))
    return f"The folder does not exist and will be created when you save: {names}"


def remove_created(directories: list[Path]) -> None:
    """SET-17, SET-20: takes new, empty folders away again, given outermost first."""
    for directory in reversed(directories):
        try:
            os.rmdir(directory)
        except OSError:
            pass


def create_library_root(path: Path) -> list[Path]:
    """SET-15, SET-17: create path with missing parents and return them; on failure remove what was created."""
    problem = _creation_problem(path) if not path.exists() else None
    if problem:
        raise OSError(problem)
    created: list[Path] = []
    try:
        for directory in missing_directories(path):
            os.mkdir(directory)
            created.append(directory)
    except OSError:
        remove_created(created)
        raise
    return created
