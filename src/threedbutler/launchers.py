"""Launchers: start 3DButler without a terminal (SPEC-016 LCH-01 to LCH-03, LCH-06, LCH-07, LCH-12).

Part of the platform layer (NFR-04). Everything is written below the given home directory, so tests
use a temporary one (CLAUDE.md). macOS is built in sub-step 8a; Windows (8b) and Linux (8c) follow.
"""

import plistlib
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

PACKAGE = Path(__file__).parent
BUNDLE_ID = "io.github.urskr.3dbutler"
BUNDLE_NAME = "3DButler.app"


class LauncherError(Exception):
    """A launcher cannot be created or removed; the message is shown to the user."""


def launcher_python(executable: Path, platform: str = sys.platform) -> Path:
    """LCH-07: the Python a launcher starts; on Windows pythonw.exe, which opens no console window."""
    if platform == "win32" and executable.name.lower() == "python.exe":
        return executable.with_name("pythonw.exe")
    return executable


def _sh_quote(text: str) -> str:
    return "'" + text.replace("'", "'\\''") + "'"


@dataclass(frozen=True)
class Launchers:
    """The launcher of one system, for one home directory and one Python environment."""

    platform: str = sys.platform
    home: Path = field(default_factory=Path.home)
    python: Path = field(default_factory=lambda: launcher_python(Path(sys.executable)))

    def supported(self) -> bool:
        return self.platform == "darwin"

    def location(self) -> Path | None:
        """LCH-01: where the launcher is (or would be) created; None where not yet supported."""
        if self.platform == "darwin":
            return self.home / "Applications" / BUNDLE_NAME
        return None

    def _ours(self, bundle: Path) -> bool:
        try:
            info = plistlib.loads((bundle / "Contents" / "Info.plist").read_bytes())
        except (OSError, plistlib.InvalidFileException, ValueError):
            return False
        return isinstance(info, dict) and info.get("CFBundleIdentifier") == BUNDLE_ID

    def _check_ours(self, bundle: Path) -> None:
        if (bundle.exists() or bundle.is_symlink()) and not self._ours(bundle):
            raise LauncherError(f"{bundle} was not created by 3DButler and is left alone. "
                                "Move or rename it to create the launcher.")

    def exists(self) -> bool:
        location = self.location()
        return location is not None and self._ours(location)

    def create(self) -> Path:
        """LCH-06: creates the launcher, replacing one created earlier."""
        location = self.location()
        if location is None:
            raise LauncherError("Launchers for this system follow in a later version.")
        self._check_ours(location)
        source = PACKAGE / "launcher_files" / "macos"
        try:
            if location.exists():
                shutil.rmtree(location)
            contents = location / "Contents"
            (contents / "MacOS").mkdir(parents=True)
            (contents / "Resources").mkdir()
            shutil.copyfile(source / "Info.plist", contents / "Info.plist")
            shutil.copyfile(PACKAGE / "icons" / "3dbutler.icns", contents / "Resources" / "3dbutler.icns")
            script = (source / "start.sh").read_text(encoding="utf-8")
            start = contents / "MacOS" / "3DButler"
            start.write_text(script.replace("@PYTHON@", _sh_quote(str(self.python))), encoding="utf-8",
                             newline="\n")
            start.chmod(0o755)
        except OSError as error:
            raise LauncherError(f"The launcher could not be created: {error.strerror or error}") from error
        return location

    def remove(self) -> Path | None:
        """LCH-06: deletes only a launcher 3DButler created; None if there is none."""
        location = self.location()
        if location is None or not (location.exists() or location.is_symlink()):
            return None
        self._check_ours(location)
        try:
            shutil.rmtree(location)
        except OSError as error:
            raise LauncherError(f"The launcher could not be removed: {error.strerror or error}") from error
        return location
