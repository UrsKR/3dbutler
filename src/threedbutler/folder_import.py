"""Add folder: copy a single model folder from anywhere on the disk into the library.

SPEC-004 ADD-40 to ADD-47. The source folder is only read, never changed.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from .category_paths import Level, WithPath, levels_of, propose_path, resolve_levels
from .filetypes import is_ignored, is_model_file, model_types_text
from .import_details import one_model, title_of
from .importer import Details, ImportRejected, UploadedFile, import_model, plan_target
from .library import FileEntry, all_model_files, check_root, model_files, model_folders
from .sidecar import SIDECAR_NAME
from .text import one_line


@dataclass
class FolderPreview(WithPath):
    """What an import would create (ADD-41); its category path (SPEC-048 DEP-06) and levels (DEP-13)."""

    source: Path
    title: str
    path: tuple[str, ...]
    files: list[FileEntry]
    skipped_directories: list[str]  # with a record of their own (SPEC-059 SUB-01)
    target: Path
    levels: list[Level]
    details: Details  # what it brings along (SPEC-050 CLN-17)


def typed_folder(text: str) -> str:
    """ADD-40: a typed or pasted path without spaces and quotes around it (Q-432)."""
    text = text.strip()
    if len(text) > 1 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1].strip()
    return text


def _is_inside(path: Path, root: Path) -> bool:
    path, root = path.resolve(), root.resolve()
    return path == root or path.is_relative_to(root)


def check_source(root: Path, source: Path, whole: bool = False) -> list[os.DirEntry]:
    """ADD-46: refuse unsuitable folders; returns the entries directly in the folder."""
    if not source.exists():
        raise ImportRejected(f"The folder {source} does not exist.")
    if not source.is_dir():
        raise ImportRejected(f"{source} is not a folder.")
    if _is_inside(source, root):
        raise ImportRejected(f"The folder {source} is inside the library. Only folders outside the "
                             "library can be imported.")
    try:
        with os.scandir(source) as scan:
            entries = sorted((e for e in scan if not is_ignored(e.name)), key=lambda e: e.name.casefold())
    except OSError as error:
        raise ImportRejected(f"The folder {source} cannot be read: {error.strerror or error}") from error
    if not whole and not any(e.is_file() and is_model_file(e.name) for e in entries):
        raise ImportRejected(f"The folder {source} contains no model file ({model_types_text()}) directly in it.")
    return entries


def values_of(source: Path, title, category, subcategory) -> tuple[str, tuple[str, ...]]:
    """The title and the category path. None for both category and subcategory means "use the proposal"
    (ADD-42, SPEC-048 DEP-12); an empty string means "cleared by the user". category may hold the whole path."""
    title = title_of(source) if title is None else one_line(title)  # SPEC-050 CLN-17
    if category is None and subcategory is None:
        return title, propose_path(source)
    return title, levels_of(category, subcategory)


def preview_folder(root: Path, source: Path, title: str | None = None, category: str | None = None,
                   subcategory: str | None = None, group_dir: Path | None = None) -> FolderPreview:
    """ADD-41, ADD-42: the proposal (or the user's values) and the resulting model directory."""
    check_root(root)
    check_source(root, source)
    title, path = values_of(source, title, category, subcategory)
    if not title:
        raise ValueError("Please enter a title.")
    target, _ = plan_target(root, title, path, group_dir)  # SPEC-035 MEM-04
    return FolderPreview(
        source=source, title=title, path=path, files=model_files(source),
        skipped_directories=model_folders(source)[1],
        target=target, levels=[] if group_dir else resolve_levels(root, path),
        details=one_model(source) if (source / SIDECAR_NAME).is_file() else Details(),
    )


def import_folder(root: Path, source: Path, title: str | None = None, category: str | None = None,
                  subcategory: str | None = None, keywords: list[str] | None = None,
                  group_dir: Path | None = None, whole: bool = False,
                  details: Details | None = None) -> Path:
    """ADD-43 to ADD-45, SPEC-059 SUB-08: copy the files of source and its sub-folders into a new model directory.
    whole: with the models inside; the folder needs no model file of its own (SPEC-050 "One model").
    details: what it brings along, otherwise read here (CLN-17); keywords are for a model without any."""
    check_root(root)
    check_source(root, source, whole)
    title, path = values_of(source, title, category, subcategory)
    uploads = [UploadedFile.from_model(source, f.name) for f in (all_model_files if whole else model_files)(source)]
    if details is None and (source / SIDECAR_NAME).is_file():
        details = one_model(source)
    return import_model(root, title, uploads, category="/".join(path), keywords=keywords, group_dir=group_dir,
                        details=details)
