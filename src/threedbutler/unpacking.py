"""ZIP archives for "Add folder / archive" (ADD-31, ADD-63 to ADD-71): an archive is unpacked outside the library, and
from there on it is imported like a folder. The archive is only read."""

import contextlib
import lzma
import os
import re
import secrets
import shutil
import stat
import threading
import time
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path

from .category_paths import label, propose_path
from .filetypes import is_ignored, is_model_file, model_types_text
from .groups import GROUP_RECORD_NAME
from .importer import ImportRejected
from .naming import sanitize_name, unique_name
from .sidecar import SIDECAR_NAME
from .text import filesize

ASK_ABOVE = 500 * 1024 * 1024  # ADD-71: bytes when unpacked
MAC_DATA = "__MACOSX"  # ADD-69: macOS keeps its own data in it
READABLE = {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED, zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA,
            getattr(zipfile, "ZIP_ZSTANDARD", None)}  # the last one from Python 3.14 on
HAS_PASSWORD = 0x1


def is_archive(path: Path) -> bool:
    return path.suffix.lower() == ".zip" and path.is_file()


def _levels(name: str) -> list[str]:
    """The folders and the name of a file in an archive; some programs on Windows separate them with "\\"."""
    return [level for level in re.split(r"[\\/]", name) if level not in ("", ".", "..")]


@dataclass
class Contents:
    """What there is to unpack."""

    files: list[tuple[zipfile.ZipInfo, list[str]]]
    size: int  # bytes when unpacked


def _contents(archive: Path, source: zipfile.ZipFile) -> Contents:
    files = []
    for info in source.infolist():
        levels = _levels(info.filename)
        if (info.is_dir() or not levels or levels[0] == MAC_DATA or any(is_ignored(level) for level in levels)
                or stat.S_ISLNK(info.external_attr >> 16)):
            continue
        if info.flag_bits & HAS_PASSWORD:
            raise ImportRejected(f"The archive {archive} has a password. Please unpack it yourself and choose the folder.")
        if info.compress_type not in READABLE:
            raise ImportRejected(f"The archive {archive} is packed in a way that 3D Butler cannot read. Please unpack it "
                                 "yourself and choose the folder.")
        files.append((info, levels))
    if not any(is_model_file(levels[-1]) for _, levels in files):
        raise ImportRejected(f"The archive {archive} contains no model file ({model_types_text()}).")
    return Contents(files, sum(info.file_size for info, _ in files))


@contextlib.contextmanager
def _reading(archive: Path):
    """ADD-67: the archive, opened; what is wrong with it becomes the reason for refusing it."""
    try:
        with zipfile.ZipFile(archive) as source:
            yield source
    except (zipfile.BadZipFile, zlib.error, lzma.LZMAError, EOFError, RuntimeError) as error:
        raise ImportRejected(f"The archive {archive} is damaged and cannot be unpacked.") from error
    except OSError as error:
        raise ImportRejected(f"The archive {archive} could not be unpacked: {error.strerror or error}.") from error


def look_into(archive: Path) -> Contents:
    """What is in the archive, without unpacking it. Raises ImportRejected (ADD-67)."""
    with _reading(archive) as source:
        return _contents(archive, source)


class _Names:
    """ADD-68: a place in the target for every file, whatever the archive calls it."""

    def __init__(self, top: Path):
        self.folders: dict[tuple[str, ...], Path] = {(): top}  # by the names in the archive, ignoring case
        self.taken: dict[Path, set[str]] = {top: set()}

    def _new(self, folder: Path, name: str) -> Path:
        try:
            name = sanitize_name(name)
        except ValueError:
            name = "unnamed"
        taken = self.taken[folder]
        if name.casefold() in taken:
            name = unique_name(taken, name)
        taken.add(name.casefold())
        return folder / name

    def place(self, levels: list[str]) -> Path:
        key: tuple[str, ...] = ()
        for level in levels[:-1]:
            parent, key = self.folders[key], (*key, level.casefold())
            if key not in self.folders:
                self.folders[key] = folder = self._new(parent, level)
                self.taken[folder] = set()
                folder.mkdir(parents=True)
        return self._new(self.folders[key], levels[-1])


