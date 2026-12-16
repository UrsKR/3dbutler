"""Reading the library from disk and the in-memory index.

SPEC-001 (reading part), SPEC-017 (categories derived from location),
SPEC-005 (search, filters, sorting). Reading never writes anything (LIB-12).
"""

import os
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path

from .filetypes import FileCategory, classify, filter_types, is_ignored, type_key
from .naming import names_equal
from .sidecar import SIDECAR_NAME, ModelRecord, SidecarError, read_sidecar


class LibraryNotFound(Exception):
    """The library root does not exist or is not a directory (LIB-11)."""

    def __init__(self, root: Path):
        super().__init__(f"Library not found: {root}")
        self.root = root


class ProblemKind(Enum):
    INVALID_SIDECAR = "invalid sidecar file"
    NEEDS_SORTING = "deeper than category / subcategory, needs sorting"
    NESTED = "model directory inside another model directory"
    DUPLICATE_ID = "same id as another model (copied directory?)"


@dataclass
class Problem:
    kind: ProblemKind
    path: Path
    detail: str = ""


@dataclass
class FileEntry:
    name: str
    category: FileCategory
    size: int
    modified: datetime


OTHER_FILES = "other"  # file type filter key for other files (OTH-06)
OTHER_FILES_LABEL = "Other files"


@dataclass
class ModelEntry:
    record: ModelRecord
    directory: Path
    category: str | None
    subcategory: str | None
    files: list[FileEntry]

    @property
    def location(self) -> str:
        return " / ".join(p for p in (self.category, self.subcategory) if p)

    @property
    def type_keys(self) -> list[str]:
        """Supported file types present in this model, in registry order."""
        present = {type_key(f.name) for f in self.files} - {None}
        return [key for key, _ in filter_types() if key in present]

    @property
    def filter_keys(self) -> set[str]:
        """Keys this model matches in the file type filter, including OTHER_FILES (OTH-06)."""
        keys = set(self.type_keys)
        if any(f.category is FileCategory.OTHER for f in self.files):
            keys.add(OTHER_FILES)
        return keys


@dataclass
class ScanResult:
    models: list[ModelEntry] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)


def check_root(root: Path) -> None:
    if not root.is_dir():
        raise LibraryNotFound(root)


def list_files(directory: Path) -> list[FileEntry]:
    """Files directly in a model directory, without sidecar and hidden files (FIL-03)."""
    entries = []
    for entry in os.scandir(directory):
        if not entry.is_file() or entry.name == SIDECAR_NAME or is_ignored(entry.name):
            continue
        stat = entry.stat()
        entries.append(FileEntry(
            name=entry.name,
            category=classify(entry.name),
            size=stat.st_size,
            modified=datetime.fromtimestamp(stat.st_mtime, UTC),
        ))
    return sorted(entries, key=lambda f: f.name.casefold())


def scan_library(root: Path) -> ScanResult:
    """Find all model directories (directories with a sidecar) below root."""
    check_root(root)
    result = ScanResult()
    seen_ids: dict[str, Path] = {}
    model_dirs: list[Path] = []

    for current, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not is_ignored(d))
        if SIDECAR_NAME not in files:
            continue
        directory = Path(current)
        if directory == root:
            continue  # the root itself is never a model
        if any(directory.is_relative_to(outer) for outer in model_dirs):
            result.problems.append(Problem(ProblemKind.NESTED, directory))
            continue
        model_dirs.append(directory)
        parts = directory.relative_to(root).parts
        if len(parts) > 3:
            result.problems.append(Problem(ProblemKind.NEEDS_SORTING, directory))
            continue
        try:
            record = read_sidecar(directory)
        except SidecarError as error:
            result.problems.append(Problem(ProblemKind.INVALID_SIDECAR, directory, str(error)))
            continue
        if record.id in seen_ids:
            result.problems.append(Problem(ProblemKind.DUPLICATE_ID, directory, str(seen_ids[record.id])))
            continue
        seen_ids[record.id] = directory
        result.models.append(make_entry(root, directory, record))
    return result


def make_entry(root: Path, directory: Path, record: ModelRecord) -> ModelEntry:
    """Index entry for a model directory; category and subcategory from its location (CAT-01)."""
    folders = [p.strip() for p in directory.relative_to(root).parts[:-1]]
    return ModelEntry(
        record=record,
        directory=directory,
        category=folders[0] if len(folders) > 0 else None,
        subcategory=folders[1] if len(folders) > 1 else None,
        files=list_files(directory),
    )


# --- index -------------------------------------------------------------------------------

@dataclass
class SubcategoryCount:
    name: str
    count: int


@dataclass
class CategoryCount:
    name: str
    count: int
    subcategories: list[SubcategoryCount]
    without_subcategory: int = 0


@dataclass
class CategoryTree:
    categories: list[CategoryCount]
    uncategorized: int


def _sort_key(text: str) -> str:
    return text.casefold()


