"""Import folder: copy a single model folder from anywhere on the disk into the library.

SPEC-004 ADD-40 to ADD-47. The source folder is only read, never changed.
"""

import os
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path

from .category_paths import Level, WithPath, levels_of, propose_path, resolve_levels
from .filetypes import is_ignored, is_model_file, model_types_text
from .importer import ImportRejected, UploadedFile, import_model, plan_target
from .library import FileEntry, check_root, list_files


@dataclass
class FolderPreview(WithPath):
    """What an import would create (ADD-41); its category path (SPEC-048 DEP-06) and levels (DEP-13)."""

    source: Path
    title: str
    path: tuple[str, ...]
    files: list[FileEntry]
    skipped_directories: list[str]
    target: Path
    levels: list[Level]


def _is_inside(path: Path, root: Path) -> bool:
    path, root = path.resolve(), root.resolve()
    return path == root or path.is_relative_to(root)


def check_source(root: Path, source: Path) -> list[os.DirEntry]:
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
    if not any(e.is_file() and is_model_file(e.name) for e in entries):
        raise ImportRejected(f"The folder {source} contains no model file ({model_types_text()}) directly in it.")
    return entries


def values_of(source: Path, title, category, subcategory) -> tuple[str, tuple[str, ...]]:
    """The title and the category path. None for both category and subcategory means "use the proposal"
    (ADD-42, SPEC-048 DEP-12); an empty string means "cleared by the user". category may hold the whole path."""
    title = source.name.strip() if title is None else title.strip()
    if category is None and subcategory is None:
        return title, propose_path(source)
    return title, levels_of(category, subcategory)


def preview_folder(root: Path, source: Path, title: str | None = None, category: str | None = None,
                   subcategory: str | None = None, group_dir: Path | None = None) -> FolderPreview:
    """ADD-41, ADD-42: the proposal (or the user's values) and the resulting model directory."""
    check_root(root)
    entries = check_source(root, source)
    title, path = values_of(source, title, category, subcategory)
    if not title:
        raise ValueError("Please enter a title.")
    target, _ = plan_target(root, title, path, group_dir)  # SPEC-035 MEM-04
    return FolderPreview(
        source=source, title=title, path=path, files=list_files(source),
        skipped_directories=[e.name for e in entries if e.is_dir()],
        target=target, levels=[] if group_dir else resolve_levels(root, path),
    )


def import_folder(root: Path, source: Path, title: str | None = None, category: str | None = None,
                  subcategory: str | None = None, keywords: list[str] | None = None,
                  group_dir: Path | None = None) -> Path:
    """ADD-43 to ADD-45: copy the files directly in source into a new model directory."""
    check_root(root)
    check_source(root, source)
    title, path = values_of(source, title, category, subcategory)
    with ExitStack() as stack:
        uploads = [UploadedFile(f.name, stack.enter_context((source / f.name).open("rb")))
                   for f in list_files(source)]
        return import_model(root, title, uploads, category="/".join(path),
                            keywords=keywords, group_dir=group_dir)
