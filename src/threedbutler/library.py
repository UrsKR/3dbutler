"""Reading the library from disk and the in-memory index.

SPEC-001 (reading part), SPEC-017 (categories derived from location),
SPEC-005 (search, filters, sorting). Reading never writes anything (LIB-12).
"""

import os
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path

from . import discovery
from .discovery import LABEL, AdoptionReport
from .filetypes import FileCategory, classify, filter_types, is_ignored, is_model_file, type_key
from .naming import names_equal, sanitize_name
from .sidecar import SIDECAR_NAME, ModelRecord, SidecarError, read_sidecar
from .text import plural


class LibraryNotFound(Exception):
    """The library root does not exist or is not a directory (LIB-11)."""

    def __init__(self, root: Path):
        super().__init__(f"Library not found: {root}")
        self.root = root


class ProblemKind(Enum):
    """In display order (SPEC-004 D-12). The first ones keep folders out of the library: NESTED (LIB-13),
    NEEDS_SORTING (CAT-08), ADOPTION_FAILED (ADD-07)."""

    NESTED = "Model folder inside another model folder, or containing one"
    NEEDS_SORTING = "Deeper than category / subcategory, needs sorting"
    ADOPTION_FAILED = "Could not be adopted"
    INVALID_SIDECAR = "Invalid sidecar file"
    DUPLICATE_ID = "Same id as another model (copied directory?)"
    LOOSE_FILES = "Files outside any model folder"
    ONLY_OTHER_FILES = "Folder with only other files, no FCStd, 3MF or STL"
    EMPTY_FOLDER = "Empty folder"
    ODD_NAME = "Folder name with leading or trailing spaces, or characters not allowed on other systems"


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
    candidates: list[Path] = field(default_factory=list)  # folders a rescan adopts (SPEC-004 ADD-02)
    not_adoptable: int = 0  # candidates reported as nested or too deep (ADD-07 a, b)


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


@dataclass
class _Folder:
    path: Path
    sidecar: bool
    model_files: int
    other_files: int
    subfolders: int


def _odd_name(name: str) -> bool:
    """ADD-07 (e): the name is not valid on all platforms as it is (LIB-05)."""
    try:
        return sanitize_name(name) != name
    except ValueError:
        return True


def scan_library(root: Path) -> ScanResult:
    """Read the library: models (directories with a sidecar), candidates for adoption (directories with
    model files but no sidecar, SPEC-004 ADD-01, ADD-02) and everything to report (ADD-07). Only reads."""
    check_root(root)
    folders: list[_Folder] = []
    for current, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not is_ignored(d))
        visible = [f for f in files if not is_ignored(f) and f != SIDECAR_NAME]
        count = sum(1 for f in visible if is_model_file(f))
        folders.append(_Folder(Path(current), SIDECAR_NAME in files, count, len(visible) - count, len(dirs)))

    result = ScanResult()
    models = {f.path for f in folders if f.path != root and f.sidecar}
    units = models | {f.path for f in folders if f.path != root and f.model_files}  # models and candidates
    around: set[Path] = set()  # folders that contain a model or candidate
    for unit in units:
        around.update(p for p in unit.parents if p != root and p.is_relative_to(root))

    def inside(path: Path, outer: set[Path]) -> bool:
        return any(p in outer for p in path.parents if p.is_relative_to(root) and p != root)

    seen_ids: dict[str, Path] = {}
    for folder in folders:
        path = folder.path
        if path == root:
            if folder.model_files or folder.other_files:
                result.problems.append(Problem(ProblemKind.LOOSE_FILES, path,
                                               plural(folder.model_files + folder.other_files, "file")))
            continue
        # LIB-13: a model counts as nested only inside another model, a candidate inside either
        if inside(path, models if folder.sidecar else units):
            if folder.sidecar or folder.model_files:
                result.problems.append(Problem(ProblemKind.NESTED, path, "" if folder.sidecar else "not adopted"))
                result.not_adoptable += not folder.sidecar
            continue  # anything else in a model folder belongs to the model
        if _odd_name(path.name):
            result.problems.append(Problem(ProblemKind.ODD_NAME, path))
        if folder.sidecar:
            if len(path.relative_to(root).parts) > 3:
                result.problems.append(Problem(ProblemKind.NEEDS_SORTING, path))
                continue
            try:
                record = read_sidecar(path)
            except SidecarError as error:
                result.problems.append(Problem(ProblemKind.INVALID_SIDECAR, path, str(error)))
                continue
            if record.id in seen_ids:
                result.problems.append(Problem(ProblemKind.DUPLICATE_ID, path, str(seen_ids[record.id])))
                continue
            seen_ids[record.id] = path
            result.models.append(make_entry(root, path, record))
        elif folder.model_files:
            if path in around:  # LIB-13
                result.problems.append(Problem(ProblemKind.NESTED, path, "not adopted"))
                result.not_adoptable += 1
            elif len(path.relative_to(root).parts) > 3:  # CAT-08
                result.problems.append(Problem(ProblemKind.NEEDS_SORTING, path, "not adopted"))
                result.not_adoptable += 1
            else:
                result.candidates.append(path)
        elif folder.other_files:
            kind = ProblemKind.LOOSE_FILES if folder.subfolders else ProblemKind.ONLY_OTHER_FILES
            result.problems.append(Problem(kind, path, plural(folder.other_files, "file")))
        elif not folder.subfolders:
            result.problems.append(Problem(ProblemKind.EMPTY_FOLDER, path))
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


