"""Bulk import: copy every model folder below a source folder into the library (SPEC-004 ADD-20 to ADD-25,
ADD-27, ADD-28; Q-119 option B), and groups (SPEC-014 GRP-28 to GRP-31). The source is only read."""

import os
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from .filetypes import is_ignored, is_model_file
from .folder_import import import_folder, propose_categories
from .group_import import GroupMember, import_group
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
class BulkGroup:
    """A group in the list (GRP-29), or the whole list as one group (GRP-28, relative: the source folder's name)."""

    source: Path
    relative: str
    title: str
    category: str | None
    subcategory: str | None
    files: int  # the group's own files
    members: list[GroupMember]
    target: Path


@dataclass
class BulkPreview:
    source: Path
    candidates: list[BulkCandidate]
    skipped: list[tuple[str, str]]  # (relative path, reason)
    groups: list[BulkGroup] = field(default_factory=list)  # GRP-29
    group_offered: bool = False  # GRP-28: every listed folder lies directly in the source
    as_group: BulkGroup | None = None  # GRP-28, when chosen

    @property
    def rows(self) -> list:
        """Models and groups, in the order of their paths."""
        return sorted([*self.candidates, *self.groups], key=lambda r: r.relative.casefold())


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


def _files(directory: Path) -> int:
    return sum(1 for p in directory.iterdir() if p.is_file() and not is_ignored(p.name))


def preview_bulk(root: Path, source: Path, category: str | None = None, subcategory: str | None = None,
                 as_group: bool = False, title: str | None = None) -> BulkPreview:
    """ADD-21, ADD-23: every folder with model files directly in it; category and subcategory from the path
    relative to the source, or from the one setting for all (Q-119 B). GRP-29: a folder at the third level
    with model folders directly in it is a group. GRP-28: with as_group, title, category and subcategory are
    the group's (None: proposed as in ADD-42). Only reads."""
    check_root(root)
    check_bulk_source(root, source)
    group_values = (title, category, subcategory)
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

    def depth(path: Path) -> int:
        return len(path.relative_to(source).parts)

    def parents(path: Path) -> list[Path]:
        return [p for p in path.parents if p.is_relative_to(source)]

    group_dirs = {p.parent for p in found if p != source and p.parent != source and depth(p.parent) == 3}  # GRP-29
    first = set(found) - group_dirs
    group_dirs = {g for g in group_dirs if not any(p in first for p in parents(g))}  # LIB-13
    units = set(found) - group_dirs  # a group's own files do not make it a model (G-3)
    around = {p for path in units for p in parents(path)}  # contain another
    candidates, skipped = [], []
    members: dict[Path, list[GroupMember]] = {g: [] for g in group_dirs}
    for path in units:
        files = found[path]
        relative = path.relative_to(source)
        name = relative.as_posix() if relative.parts else "."
        if path in around or any(p in units for p in parents(path)):
            skipped.append((name, NESTED))
            continue
        if path.parent in group_dirs:
            members[path.parent].append(GroupMember(path, path.name, files))
            continue
        if len(relative.parts) > 3:
            skipped.append((name, TOO_DEEP))
            continue
        folders = [p.strip() or None for p in relative.parts[:-1]]
        cat, sub = (category, subcategory) if category else (
            folders[0] if folders else None, folders[1] if len(folders) > 1 else None)
        title_ = path.name.strip()
        target, _ = plan_target(root, title_, cat, sub)
        candidates.append(BulkCandidate(path, name, title_, cat, sub, files, target))
    groups = []
    for group_dir, group_members in members.items():
        relative = group_dir.relative_to(source)
        if not group_members:
            skipped.append((relative.as_posix(), NESTED))
            continue
        folders = [p.strip() or None for p in relative.parts[:-1]]
        cat, sub = (category, subcategory) if category else (folders[0], folders[1])
        target, _ = plan_target(root, group_dir.name.strip(), cat, sub)
        group_members.sort(key=lambda m: m.name.casefold())
        groups.append(BulkGroup(group_dir, relative.as_posix(), group_dir.name.strip(), cat, sub,
                                _files(group_dir), group_members, target))
    candidates.sort(key=lambda c: c.relative.casefold())
    groups.sort(key=lambda g: g.relative.casefold())
    skipped.sort(key=lambda s: s[0].casefold())
    preview = BulkPreview(source, candidates, skipped, groups)
    preview.group_offered = bool(candidates) and not groups and all(
        len(Path(c.relative).parts) == 1 and c.relative != "." for c in candidates)
    if as_group and preview.group_offered:
        preview.as_group = _as_group(root, source, candidates, *group_values)
    return preview


def _as_group(root: Path, source: Path, candidates: list[BulkCandidate], title: str | None,
              category: str | None, subcategory: str | None) -> BulkGroup:
    """GRP-28: the listed folders as members of one group named after the source; None means proposed."""
    proposed_category, proposed_subcategory = propose_categories(source)
    title = source.name.strip() if title is None else title.strip()
    category = proposed_category if category is None else (category.strip() or None)
    subcategory = proposed_subcategory if subcategory is None else (subcategory.strip() or None)
    if not title:
        raise ValueError("Please enter a title.")
    if subcategory and not category:
        raise ImportRejected("A subcategory needs a category.")
    target, _ = plan_target(root, title, category, subcategory)
    members = [GroupMember(c.source, c.source.name, c.files) for c in candidates]
    return BulkGroup(source, source.name, title, category, subcategory, _files(source), members, target)


@dataclass
class BulkJob:
    """One bulk import; run() copies the folders one after another (ADD-23, ADD-24, ADD-28)."""

    root: Path
    candidates: list  # BulkCandidate and BulkGroup (GRP-31)
    label: str  # ADD-27
    on_imported: Callable[[Path], None] | None = None
    skipped: list[tuple[str, str]] = field(default_factory=list)  # from the preview
    not_selected: int = 0
    total: int = 0
    done: int = 0
    current: str | None = None
    imported: list[tuple[str, Path]] = field(default_factory=list)  # (relative, new model folder)
    errors: list[tuple[str, str]] = field(default_factory=list)  # (relative, message)
    imported_groups: list[tuple[str, Path, int]] = field(default_factory=list)  # (relative, folder, members)
    finished: bool = False

    def __post_init__(self):
        self.total = len(self.candidates)

    def run(self) -> None:
        for candidate in self.candidates:
            self.current = candidate.relative
            group = isinstance(candidate, BulkGroup)
            try:
                if group:  # GRP-30
                    directory = import_group(self.root, candidate.source, candidate.title, candidate.category,
                                             candidate.subcategory, label=self.label,
                                             members=[m.source for m in candidate.members])
                else:
                    directory = import_folder(self.root, candidate.source, candidate.title,
                                              candidate.category or "", candidate.subcategory or "",
                                              keywords=[self.label])
            except (OSError, ValueError) as error:  # ADD-24: report and go on
                reason = error.strerror if isinstance(error, OSError) and error.strerror else str(error)
                self.errors.append((candidate.relative, reason))
            else:
                if group:
                    self.imported_groups.append((candidate.relative, directory, len(candidate.members)))
                else:
                    self.imported.append((candidate.relative, directory))
                if self.on_imported:
                    self.on_imported(directory)
            self.done += 1
        self.current = None
        self.finished = True
