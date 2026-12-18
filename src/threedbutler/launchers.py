"""Launchers: start 3D Butler without a terminal (SPEC-016 LCH-01 to LCH-03, LCH-06, LCH-07, LCH-12).

Part of the platform layer (NFR-04). Everything is written below the given home directory or Start
menu folder, so tests use temporary ones (CLAUDE.md). macOS: sub-step 8a; Windows: 8b; Linux: 8c.
"""

import os
import plistlib
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

PACKAGE = Path(__file__).parent
BUNDLE_ID = "io.github.urskr.3dbutler"
BUNDLE_NAME = "3D Butler.app"
SHORTCUT_NAME = "3D Butler.lnk"
# Q-184: launchers created before the rename to "3D Butler"; replaced when found (LCH-06, AC-12)
OLD_NAMES = {"darwin": "3DButler.app", "win32": "3DButler.lnk"}
DESKTOP_NAME = "3dbutler.desktop"
ICON_NAME = "3dbutler.png"
ARGUMENTS = "-m threedbutler --launched"  # LCH-07, AC-3


class LauncherError(Exception):
    """A launcher cannot be created or removed; the message is shown to the user."""


def launcher_python(executable: Path, platform: str = sys.platform) -> Path:
    """LCH-07: the Python a launcher starts; on Windows pythonw.exe, which opens no console window."""
    if platform == "win32" and executable.name.lower() == "python.exe":
        return executable.with_name("pythonw.exe")
    return executable


def _sh_quote(text: str) -> str:
    return "'" + text.replace("'", "'\\''") + "'"


# --- Windows: the shortcut, written by Windows PowerShell (decision 8b) ------------------------------

_SHORTCUT_SCRIPT = (
    "$ErrorActionPreference = 'Stop'; "
    "$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:THREEDBUTLER_LINK); "
    "$s.TargetPath = $env:THREEDBUTLER_TARGET; "
    "$s.Arguments = $env:THREEDBUTLER_ARGUMENTS; "
    "$s.IconLocation = $env:THREEDBUTLER_ICON + ',0'; "
    "$s.WorkingDirectory = $env:THREEDBUTLER_WORKDIR; "
    "$s.Description = '3D Butler'; "
    "$s.Save()"
)


def shortcut_command(link: Path, target: Path, arguments: str, icon: Path,
                     working_directory: Path) -> tuple[list[str], dict[str, str]]:
    """The PowerShell call and its environment; the paths never appear in the command text."""
    argv = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", _SHORTCUT_SCRIPT]
    env = {"THREEDBUTLER_LINK": str(link), "THREEDBUTLER_TARGET": str(target), "THREEDBUTLER_ARGUMENTS": arguments,
           "THREEDBUTLER_ICON": str(icon), "THREEDBUTLER_WORKDIR": str(working_directory)}
    return argv, env


