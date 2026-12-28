"""Platform layer: handing files to the operating system (FIL-09, FIL-10, FIL-11; NFR-04) and
system dialogs (LCH-09).

macOS commands are verified; the Windows and Linux commands are tested only with
simulated platforms (to verify, P-03).
"""

import contextlib
import html
import os
import shutil
import subprocess
import sys
from pathlib import Path, PurePath
from typing import Protocol

# FIL-11: never started through 3D Butler. Only the extension counts (user, 2026-12-26).
PROGRAM_EXTENSIONS = {
    # Windows
    ".bat", ".cmd", ".com", ".cpl", ".exe", ".hta", ".js", ".jse", ".lnk", ".msc", ".msi", ".msix", ".msp", ".pif",
    ".ps1", ".reg", ".scr", ".vbe", ".vbs", ".wsf", ".wsh",
    # macOS
    ".action", ".app", ".applescript", ".command", ".dmg", ".mpkg", ".pkg", ".scpt", ".terminal", ".tool", ".workflow",
    # Linux
    ".appimage", ".deb", ".desktop", ".flatpakref", ".rpm", ".run", ".snap",
    # scripts and programs for several systems
    ".bash", ".csh", ".fish", ".jar", ".jnlp", ".ksh", ".pl", ".py", ".pyc", ".pyw", ".rb", ".sh", ".zsh",
}
OPEN_TIMEOUT = 1  # seconds to wait for the answer of the system (Q-408)
OPEN_FILES = 24_000  # for 20,000 chosen files (ADD-61), each of which is a temporary file until it is copied


def allow_many_files() -> None:
    """ADD-61: macOS and Linux let a program open 256 or 1,024 files at once unless it asks for more. Windows has no
    such setting."""
    try:
        import resource
    except ImportError:
        return
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    unlimited = resource.RLIM_INFINITY
    wanted = OPEN_FILES if hard == unlimited else min(OPEN_FILES, hard)
    if soft != unlimited and soft < wanted:
        with contextlib.suppress(OSError, ValueError):  # refused: as it was
            resource.setrlimit(resource.RLIMIT_NOFILE, (wanted, hard))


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
    """Starts the commands; raises OSError if a command is missing or a file cannot be opened."""

    def __init__(self, platform: str = sys.platform):
        self.platform = platform

    def _start(self, argv: list[str]) -> subprocess.Popen:
        return subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                start_new_session=True)

    def open(self, path: Path) -> None:
        argv = open_command(path, self.platform)
        if argv is None:
            os.startfile(str(path))  # Windows only
            return
        try:
            failed = self._start(argv).wait(timeout=OPEN_TIMEOUT) != 0
        except subprocess.TimeoutExpired:
            return  # xdg-open can run as long as the program does
        if failed:
            raise OSError("no program is set up for this type of file, or the program could not be started.")

    def reveal(self, directory: Path) -> None:
        self._start(reveal_command(directory, self.platform))


def error_dialog_command(message: str, platform: str = sys.platform) -> list[str] | None:
    """LCH-09: command showing a failed start in a system dialog.

    None on Windows (a message box through the system library, see show_error_dialog) and where no dialog
    program is installed.
    """
    if platform == "darwin":
        text = message.replace("\\", "\\\\").replace('"', '\\"')
        script = f'display dialog "{text}" with title "3D Butler" buttons {{"OK"}} default button "OK" with icon stop'
        return ["osascript", "-e", script]
    if platform == "linux":  # KDE's dialog program, else GNOME's; none means the log file only
        if shutil.which("kdialog"):
            return ["kdialog", "--title", "3D Butler", "--error", message]
        if shutil.which("zenity"):
            return ["zenity", "--error", "--title=3D Butler", f"--text={html.escape(message, quote=False)}"]
    return None


def show_error_dialog(message: str, platform: str = sys.platform) -> None:
    """LCH-09: shows the message and waits until it is closed; does nothing where no dialog is available."""
    try:
        if platform == "win32":
            import ctypes

            ctypes.windll.user32.MessageBoxW(None, message, "3D Butler", 0x10)  # MB_ICONERROR
            return
        command = error_dialog_command(message, platform)
        if command:
            subprocess.run(command, check=False, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=3600)
    except (OSError, AttributeError, subprocess.SubprocessError):
        pass  # the log file still has the message
