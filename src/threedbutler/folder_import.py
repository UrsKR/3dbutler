"""Import folder: copy a single model folder from anywhere on the disk into the library.

SPEC-004 ADD-40 to ADD-47. The source folder is only read, never changed.
"""

import os
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path

from .filetypes import is_ignored, is_model_file, model_types_text
from .importer import ImportRejected, UploadedFile, import_model, plan_target, resolve_folder
from .library import FileEntry, check_root, list_files
from .naming import names_equal


@dataclass
class FolderPreview:
    """What an import would create (ADD-41)."""

    source: Path
    title: str
    category: str | None
    subcategory: str | None
    files: list[FileEntry]
    skipped_directories: list[str]
    target: Path
    category_is_new: bool
    subcategory_is_new: bool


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


def propose_categories(source: Path) -> tuple[str | None, str | None]:
    """ADD-42, Q-076: the names of the grandparent and parent directories."""
    names = [p.name.strip() for p in (source.parent.parent, source.parent)
             if p != p.parent and p.name.strip()]
    return (names[0] if names else None, names[1] if len(names) > 1 else None)


def _clean(value: str | None) -> str | None:
    return (value or "").strip() or None


def _values(source: Path, title, category, subcategory):
    """None means "use the proposal"; an empty string means "cleared by the user"."""
    proposed_category, proposed_subcategory = propose_categories(source)
    title = source.name.strip() if title is None else title.strip()
    category = proposed_category if category is None else _clean(category)
    subcategory = proposed_subcategory if subcategory is None else _clean(subcategory)
    return title, category, subcategory


def _exists_ignoring_case(parent: Path, name: str) -> bool:
    return parent.is_dir() and any(e.is_dir() and names_equal(e.name, name) for e in parent.iterdir())


def category_flags(root: Path, category: str | None, subcategory: str | None) -> tuple[bool, bool]:
    """Whether the category and subcategory would be created (shown as "new" in the preview)."""
    category_is_new = bool(category) and not _exists_ignoring_case(root, category)
    subcategory_is_new = bool(subcategory) and (
        category_is_new or not _exists_ignoring_case(resolve_folder(root, category), subcategory))
    return category_is_new, subcategory_is_new


def preview_folder(root: Path, source: Path, title: str | None = None, category: str | None = None,
                   subcategory: str | None = None, group_dir: Path | None = None) -> FolderPreview:
    """ADD-41, ADD-42: the proposal (or the user's values) and the resulting model directory."""
    check_root(root)
    entries = check_source(root, source)
    title, category, subcategory = _values(source, title, category, subcategory)
    if not title:
        raise ValueError("Please enter a title.")
    target, _ = plan_target(root, title, category, subcategory, group_dir)  # SPEC-035 MEM-04
    category_is_new, subcategory_is_new = (False, False) if group_dir else category_flags(root, category, subcategory)
    return FolderPreview(
        source=source, title=title, category=category, subcategory=subcategory,
        files=list_files(source),
        skipped_directories=[e.name for e in entries if e.is_dir()],
        target=target, category_is_new=category_is_new, subcategory_is_new=subcategory_is_new,
    )


def import_folder(root: Path, source: Path, title: str | None = None, category: str | None = None,
                  subcategory: str | None = None, keywords: list[str] | None = None,
                  group_dir: Path | None = None) -> Path:
    """ADD-43 to ADD-45: copy the files directly in source into a new model directory."""
    check_root(root)
    check_source(root, source)
    title, category, subcategory = _values(source, title, category, subcategory)
    with ExitStack() as stack:
        uploads = [UploadedFile(f.name, stack.enter_context((source / f.name).open("rb")))
                   for f in list_files(source)]
        return import_model(root, title, uploads, category=category, subcategory=subcategory,
                            keywords=keywords, group_dir=group_dir)