def write_windows_shortcut(link: Path, target: Path, arguments: str, icon: Path, working_directory: Path) -> None:
    argv, env = shortcut_command(link, target, arguments, icon, working_directory)
    result = subprocess.run(argv, env={**os.environ, **env}, capture_output=True, text=True, check=False,
                            timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode != 0 or not link.exists():
        detail = (result.stderr or result.stdout).strip().splitlines()
        raise LauncherError("The launcher could not be created: Windows PowerShell reported "
                            f"{detail[0] if detail else 'an error'}.")


def _default_start_menu() -> Path | None:
    """FOLDERID_Programs: %APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs (Microsoft Learn)."""
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs"


# --- Linux: the desktop entry (decision 8c) ----------------------------------------------------------

_EXEC_RESERVED = set(' \t\n"\'\\><~|&;$*?#()`')


def exec_quote(argument: str) -> str:
    """One argument of an Exec key (Desktop Entry Specification): quoted if it has reserved characters,
    with ", `, $ and \\ escaped inside the quotes, % doubled, then the string-level escaping of \\."""
    text = argument.replace("%", "%%")
    if any(c in _EXEC_RESERVED for c in argument) or not argument:
        text = '"' + "".join("\\" + c if c in '"`$\\' else c for c in text) + '"'
    return text.replace("\\", "\\\\")


def desktop_entry(python: Path) -> str:
    return ("[Desktop Entry]\n"
            "Type=Application\n"
            "Name=3D Butler\n"
            "Comment=Manage your 3D printing models\n"
            f"Exec={exec_quote(str(python))} {ARGUMENTS}\n"
            "Icon=3dbutler\n"
            "Terminal=false\n"
            "Categories=Graphics;Viewer;Engineering;\n")  # Q-189


def _default_data_home(home: Path) -> Path:
    """XDG Base Directory Specification: $XDG_DATA_HOME, else ~/.local/share."""
    value = os.environ.get("XDG_DATA_HOME")
    return Path(value) if value and Path(value).is_absolute() else home / ".local" / "share"


@dataclass(frozen=True)
class Launchers:
    """The launcher of one system, for one home directory and one Python environment."""

    platform: str = sys.platform
    home: Path = field(default_factory=Path.home)
    python: Path = field(default_factory=lambda: launcher_python(Path(sys.executable)))
    start_menu: Path | None = None  # Windows; default from APPDATA
    data_home: Path | None = None  # Linux; default from XDG_DATA_HOME
    write_shortcut: Callable[[Path, Path, str, Path, Path], None] = write_windows_shortcut

    def supported(self) -> bool:
        return self.platform in ("darwin", "win32", "linux")

    def location(self) -> Path | None:
        """LCH-01, LCH-02: where the launcher is (or would be) created; None where not yet supported."""
        if self.platform == "darwin":
            return self.home / "Applications" / BUNDLE_NAME
        if self.platform == "win32":
            folder = self.start_menu or _default_start_menu()
            return folder / SHORTCUT_NAME if folder else None
        if self.platform == "linux":
            return self._data_home() / "applications" / DESKTOP_NAME
        return None

    def _data_home(self) -> Path:
        return self.data_home or _default_data_home(self.home)

    def _icons(self):
        """Pairs of (package icon, installed icon) for the user's hicolor theme (LCH-03)."""
        for source in sorted((PACKAGE / "icons" / "hicolor").glob(f"*/apps/{ICON_NAME}")):
            size = source.parent.parent.name
            yield source, self._data_home() / "icons" / "hicolor" / size / "apps" / ICON_NAME

    def place_description(self) -> str:
        """For the settings page: where the launcher goes and what the user can do with it."""
        if self.platform == "darwin":
            return (f"It is created as {BUNDLE_NAME} in the Applications folder of your home directory and can be "
                    "placed in the Dock.")
        if self.platform == "win32":
            return "It is created as the entry “3D Butler” in your Start menu and can be pinned to Start or the taskbar."
        if self.platform == "linux":
            return "It is created as the entry “3D Butler” in your applications menu."
        return ""

    def _ours(self, location: Path) -> bool:
        if self.platform == "linux":
            try:
                lines = location.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError):
                return False
            return any(line.startswith("Exec=") and ARGUMENTS in line for line in lines)
        if self.platform == "win32":
            try:
                data = location.read_bytes()
            except OSError:
                return False
            return ARGUMENTS.encode("utf-16-le") in data or ARGUMENTS.encode("ascii") in data
        try:
            info = plistlib.loads((location / "Contents" / "Info.plist").read_bytes())
        except (OSError, plistlib.InvalidFileException, ValueError):
            return False
        return isinstance(info, dict) and info.get("CFBundleIdentifier") == BUNDLE_ID

    def _check_ours(self, location: Path) -> None:
        if (location.exists() or location.is_symlink()) and not self._ours(location):
            raise LauncherError(f"{location} was not created by 3D Butler and is left alone. "
                                "Move or rename it to create the launcher.")

    def _old_location(self) -> Path | None:
        location = self.location()
        old = OLD_NAMES.get(self.platform)
        return location.with_name(old) if location is not None and old else None

    def existing(self) -> Path | None:
        """Where 3D Butler's launcher is: the current name, else the earlier one (Q-184)."""
        for location in (self.location(), self._old_location()):
            if location is not None and self._ours(location):
                return location
        return None

    def exists(self) -> bool:
        return self.existing() is not None

    def _remove_old(self) -> Path | None:
        old = self._old_location()
        if old is None or not (old.exists() or old.is_symlink()) or not self._ours(old):
            return None  # an unrelated file of the earlier name is left alone
        if old.is_dir():
            shutil.rmtree(old)
        else:
            old.unlink()
        return old

    def create(self) -> Path:
        """LCH-06: creates the launcher, replacing one created earlier."""
        location = self.location()
        if location is None:
            raise LauncherError("Launchers for this system follow in a later version.")
        self._check_ours(location)
        try:
            if self.platform == "win32":
                location.parent.mkdir(parents=True, exist_ok=True)
                self.write_shortcut(location, self.python, ARGUMENTS, PACKAGE / "icons" / "3dbutler.ico", self.home)
            elif self.platform == "linux":
                for source, target in self._icons():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, target)
                location.parent.mkdir(parents=True, exist_ok=True)
                location.write_text(desktop_entry(self.python), encoding="utf-8", newline="\n")
            else:
                self._create_bundle(location)
            self._remove_old()
        except OSError as error:
            raise LauncherError(f"The launcher could not be created: {error.strerror or error}") from error
        return location

    def _create_bundle(self, location: Path) -> None:
        source = PACKAGE / "launcher_files" / "macos"
        if location.exists():
            shutil.rmtree(location)
        contents = location / "Contents"
        (contents / "MacOS").mkdir(parents=True)
        (contents / "Resources").mkdir()
        shutil.copyfile(source / "Info.plist", contents / "Info.plist")
        shutil.copyfile(PACKAGE / "icons" / "3dbutler.icns", contents / "Resources" / "3dbutler.icns")
        script = (source / "start.sh").read_text(encoding="utf-8")
        start = contents / "MacOS" / "3DButler"
        start.write_text(script.replace("@PYTHON@", _sh_quote(str(self.python))), encoding="utf-8", newline="\n")
        start.chmod(0o755)

    def remove(self) -> Path | None:
        """LCH-06: deletes only a launcher 3D Butler created; None if there is none."""
        location = self.location()
        if location is None:
            return None
        if not (location.exists() or location.is_symlink()):
            try:
                return self._remove_old()
            except OSError as error:
                raise LauncherError(f"The launcher could not be removed: {error.strerror or error}") from error
        self._check_ours(location)
        try:
            self._remove_old()
            if location.is_dir():
                shutil.rmtree(location)
            else:
                location.unlink()
            if self.platform == "linux":  # only icon files that are still 3D Butler's
                for source, target in self._icons():
                    if target.is_file() and target.read_bytes() == source.read_bytes():
                        target.unlink()
        except OSError as error:
            raise LauncherError(f"The launcher could not be removed: {error.strerror or error}") from error
        return location
