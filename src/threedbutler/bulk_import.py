"""Bulk import: copy every model folder below a source folder into the library (SPEC-004 ADD-20 to ADD-25,
ADD-27, ADD-28; Q-119 option B). The source is only read, never changed."""

import os
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from .filetypes import is_ignored, is_model_file
from .folder_import import import_folder
from .importer import ImportRejected, plan_target
from .library import check_root

NESTED = "model folder inside another model folder, or containing one"  # ADD-02, LIB-13
TOO_DEEP = "deeper than category / subcategory"  # CAT-08


@dataclass
class BulkCandidate:
    source: Path
    relative: str  # "." for the source folder itself
    title: str
    category: str | None
    subcategory: str | None
    files: int
    target: Path


@dataclass
class BulkPreview:
    source: Path
    candidates: list[BulkCandidate]
    skipped: list[tuple[str, str]]  # (relative path, reason)


def _inside(path: Path, other: Path) -> bool:
    path, other = path.resolve(), other.resolve()
    return path == other or path.is_relative_to(other)


def check_bulk_source(root: Path, source: Path) -> None:
    """ADD-25, and the reverse: a source containing the library would copy the library into itself."""
    if not source.exists():
        raise ImportRejected(f"The folder {source} does not exist.")
    if not source.is_dir():
        raise ImportRejected(f"{source} is not a folder.")
    if _inside(source, root):
        raise ImportRejected(f"The folder {source} is inside the library. Put new folders into the library "
                             "with the file manager and rescan the library instead.")
    if _inside(root, source):
        raise ImportRejected(f"The folder {source} contains the library. Choose a folder outside the library.")


def preview_bulk(root: Path, source: Path, category: str | None = None,
                 subcategory: str | None = None) -> BulkPreview:
    """ADD-21, ADD-23: every folder with model files directly in it; category and subcategory from the path
    relative to the source, or from the one setting for all (Q-119 B). Only reads."""
    check_root(root)
    check_bulk_source(root, source)
    category = (category or "").strip() or None
    subcategory = (subcategory or "").strip() or None
    if subcategory and not category:
        raise ImportRejected("A subcategory needs a category.")
    found: dict[Path, int] = {}
    for current, dirs, files in os.walk(source):
        dirs[:] = [d for d in dirs if not is_ignored(d)]
        count = sum(1 for f in files if not is_ignored(f) and is_model_file(f))
        if count:
            found[Path(current)] = sum(1 for f in files if not is_ignored(f))
    around = {p for path in found for p in path.parents if p.is_relative_to(source)}  # contain another
    candidates, skipped = [], []
    for path, files in found.items():
        relative = path.relative_to(source)
        name = relative.as_posix() if relative.parts else "."
        if path in around or any(p in found for p in path.parents if p.is_relative_to(source)):
            skipped.append((name, NESTED))
            continue
        if len(relative.parts) > 3:
            skipped.append((name, TOO_DEEP))
            continue
        folders = [p.strip() or None for p in relative.parts[:-1]]
        cat, sub = (category, subcategory) if category else (
            folders[0] if folders else None, folders[1] if len(folders) > 1 else None)
        title = path.name.strip()
        target, _ = plan_target(root, title, cat, sub)
        candidates.append(BulkCandidate(path, name, title, cat, sub, files, target))
    candidates.sort(key=lambda c: c.relative.casefold())
    skipped.sort(key=lambda s: s[0].casefold())
    return BulkPreview(source, candidates, skipped)


@dataclass
class BulkJob:
    """One bulk import; run() copies the folders one after another (ADD-23, ADD-24, ADD-28)."""

    root: Path
    candidates: list[BulkCandidate]
    label: str  # ADD-27
    on_imported: Callable[[Path], None] | None = None
    skipped: list[tuple[str, str]] = field(default_factory=list)  # from the preview
    not_selected: int = 0
    total: int = 0
    done: int = 0
    current: str | None = None
    imported: list[tuple[str, Path]] = field(default_factory=list)  # (relative, new model folder)
    errors: list[tuple[str, str]] = field(default_factory=list)  # (relative, message)
    finished: bool = False

    def __post_init__(self):
        self.total = len(self.candidates)

    def run(self) -> None:
        for candidate in self.candidates:
            self.current = candidate.relative
            try:
                directory = import_folder(self.root, candidate.source, candidate.title, candidate.category or "",
                                          candidate.subcategory or "", keywords=[self.label])
            except (OSError, ValueError) as error:  # ADD-24: report and go on
                reason = error.strerror if isinstance(error, OSError) and error.strerror else str(error)
                self.errors.append((candidate.relative, reason))
            else:
                self.imported.append((candidate.relative, directory))
                if self.on_imported:
                    self.on_imported(directory)
            self.done += 1
        self.current = None
        self.finished = True
