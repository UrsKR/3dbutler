"""Platform layer for handing files to the operating system (SPEC-003 FIL-09, FIL-10, FIL-11; NFR-04).

macOS commands are verified; the Windows and Linux commands are tested only with
simulated platforms until SPEC-028 (to verify, P-03).
"""

import os
import subprocess
import sys
from pathlib import Path, PurePath
from typing import Protocol

# FIL-11: never started through 3DButler
PROGRAM_EXTENSIONS = {".app", ".exe", ".bat", ".cmd", ".com", ".command", ".sh", ".ps1", ".msi", ".jar",
                      ".scr", ".vbs", ".appimage", ".run", ".pkg", ".dmg", ".lnk"}


def is_program_file(name: str) -> bool:
    return PurePath(name).suffix.lower() in PROGRAM_EXTENSIONS


def open_command(path: Path, platform: str = sys.platform) -> list[str] | None:
    """Command that opens path in its default application; None means os.startfile (Windows)."""
    if platform == "darwin":
        return ["open", str(path)]
    if platform == "win32":
        return None
    return ["xdg-open", str(path)]


def reveal_command(directory: Path, platform: str = sys.platform) -> list[str]:
    """Command that opens a directory in the file manager (FIL-09: the model directory only)."""
    if platform == "darwin":
        return ["open", str(directory)]
    if platform == "win32":
        return ["explorer", str(directory)]
    return ["xdg-open", str(directory)]


class Opener(Protocol):
    def open(self, path: Path) -> None: ...
    def reveal(self, directory: Path) -> None: ...


class SystemOpener:
    """Starts the commands without waiting for them; raises OSError if a command is missing."""

    def __init__(self, platform: str = sys.platform):
        self.platform = platform

    def _start(self, argv: list[str]) -> None:
        subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)

    def open(self, path: Path) -> None:
        argv = open_command(path, self.platform)
        if argv is None:
            os.startfile(str(path))  # Windows only
        else:
            self._start(argv)

    def reveal(self, directory: Path) -> None:
        self._start(reveal_command(directory, self.platform))