def _matches_text(model: ModelEntry, needle: str) -> bool:
    record = model.record
    haystack = [record.title, record.creator_name, record.description,
                model.category, model.subcategory, *record.keywords]
    return any(needle in value.casefold() for value in haystack if value)


class Library:
    """In-memory index of one library root, rebuilt on refresh (ADR-0001 amendment)."""

    def __init__(self, root: Path):
        self.root = root
        self.models: list[ModelEntry] = []
        self.problems: list[Problem] = []
        self.refresh()

    def refresh(self) -> None:
        result = scan_library(self.root)
        self.models = sorted(result.models, key=lambda m: _sort_key(m.record.title))
        self.problems = result.problems
        self._by_id = {m.record.id: m for m in self.models}

    def add(self, directory: Path) -> ModelEntry:
        """Add a new or changed model directory to the index without scanning the library (ADD-47).

        An existing entry with the same id is replaced.
        """
        entry = make_entry(self.root, directory, read_sidecar(directory))
        others = [m for m in self.models if m.record.id != entry.record.id]
        self.models = sorted([*others, entry], key=lambda m: _sort_key(m.record.title))
        self._by_id[entry.record.id] = entry
        return entry

    def remove(self, model_id: str) -> None:
        """A model deleted by 3DButler leaves the index without a scan (SPEC-029 TRS-02)."""
        self.models = [m for m in self.models if m.record.id != model_id]
        self._by_id.pop(model_id, None)

    def get(self, model_id: str) -> ModelEntry | None:
        return self._by_id.get(model_id)

    def search(self, text: str = "", keywords: list[str] | None = None, category: str | None = None,
               subcategory: str | None = None, sort: str = "title", file_types: list[str] | None = None,
               without_category: bool = False, without_subcategory: bool = False) -> list[ModelEntry]:
        needle = (text or "").strip().casefold()
        wanted = [k.strip().casefold() for k in keywords or [] if k.strip()]
        types = {t.strip().casefold() for t in file_types or [] if t.strip()}
        found = []
        for model in self.models:
            if without_category and model.category:
                continue
            if without_subcategory and model.subcategory:
                continue
            if types and not types & model.filter_keys:  # one of the selected types (Q-058)
                continue
            if needle and not _matches_text(model, needle):
                continue
            own = {k.casefold() for k in model.record.keywords}
            if any(k not in own for k in wanted):
                continue
            if category and not (model.category and names_equal(model.category, category)):
                continue
            if subcategory and not (model.subcategory and names_equal(model.subcategory, subcategory)):
                continue
            found.append(model)
        if sort == "added":
            found.sort(key=lambda m: m.record.created_at, reverse=True)
        elif sort == "modified":
            found.sort(key=lambda m: m.record.updated_at, reverse=True)
        return found

    def category_tree(self) -> CategoryTree:
        categories: dict[str, dict] = {}
        uncategorized = 0
        for model in self.models:
            if not model.category:
                uncategorized += 1
                continue
            entry = categories.setdefault(model.category.casefold(), {"name": model.category, "count": 0, "subs": {}})
            entry["count"] += 1
            if not model.subcategory:
                entry["direct"] = entry.get("direct", 0) + 1
            if model.subcategory:
                sub = entry["subs"].setdefault(model.subcategory.casefold(), [model.subcategory, 0])
                sub[1] += 1
        tree = [
            CategoryCount(c["name"], c["count"],
                          [SubcategoryCount(n, k) for n, k in sorted(c["subs"].values(), key=lambda s: _sort_key(s[0]))],
                          c.get("direct", 0))
            for c in sorted(categories.values(), key=lambda c: _sort_key(c["name"]))
        ]
        return CategoryTree(tree, uncategorized)

    def file_type_counts(self) -> list[tuple[str, str, int]]:
        """(key, label, number of models) for the file type filter (OVR-08)."""
        offered = [*filter_types(), (OTHER_FILES, OTHER_FILES_LABEL)]  # OTH-06: other files last
        return [(key, label, sum(1 for m in self.models if key in m.filter_keys)) for key, label in offered]

    def keyword_counts(self) -> list[tuple[str, int]]:
        """Ordinary keywords in use; the spelling first met is kept (KEY-02)."""
        counts: dict[str, list] = {}
        for model in self.models:
            for keyword in model.record.keywords:
                entry = counts.setdefault(keyword.casefold(), [keyword, 0])
                entry[1] += 1
        return [(name, count) for name, count in sorted(counts.values(), key=lambda e: _sort_key(e[0]))]

    def model_keywords(self, model: ModelEntry) -> list[tuple[str, str]]:
        """Keywords of a model including category and subcategory, marked (CAT-11)."""
        marked = []
        if model.category:
            marked.append((model.category, "category"))
        if model.subcategory:
            marked.append((model.subcategory, "subcategory"))
        marked.extend((k, "keyword") for k in model.record.keywords)
        return marked
