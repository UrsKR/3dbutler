"""Add folder: copy a single model folder from anywhere on the disk into the library.

ADD-11, ADD-13, ADD-40, ADD-45 to ADD-47, DEP-12. The source folder is only read, never changed.
"""

import os
from dataclasses import dataclass, replace
from pathlib import Path

from .category_paths import Level, WithPath, parse_levels, propose_path, resolve_levels
from .download_details import THINGIVERSE_IMAGES, read_beside
from .filetypes import is_ignored, is_model_file, model_types_text
from .import_details import one_model, title_of
from .importer import Details, ImportRejected, UploadedFile, import_model, plan_target
from .library import (
    FileEntry,
    all_model_files,
    check_root,
    download_folder,
    model_files,
    model_folders,
)
from .sidecar import SIDECAR_NAME
from .text import one_line


@dataclass
class FolderPreview(WithPath):
    """What an import would create (DLG-31); its category path (DEP-06) and levels (DEP-13)."""

    source: Path
    title: str
    path: tuple[str, ...]
    files: list[FileEntry]
    skipped_directories: list[str]  # with a record of their own (SUB-01)
    target: Path
    levels: list[Level]
    details: Details  # what it brings along (CLN-17)

    @property
    def copies(self) -> list[FileEntry]:
        """The files with their places in the new model."""
        places = new_places(self.source, [f.name for f in self.files])
        return [replace(f, name=place) for f, place in zip(self.files, places, strict=True)]


def typed_folder(text: str) -> str:
    """ADD-40: a typed or pasted path without spaces and quotes around it (Q-432)."""
    text = text.strip()
    if len(text) > 1 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1].strip()
    return text


def new_places(source: Path, names: list[str]) -> list[str]:
    """TDL-04, TDL-05: where these files of a folder go in the new model: the same place, except for a download from
    Thingiverse."""
    download = download_folder(source)
    if download is None:
        return names

    def place(name: str) -> str:
        top, _, rest = name.partition("/")
        if rest and top == download:
            return rest
        return f"{THINGIVERSE_IMAGES}/{rest}" if rest and top.casefold() == THINGIVERSE_IMAGES else name
    return [place(name) for name in names]


def uploads_of(source: Path, names: list[str]) -> list[UploadedFile]:
    return [UploadedFile.from_model(source, name, place) for name, place in zip(names, new_places(source, names), strict=True)]


def _is_inside(path: Path, root: Path) -> bool:
    path, root = path.resolve(), root.resolve()
    return path == root or path.is_relative_to(root)


def check_source(root: Path, source: Path, whole: bool = False) -> list[os.DirEntry]:
    """ADD-46: refuse unsuitable folders; returns the entries directly in the folder."""
    if not source.exists():
        raise ImportRejected(f"{source} does not exist.")
    if not source.is_dir():
        raise ImportRejected(f"{source} is neither a folder nor a ZIP archive.")
    if _is_inside(source, root):
        raise ImportRejected(f"The folder {source} is inside the library. Only folders outside the "
                             "library can be imported.")
    try:
        with os.scandir(source) as scan:
            entries = sorted((e for e in scan if not is_ignored(e.name)), key=lambda e: e.name.casefold())
    except OSError as error:
        raise ImportRejected(f"The folder {source} cannot be read: {error.strerror or error}") from error
    if not whole and not any(e.is_file() and is_model_file(e.name) for e in entries) and not download_folder(source):
        raise ImportRejected(f"The folder {source} contains no model file ({model_types_text()}) directly in it.")
    return entries


def values_of(source: Path, title, category) -> tuple[str, tuple[str, ...]]:
    """The title and the category path. None means "use the proposal" (DEP-12), an empty string
    "cleared by the user"."""
    title = title_of(source) if title is None else one_line(title)  # CLN-17
    if category is None:
        return title, propose_path(source)
    return title, parse_levels(category)


def preview_folder(root: Path, source: Path, title: str | None = None, category: str | None = None,
                   group_dir: Path | None = None) -> FolderPreview:
    """DLG-31, DEP-12: the proposal (or the user's values) and the resulting model directory."""
    check_root(root)
    check_source(root, source)
    title, path = values_of(source, title, category)
    if not title:
        raise ValueError("Please enter a title.")
    target, _ = plan_target(root, title, path, group_dir)  # DLG-23
    return FolderPreview(
        source=source, title=title, path=path, files=model_files(source),
        skipped_directories=model_folders(source)[1],
        target=target, levels=[] if group_dir else resolve_levels(root, path),
        details=one_model(source) if (source / SIDECAR_NAME).is_file() else Details(found=read_beside(source)),
    )


def import_folder(root: Path, source: Path, title: str | None = None, category: str | None = None,
                  keywords: list[str] | None = None, group_dir: Path | None = None, whole: bool = False,
                  details: Details | None = None) -> Path:
    """ADD-06, ADD-11, ADD-13, ADD-45, SUB-08: copy the files of source and its sub-folders into a new model directory.
    whole: with the models inside; the folder needs no model file of its own ("One model", CLN-10).
    details: what it brings along, otherwise read here (CLN-17); keywords are for a model without any."""
    check_root(root)
    check_source(root, source, whole)
    title, path = values_of(source, title, category)
    uploads = uploads_of(source, [f.name for f in (all_model_files if whole else model_files)(source)])
    if details is None:
        details = one_model(source) if (source / SIDECAR_NAME).is_file() else Details(found=read_beside(source))
    return import_model(root, title, uploads, category="/".join(path), keywords=keywords, group_dir=group_dir,
                        details=details)
