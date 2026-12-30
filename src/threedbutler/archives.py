"""What is in ZIP archives, read without unpacking them (specs/areas/file-types.md). An archive ends with a list of
its files, so that even a large one is looked into quickly (ZIP-06)."""

import contextlib
import lzma
import re
import stat
import zipfile
import zlib
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .filetypes import classify, is_ignored
from .library import FileEntry
from .preview import can_be_thumbnail

MAC_DATA = "__MACOSX"  # ZIP-07: macOS keeps its own data in it
READABLE = {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED, zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA,
            getattr(zipfile, "ZIP_ZSTANDARD", None)}  # the last one from Python 3.14 on
HAS_PASSWORD = 0x1
DAMAGED = (zipfile.BadZipFile, zlib.error, lzma.LZMAError, EOFError, RuntimeError)  # what zipfile raises for such archives
CHUNK = 1024 * 1024


def is_zip(name: str) -> bool:
    return name.lower().endswith(".zip")


def has_password(info: zipfile.ZipInfo) -> bool:
    return bool(info.flag_bits & HAS_PASSWORD)


def is_readable(info: zipfile.ZipInfo) -> bool:
    return info.compress_type in READABLE


def _levels(name: str) -> list[str]:
    """The folders and the name of a file in an archive; some programs on Windows separate them with "\\"."""
    return [level for level in re.split(r"[\\/]", name) if level not in ("", ".", "..")]


def entries(source: zipfile.ZipFile) -> list[tuple[zipfile.ZipInfo, list[str]]]:
    """ZIP-07, ADD-69: the files with their folders and names, without hidden files, system files and links."""
    found = ((info, _levels(info.filename)) for info in source.infolist()
             if not info.is_dir() and not stat.S_ISLNK(info.external_attr >> 16))
    return [(info, levels) for info, levels in found
            if levels and levels[0] != MAC_DATA and not any(is_ignored(level) for level in levels)]


@dataclass
class ArchivedFile:
    path: str  # in the archive
    entry: FileEntry  # as if the archive were a folder: its name begins with that of the archive
    can_be_shown: bool  # ZIP-02, ZIP-05


@dataclass
class Listing:
    """ZIP-01, ZIP-05: what the page says about an archive."""

    id: str  # for the page
    damaged: bool = False
    files: list[ArchivedFile] = field(default_factory=list)
    with_password: int = 0
    packed_otherwise: int = 0


def _listing(archive: Path, name: str, modified: datetime, id: str) -> Listing:
    try:
        with zipfile.ZipFile(archive) as source:
            found = entries(source)
    except (*DAMAGED, OSError, ValueError):
        return Listing(id, damaged=True)
    listing = Listing(id)
    for info, levels in found:
        path = "/".join(levels)
        locked, readable = has_password(info), is_readable(info)
        listing.with_password += locked
        listing.packed_otherwise += not locked and not readable
        listing.files.append(ArchivedFile(path, FileEntry(f"{name}/{path}", classify(levels[-1]), info.file_size, modified),
                                          can_be_thumbnail(levels[-1]) and not locked and readable))
    listing.files.sort(key=lambda f: (f.path.casefold(), f.path))
    return listing


def listings(directory: Path, files: list[FileEntry]) -> dict[str, Listing]:
    """ZIP-01: by the name of the archive, for all ZIP archives among the files of a model or group."""
    archives = [f for f in files if is_zip(f.name)]
    return {f.name: _listing(directory / f.name, f.name, f.modified, f"archive-{i}") for i, f in enumerate(archives, start=1)}


def archive_around(name: str, files: list[FileEntry]) -> FileEntry | None:
    """The archive that the name of a file leads into, e.g. "rewards.zip/Knight/knight.stl"."""
    return next((f for f in files if is_zip(f.name) and name.startswith(f.name + "/")), None)


def shown_in_archive(found: dict[str, Listing], name: str | None) -> tuple[str, ArchivedFile] | None:
    """ZIP-02: the archive and the file in it that the view is asked to show, if it can."""
    return next(((archive, f) for archive, listing in found.items() if name and name.startswith(archive + "/")
                 for f in listing.files if f.entry.name == name and f.can_be_shown), None)


class DamagedFile(Exception):
    """A file in an archive that cannot be unpacked (ZIP-05)."""


def content(archive: Path, path: str) -> tuple[int, Iterator[bytes]] | None:
    """ZIP-02, ZIP-08: the size of a file in the archive and its content, unpacked while it is read; None if there is no
    such file or it cannot be shown. Raises DamagedFile before anything is read, and OSError."""
    try:
        with contextlib.ExitStack() as stack:
            source = stack.enter_context(zipfile.ZipFile(archive))
            info = next((info for info, levels in entries(source) if "/".join(levels) == path), None)
            if info is None or not can_be_thumbnail(path) or has_password(info) or not is_readable(info):
                return None
            with source.open(info) as stream:  # to its end, where zipfile compares the checksum
                while stream.read(CHUNK):
                    pass
            opened = stack.pop_all()
    except DAMAGED as error:
        raise DamagedFile from error

    def chunks() -> Iterator[bytes]:
        with opened, source.open(info) as stream:
            while data := stream.read(CHUNK):
                yield data

    return info.file_size, chunks()