def _write(source: zipfile.ZipFile, info: zipfile.ZipInfo, target: Path) -> None:
    with source.open(info) as stream, target.open("xb") as out:
        shutil.copyfileobj(stream, out, length=1024 * 1024)
    with contextlib.suppress(OSError, ValueError, OverflowError):  # ADD-69; some archives have impossible dates
        moment = time.mktime((*info.date_time, 0, 0, -1))
        os.utime(target, (moment, moment))


def unpack(archive: Path, into: Path) -> Path:
    """ADD-63, ADD-68, ADD-69: unpack the archive into a new folder in into, and return the folder that counts as the
    chosen one. The caller removes what a failure leaves behind."""
    with _reading(archive) as source:
        files = _contents(archive, source).files
        top = into / sanitize_name(archive.stem)
        top.mkdir(parents=True)
        names = _Names(top)
        for info, levels in files:
            _write(source, info, names.place(levels))
    around = {levels[0].casefold() if len(levels) > 1 else None for _, levels in files}
    return names.folders[(around.pop(),)] if len(around) == 1 and None not in around else top


def category_of(archive: Path, root: Path) -> str:
    """ADD-64: the folders above the archive (DEP-12); in the library, the category of the model or group around it."""
    archive, root = archive.resolve(), root.resolve()
    if not archive.is_relative_to(root):
        return label(propose_path(archive))
    levels: list[str] = []
    folder = root
    for name in archive.relative_to(root).parts[:-1]:
        folder /= name
        if (folder / SIDECAR_NAME).is_file() or (folder / GROUP_RECORD_NAME).is_file():
            break
        levels.append(name)
    return label(levels)


class Unpacker:
    """ADD-66: the unpacked copy of the archive that is being imported; one at a time."""

    def __init__(self, directory: Path):
        self.directory = directory
        self._lock = threading.RLock()
        self._key: tuple | None = None  # the archive, as it was when it was unpacked
        self._archive = ""
        self._folder: Path | None = None
        shutil.rmtree(directory, ignore_errors=True)  # what was left when 3D Butler was quit

    @staticmethod
    def _state(archive: Path) -> tuple:
        status = archive.stat()
        return str(archive), status.st_size, status.st_mtime_ns

    def has(self, archive: Path) -> bool:
        with self._lock:
            return self._folder is not None and self._folder.is_dir() and self._key == self._state(archive)

    def free(self) -> int:
        self.directory.mkdir(parents=True, exist_ok=True)
        return shutil.disk_usage(self.directory).free

    def question(self, archive: Path) -> dict | None:
        """ADD-71: for an archive that is large and not unpacked yet, unless there is too little room (ADD-67)."""
        if self.has(archive):
            return None
        needed, free = look_into(archive).size, self.free()
        return {"needed": needed, "free": free} if ASK_ABOVE < needed <= free else None

    def folder_of(self, archive: Path, shown: str) -> Path:
        """The folder with the content of the archive, unpacked now if need be. shown: its path as the user gave it."""
        with self._lock:
            if self.has(archive):
                return self._folder
            self.discard()
            key, needed, free = self._state(archive), look_into(archive).size, self.free()
            if needed > free:
                raise ImportRejected(f"The archive {archive} needs {filesize(needed)} when unpacked, but only "
                                     f"{filesize(free)} are free.")
            try:
                folder = unpack(archive, self.directory / secrets.token_hex(4))
            except BaseException:
                self.discard()
                raise
            self._key, self._archive, self._folder = key, shown, folder
            return folder

    def shown(self, folder: Path) -> str:
        """The path to show for a source: that of the archive for its unpacked copy."""
        return self._archive if folder == self._folder else str(folder)

    def discard(self) -> None:
        with self._lock:
            self._key = self._folder = None
            shutil.rmtree(self.directory, ignore_errors=True)
