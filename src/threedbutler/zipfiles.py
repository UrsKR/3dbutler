"""Reading ZIP archives, the part that all others share: which files count, and why an archive cannot be unpacked. An
archive ends with a list of its files, so that even a large one is looked into quickly (ZIP-06)."""

import lzma
import re
import stat
import zipfile
import zlib
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from .download_details import LARGEST, THINGIVERSE_MODELS, read
from .filetypes import is_ignored, is_model_file
from .ignoring import is_record_name
from .naming import sanitize_name

MAC_DATA = "__MACOSX"  # ZIP-07: macOS keeps its own data in it
READABLE = {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED, zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA,
            getattr(zipfile, "ZIP_ZSTANDARD", None)}  # the last one from Python 3.14 on
HAS_PASSWORD = 0x1
DAMAGED = (zipfile.BadZipFile, zlib.error, lzma.LZMAError, EOFError, RuntimeError)  # what zipfile raises for such archives

Files = list[tuple[zipfile.ZipInfo, list[str]]]  # with their folders and names in the archive


class Flaw(Enum):
    """ADD-67, ZIP-16: why an archive is not unpacked."""

    DAMAGED = "It is damaged."
    NOT_READ = "It could not be read."
    PASSWORD = "It has a password."
    PACKED = "It is packed in a way that 3D Butler cannot read."
    NO_MODEL = "It has no model file."


def is_zip(name: str) -> bool:
    return name.lower().endswith(".zip")


def has_password(info: zipfile.ZipInfo) -> bool:
    return bool(info.flag_bits & HAS_PASSWORD)


def is_readable(info: zipfile.ZipInfo) -> bool:
    return info.compress_type in READABLE


def _levels(name: str) -> list[str]:
    """The folders and the name of a file in an archive; some programs on Windows separate them with "\\"."""
    return [level for level in re.split(r"[\\/]", name) if level not in ("", ".", "..")]


def entries(source: zipfile.ZipFile) -> Files:
    """ZIP-07, ADD-69: the files with their folders and names, without hidden files, system files and links."""
    found = ((info, _levels(info.filename)) for info in source.infolist()
             if not info.is_dir() and not stat.S_ISLNK(info.external_attr >> 16))
    return [(info, levels) for info, levels in found
            if levels and levels[0] != MAC_DATA and not any(is_ignored(level) for level in levels)]


def without_records(files: Files) -> Files:
    """ZIP-17: without the files of 3D Butler itself."""
    return [(info, levels) for info, levels in files if not is_record_name(levels[-1])]


def flaw_of(files: Files) -> Flaw | None:
    if any(has_password(info) for info, _ in files):
        return Flaw.PASSWORD
    if not all(is_readable(info) for info, _ in files):
        return Flaw.PACKED
    return None if any(is_model_file(levels[-1]) for _, levels in files) else Flaw.NO_MODEL


def folder_around(files: Files) -> str | None:
    """ADD-63: the folder in the archive that holds all its files, as the first of them names it."""
    around = {levels[0].casefold() if len(levels) > 1 else None for _, levels in files}
    return files[0][1][0] if len(around) == 1 and None not in around else None


def safe_name(name: str) -> str:
    """ADD-68: a name for the disk, whatever the archive calls it."""
    try:
        return sanitize_name(name)
    except ValueError:
        return "unnamed"


@dataclass
class Archive:
    """ZIP-11: what a page says about an archive before it is unpacked in the library."""

    path: Path
    flaw: Flaw | None
    folder: str = ""  # the name for its own folder (ADD-63)
    files: list[list[str]] = field(default_factory=list)  # folders and names, without the folder around all of them
    size: int = 0  # bytes when unpacked
    download: bool = False  # from Thingiverse, with its folders (TDL-01)

    @property
    def name(self) -> str:
        return self.path.name

    @property
    def can_be_unpacked(self) -> bool:
        """ZIP-20: a model may also need an archive with other files only."""
        return bool(self.files) and self.flaw in (None, Flaw.NO_MODEL)

    @property
    def model_files(self) -> list[list[str]]:
        return [levels for levels in self.files if is_model_file(levels[-1])]

    @property
    def direct(self) -> bool:
        """ZIP-13: its folder becomes a model: there are model files directly in it, or it is a download from Thingiverse."""
        return self.download or any(len(levels) == 1 for levels in self.model_files)


def _is_download(source: zipfile.ZipFile, files: Files) -> bool:
    """TDL-01, as library.download_folder for an unpacked one; files: without the folder around them."""
    models = [levels for _, levels in files if is_model_file(levels[-1])]
    if any(len(levels) == 1 for levels in models) or not any(levels[0].casefold() == THINGIVERSE_MODELS for levels in models):
        return False
    for info, levels in files:
        if len(levels) == 1 and levels[0].lower().endswith(".txt") and info.file_size <= LARGEST[".txt"]:
            try:
                with source.open(info) as stream:
                    if read(levels[0], stream).file:
                        return True
            except (*DAMAGED, ValueError, OSError):
                continue
    return False


def look_into(path: Path) -> Archive:
    """Only reads the list of files, and the texts of a download from Thingiverse. Never raises."""
    try:
        with zipfile.ZipFile(path) as source:
            files = without_records(entries(source))
            around = folder_around(files) if files else None
            inner = [(info, levels[1:] if around else levels) for info, levels in files]
            download = _is_download(source, inner)
    except OSError:
        return Archive(path, Flaw.NOT_READ)
    except (*DAMAGED, ValueError):
        return Archive(path, Flaw.DAMAGED)
    return Archive(path, flaw_of(files), safe_name(around or path.stem), [levels for _, levels in inner],
                   sum(info.file_size for info, _ in files), download)