_KIND_ORDER = {kind: index for index, kind in enumerate(ProblemKind)}


class Library:
    """In-memory index of one library root, rebuilt on refresh (ADR-0001 amendment)."""

    def __init__(self, root: Path):
        self.root = root
        self.models: list[ModelEntry] = []
        self.problems: list[Problem] = []
        self.refresh()

    def refresh(self, adopt: bool = False) -> AdoptionReport:
        """Read the library again. With adopt (only the rescan button, SPEC-004 ADD-01), new model folders
        that can be adopted get a sidecar first (ADD-03)."""
        result = scan_library(self.root)
        report = AdoptionReport(not_adoptable=result.not_adoptable)
        if adopt and result.candidates:
            spelling = {k.casefold(): k for m in result.models for k in m.record.keywords}
            label = spelling.get(LABEL.casefold(), LABEL)  # KEY-04a
            for directory in result.candidates:
                try:
                    report.adopted.append(discovery.adopt(directory, label).id)
                except (OSError, ValueError) as error:
                    reason = error.strerror if isinstance(error, OSError) and error.strerror else str(error)
                    report.failed.append(Problem(ProblemKind.ADOPTION_FAILED, directory, reason))
            result = scan_library(self.root)
        self.models = sorted(result.models, key=lambda m: _sort_key(m.record.title))
        self.problems = sorted([*report.failed, *result.problems], key=lambda p: _KIND_ORDER[p.kind])
        self._by_id = {m.record.id: m for m in self.models}
        return report

    def problem_groups(self) -> list[tuple[ProblemKind, list[Problem]]]:
        """D-12: problems grouped by reason, in the order of ProblemKind."""
        groups: dict[ProblemKind, list[Problem]] = {}
        for problem in self.problems:
            groups.setdefault(problem.kind, []).append(problem)
        return list(groups.items())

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
               without_category: bool = False, without_subcategory: bool = False,
               ids: set[str] | None = None) -> list[ModelEntry]:
        needle = (text or "").strip().casefold()
        wanted = [k.strip().casefold() for k in keywords or [] if k.strip()]
        types = {t.strip().casefold() for t in file_types or [] if t.strip()}
        found = []
        for model in self.models:
            if ids is not None and model.record.id not in ids:  # SPEC-004 ADD-09
                continue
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
