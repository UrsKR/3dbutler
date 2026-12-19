"""Reading the library from disk and the in-memory index.

SPEC-001 (reading part), SPEC-017 (categories derived from location),
SPEC-005 (search, filters, sorting). Reading never writes anything (LIB-12).
"""

import os
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path

from . import discovery, groups
from .creators import is_own_creation
from .discovery import LABEL, AdoptionReport
from .filetypes import (
    FileCategory,
    classify,
    filter_types,
    is_ignored,
    is_model_file,
    model_types_text,
    type_key,
)
from .groups import GROUP_RECORD_NAME, GroupRecord, read_group_record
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
    NESTED_GROUP = "Group folder inside a group or model folder"  # SPEC-014 GRP-10, Q-115
    NEEDS_SORTING = "Deeper than category / subcategory, needs sorting"
    ADOPTION_FAILED = "Could not be adopted"
    INVALID_SIDECAR = "Invalid sidecar file"
    DUPLICATE_ID = "Same id as another model (copied directory?)"
    GROUP_WITHOUT_MEMBERS = "Group without members"  # SPEC-014 GRP-26
    LOOSE_FILES = "Files outside any model folder"
    ONLY_OTHER_FILES = f"Folder with only other files, no {model_types_text()}"
    EMPTY_FOLDER = "Empty folder"
    ODD_NAME = "Folder name with leading or trailing spaces, or characters not allowed on other systems"


CREATE_MODELS = "create-models"  # SPEC-041 FIX-01
DELETE_FOLDER = "delete-folder"  # SPEC-041 FIX-02


@dataclass
class Problem:
    kind: ProblemKind
    path: Path
    detail: str = ""
    fix: str = ""  # SPEC-041: the fix the problems list offers: CREATE_MODELS, DELETE_FOLDER or none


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
    group: str | None = None  # id of the group the model is a member of (SPEC-014 GRP-10)
    is_group = False

    @property
    def location(self) -> str:
        return " / ".join(p for p in (self.category, self.subcategory) if p)

    # What the overview shows and searches; a group offers the same (SPEC-014 GRP-04).
    @property
    def id(self) -> str:
        return self.record.id

    @property
    def url(self) -> str:
        return f"/models/{self.record.id}"

    @property
    def title(self) -> str:
        return self.record.title

    @property
    def keywords(self) -> list[str]:
        return self.record.keywords

    @property
    def created_at(self) -> str:
        return self.record.created_at

    @property
    def updated_at(self) -> str:
        return self.record.updated_at

    @property
    def search_texts(self) -> list[str]:
        record = self.record
        return [t for t in (record.title, record.creator_name, record.description, self.category,
                            self.subcategory, *record.keywords) if t]

    @property
    def is_own_creation(self) -> bool:
        """SPEC-031 OWN-01: the creator is the reserved value."""
        return is_own_creation(self.record.creator_name)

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
class GroupEntry:
    """A group folder (SPEC-014 GRP-01); its members are models (Q-127)."""

    record: GroupRecord
    directory: Path
    category: str | None
    subcategory: str | None
    files: list[FileEntry]  # the group's own files
    members: list[str] = field(default_factory=list)  # model ids
    member_models: list["ModelEntry"] = field(default_factory=list)  # in title order, kept by the Library
    is_group = True

    @property
    def location(self) -> str:
        return " / ".join(p for p in (self.category, self.subcategory) if p)

    # GRP-04: the card of a group; search and filters see the group and its members together.
    @property
    def id(self) -> str:
        return self.record.id

    @property
    def url(self) -> str:
        return f"/groups/{self.record.id}"

    @property
    def title(self) -> str:
        return self.record.title

    @property
    def keywords(self) -> list[str]:
        """The keywords of the members (Q-127: a group has none of its own)."""
        seen: dict[str, str] = {}
        for member in self.member_models:
            for keyword in member.record.keywords:
                seen.setdefault(keyword.casefold(), keyword)
        return list(seen.values())

    @property
    def member_files(self) -> list[FileEntry]:
        """The members' files, named by their path in the group folder (e.g. "Core/frame.stl")."""
        return [FileEntry(f"{m.directory.name}/{f.name}", f.category, f.size, f.modified)
                for m in sorted(self.member_models, key=lambda m: m.directory.name.casefold()) for f in m.files]

    @property
    def all_files(self) -> list[FileEntry]:
        return [*self.files, *self.member_files]

    @property
    def type_keys(self) -> list[str]:
        present = {type_key(f.name) for f in self.all_files} - {None}
        return [key for key, _ in filter_types() if key in present]

    @property
    def filter_keys(self) -> set[str]:
        keys = set(self.type_keys)
        if any(f.category is FileCategory.OTHER for f in self.all_files):
            keys.add(OTHER_FILES)
        return keys

    @property
    def created_at(self) -> str:
        return self.record.created_at

    @property
    def updated_at(self) -> str:
        """GRP-04: the latest change of the group or any member."""
        return max([self.record.updated_at, *(m.record.updated_at for m in self.member_models)])

    @property
    def is_own_creation(self) -> bool:
        """SPEC-031 OWN-09, Q-150: at least one member is an own creation."""
        return any(m.is_own_creation for m in self.member_models)

    @property
    def search_texts(self) -> list[str]:
        own = [t for t in (self.record.title, self.record.description, self.category, self.subcategory) if t]
        return own + [t for m in self.member_models for t in m.search_texts]


@dataclass
class ScanResult:
    models: list[ModelEntry] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)
    candidates: list[Path] = field(default_factory=list)  # folders a rescan adopts (SPEC-004 ADD-02)
    not_adoptable: int = 0  # candidates reported as nested or too deep (ADD-07 a, b)
    groups: list[GroupEntry] = field(default_factory=list)
    group_candidates: list[Path] = field(default_factory=list)  # folders a rescan adopts as group (GRP-11)
    empty_groups: list[GroupEntry] = field(default_factory=list)  # a rescan removes them (GRP-26)


def check_root(root: Path) -> None:
    if not root.is_dir():
        raise LibraryNotFound(root)


def list_files(directory: Path) -> list[FileEntry]:
    """Files directly in a model directory, without sidecar and hidden files (FIL-03)."""
    entries = []
    for entry in os.scandir(directory):
        if not entry.is_file() or entry.name in RECORD_NAMES or is_ignored(entry.name):
            continue
        stat = entry.stat()
        entries.append(FileEntry(
            name=entry.name,
            category=classify(entry.name),
            size=stat.st_size,
            modified=datetime.fromtimestamp(stat.st_mtime, UTC),
        ))
    return sorted(entries, key=lambda f: f.name.casefold())


RECORD_NAMES = {SIDECAR_NAME, GROUP_RECORD_NAME}


@dataclass
class _Folder:
    path: Path
    sidecar: bool
    group: bool  # has a group record (SPEC-014 GRP-09)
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
    """Read the library: models (directories with a sidecar), groups (SPEC-014), candidates for adoption
    (directories with model files but no sidecar, SPEC-004 ADD-01, ADD-02; group folders, GRP-11) and
    everything to report (ADD-07). Only reads."""
    check_root(root)
    folders: list[_Folder] = []
    for current, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not is_ignored(d))
        visible = [f for f in files if not is_ignored(f) and f not in RECORD_NAMES]
        count = sum(1 for f in visible if is_model_file(f))
        folders.append(_Folder(Path(current), SIDECAR_NAME in files, GROUP_RECORD_NAME in files,
                               count, len(visible) - count, len(dirs)))

    def depth(path: Path) -> int:
        return len(path.relative_to(root).parts)

    def inside(path: Path, outer: set[Path]) -> bool:
        return any(p in outer for p in path.parents if p.is_relative_to(root) and p != root)

    below = [f for f in folders if f.path != root]
    children: dict[Path, list[_Folder]] = {}
    for f in below:
        children.setdefault(f.path.parent, []).append(f)
    models = {f.path for f in below if f.sidecar}
    records = {f.path for f in below if f.group and not f.sidecar}  # a sidecar wins
    proposed = {f.path for f in below  # GRP-11: third level, model folders directly in it
                if depth(f.path) == 3 and not f.sidecar and not f.group
                and any(c.sidecar or c.model_files for c in children.get(f.path, []))}

    def units_without(group_folders: set[Path]) -> set[Path]:
        """Models and candidates; the files of a group folder do not make it one (GRP-09, G-3)."""
        return models | {f.path for f in below if f.model_files and f.path not in group_folders}

    first = units_without(records | proposed)
    group_like = {p for p in records | proposed  # GRP-08, GRP-10, Q-115
                  if depth(p) <= 3 and not inside(p, first) and not inside(p, records | proposed)}
    units = units_without(group_like)
    around: set[Path] = set()  # folders that contain a model or candidate
    for unit in units:
        around.update(p for p in unit.parents if p != root and p.is_relative_to(root))

    result = ScanResult()
    group_dirs: dict[Path, GroupEntry] = {}
    seen_ids: dict[str, Path] = {}
    for folder in folders:
        path = folder.path
        if path == root:
            if folder.model_files or folder.other_files:
                result.problems.append(Problem(ProblemKind.LOOSE_FILES, path,
                                               plural(folder.model_files + folder.other_files, "file"),
                                               CREATE_MODELS if folder.model_files else ""))  # FIX-01
            continue
        if path in records:
            if path not in group_like:
                nested = inside(path, units | records | proposed)
                result.problems.append(Problem(ProblemKind.NESTED_GROUP if nested else ProblemKind.NEEDS_SORTING, path))
                continue
            if _odd_name(path.name):
                result.problems.append(Problem(ProblemKind.ODD_NAME, path))
            try:
                group_record = read_group_record(path)
            except SidecarError as error:
                result.problems.append(Problem(ProblemKind.INVALID_SIDECAR, path, str(error)))
                continue
            if group_record.id in seen_ids:
                result.problems.append(Problem(ProblemKind.DUPLICATE_ID, path, str(seen_ids[group_record.id])))
                continue
            seen_ids[group_record.id] = path
            entry = make_group_entry(root, path, group_record)
            result.groups.append(entry)
            group_dirs[path] = entry
            if not folder.model_files and not folder.other_files and not folder.subfolders:
                result.empty_groups.append(entry)  # GRP-26
            continue
        if path in group_like:  # GRP-11: adopted as group by a rescan
            if _odd_name(path.name):
                result.problems.append(Problem(ProblemKind.ODD_NAME, path))
            result.group_candidates.append(path)
            continue
        group_dir = path.parent if path.parent in group_like else None  # a member (GRP-08, GRP-10)
        deepest = depth(path.parent) + 1 if group_dir else 3  # CAT-08
        # LIB-13: a model counts as nested only inside another model, a candidate inside either
        if inside(path, models if folder.sidecar else units):
            if folder.sidecar or folder.model_files:
                result.problems.append(Problem(ProblemKind.NESTED, path, "" if folder.sidecar else "not adopted"))
                result.not_adoptable += not folder.sidecar
            continue  # anything else in a model folder belongs to the model
        if _odd_name(path.name):
            result.problems.append(Problem(ProblemKind.ODD_NAME, path))
        if folder.sidecar:
            if depth(path) > deepest:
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
            result.models.append(make_entry(root, path, record, group_dir))
        elif folder.model_files:
            if path in around:  # LIB-13; SPEC-041 Q-190: its loose model files can get model folders
                result.problems.append(Problem(ProblemKind.NESTED, path, "not adopted", CREATE_MODELS))
                result.not_adoptable += 1
            elif depth(path) > deepest:  # CAT-08
                result.problems.append(Problem(ProblemKind.NEEDS_SORTING, path, "not adopted"))
                result.not_adoptable += 1
            else:
                result.candidates.append(path)
        elif folder.other_files:
            kind = ProblemKind.LOOSE_FILES if folder.subfolders else ProblemKind.ONLY_OTHER_FILES
            result.problems.append(Problem(kind, path, plural(folder.other_files, "file")))
        elif not folder.subfolders:
            result.problems.append(Problem(ProblemKind.EMPTY_FOLDER, path, fix=DELETE_FOLDER))  # FIX-02
    for model in result.models:
        group = group_dirs.get(model.directory.parent)
        if group:
            model.group = group.record.id
            group.members.append(model.record.id)
    result.problems.extend(Problem(ProblemKind.GROUP_WITHOUT_MEMBERS, g.directory)
                           for g in result.groups if not g.members)  # GRP-26
    return result


def _location(root: Path, directory: Path) -> tuple[str | None, str | None]:
    """Category and subcategory from the folders above (CAT-01)."""
    folders = [p.strip() for p in directory.relative_to(root).parts[:-1]]
    return (folders[0] if folders else None), (folders[1] if len(folders) > 1 else None)


def make_group_entry(root: Path, directory: Path, record: GroupRecord) -> GroupEntry:
    category, subcategory = _location(root, directory)
    return GroupEntry(record, directory, category, subcategory, list_files(directory))


def make_entry(root: Path, directory: Path, record: ModelRecord, group_dir: Path | None = None) -> ModelEntry:
    """Index entry for a model directory; category and subcategory from its location (CAT-01), for a member
    from its group's (SPEC-014 GRP-08)."""
    folders = [p.strip() for p in (group_dir or directory).relative_to(root).parts[:-1]]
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


def _matches_text(entry, needle: str) -> bool:
    return any(needle in value.casefold() for value in entry.search_texts)


_KIND_ORDER = {kind: index for index, kind in enumerate(ProblemKind)}


class Library:
    """In-memory index of one library root, rebuilt on refresh (ADR-0001 amendment)."""

    def __init__(self, root: Path):
        self.root = root
        self.models: list[ModelEntry] = []
        self.groups: list[GroupEntry] = []
        self.problems: list[Problem] = []
        self.refresh()

    def refresh(self, adopt: bool = False) -> AdoptionReport:
        """Read the library again. With adopt (only the rescan button, SPEC-004 ADD-01), new model folders
        that can be adopted get a sidecar first (ADD-03)."""
        result = scan_library(self.root)
        report = AdoptionReport(not_adoptable=result.not_adoptable)
        if adopt and (result.candidates or result.group_candidates or result.empty_groups):
            failed_groups: set[Path] = set()
            for directory in result.group_candidates:  # before their members (SPEC-014 GRP-11)
                try:
                    report.adopted_groups.append(groups.adopt_group(directory).id)
                except (OSError, ValueError) as error:
                    reason = error.strerror if isinstance(error, OSError) and error.strerror else str(error)
                    report.failed.append(Problem(ProblemKind.ADOPTION_FAILED, directory, reason))
                    failed_groups.add(directory)
            spelling = {k.casefold(): k for m in result.models for k in m.record.keywords}
            label = spelling.get(LABEL.casefold(), LABEL)  # KEY-04a
            for directory in result.candidates:
                if directory.parent in failed_groups:
                    continue  # adopted with their group at a later rescan
                try:
                    report.adopted.append(discovery.adopt(directory, label).id)
                except (OSError, ValueError) as error:
                    reason = error.strerror if isinstance(error, OSError) and error.strerror else str(error)
                    report.failed.append(Problem(ProblemKind.ADOPTION_FAILED, directory, reason))
            for group in result.empty_groups:  # GRP-26
                try:
                    if groups.remove_empty_group(self.root, group.directory):
                        report.removed_groups.append(group.record.title)
                except OSError:
                    pass  # stays, and is reported as a group without members
            result = scan_library(self.root)
        self.models = sorted(result.models, key=lambda m: _sort_key(m.record.title))
        self.groups = sorted(result.groups, key=lambda g: _sort_key(g.record.title))
        self._groups_by_id = {g.record.id: g for g in self.groups}
        self.problems = sorted([*report.failed, *result.problems], key=lambda p: _KIND_ORDER[p.kind])
        self._by_id = {m.record.id: m for m in self.models}
        self._link_groups()
        return report

    def _link_groups(self) -> None:
        for group in self.groups:
            group.member_models = sorted((self._by_id[i] for i in group.members if i in self._by_id),
                                         key=lambda m: _sort_key(m.record.title))

    @property
    def cards(self) -> list:
        """GRP-04: what the overview lists: models that are no member, and groups, in title order."""
        return sorted([*(m for m in self.models if not m.group), *self.groups], key=lambda e: _sort_key(e.title))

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
        group = next((g for g in self.groups if g.directory == directory.parent), None)  # GRP-10
        entry = make_entry(self.root, directory, read_sidecar(directory), group.directory if group else None)
        if group:
            entry.group = group.record.id
            if entry.record.id not in group.members:
                group.members.append(entry.record.id)
        for other in self.groups:  # SPEC-035 MEM-03: it left its former group
            if other is not group and entry.record.id in other.members:
                other.members.remove(entry.record.id)
        others = [m for m in self.models if m.record.id != entry.record.id]
        self.models = sorted([*others, entry], key=lambda m: _sort_key(m.record.title))
        self._by_id[entry.record.id] = entry
        self._link_groups()
        return entry

    def add_group(self, directory: Path) -> GroupEntry:
        """A group imported by 3D Butler, with its members, joins the index without a scan (SPEC-014 GRP-31)."""
        entry = make_group_entry(self.root, directory, read_group_record(directory))
        self.groups = sorted([*(g for g in self.groups if g.record.id != entry.record.id), entry],
                             key=lambda g: _sort_key(g.record.title))
        self._groups_by_id[entry.record.id] = entry
        for member in sorted(p for p in directory.iterdir() if (p / SIDECAR_NAME).is_file()):
            self.add(member)
        return entry

    def remove(self, model_id: str) -> None:
        """A model deleted by 3D Butler leaves the index without a scan (SPEC-029 TRS-02)."""
        self.models = [m for m in self.models if m.record.id != model_id]
        self._by_id.pop(model_id, None)
        for group in self.groups:
            if model_id in group.members:
                group.members.remove(model_id)
        self._link_groups()

    def remove_group(self, group_id: str) -> None:
        """A group deleted or removed by 3D Butler leaves the index with its members (SPEC-014 GRP-18, GRP-26)."""
        group = self._groups_by_id.pop(group_id, None)
        if group is None:
            return
        self.groups = [g for g in self.groups if g.record.id != group_id]
        gone = set(group.members)
        self.models = [m for m in self.models if m.record.id not in gone]
        for model_id in gone:
            self._by_id.pop(model_id, None)

    def get(self, model_id: str) -> ModelEntry | None:
        return self._by_id.get(model_id)

    def get_group(self, group_id: str) -> GroupEntry | None:
        return self._groups_by_id.get(group_id)

    def search(self, text: str = "", keywords: list[str] | None = None, category: str | None = None,
               subcategory: str | None = None, sort: str = "title", file_types: list[str] | None = None,
               without_category: bool = False, without_subcategory: bool = False,
               ids: set[str] | None = None, own: bool = False) -> list:
        """The overview's cards (GRP-04): models that are no member, and groups, which match with what they and
        their members have."""
        needle = (text or "").strip().casefold()
        wanted = [k.strip().casefold() for k in keywords or [] if k.strip()]
        types = {t.strip().casefold() for t in file_types or [] if t.strip()}
        found = []
        for entry in self.cards:
            if ids is not None and entry.id not in ids and not (  # SPEC-004 ADD-09
                    entry.is_group and any(m.id in ids for m in entry.member_models)):
                continue
            if without_category and entry.category:
                continue
            if own and not entry.is_own_creation:  # SPEC-031 OWN-04
                continue
            if without_subcategory and entry.subcategory:
                continue
            if types and not types & entry.filter_keys:  # one of the selected types (Q-058)
                continue
            if needle and not _matches_text(entry, needle):
                continue
            entry_keywords = {k.casefold() for k in entry.keywords}
            if any(k not in entry_keywords for k in wanted):
                continue
            if category and not (entry.category and names_equal(entry.category, category)):
                continue
            if subcategory and not (entry.subcategory and names_equal(entry.subcategory, subcategory)):
                continue
            found.append(entry)
        if sort == "added":
            found.sort(key=lambda e: e.created_at, reverse=True)
        elif sort == "modified":
            found.sort(key=lambda e: e.updated_at, reverse=True)
        return found

    def category_tree(self) -> CategoryTree:
        categories: dict[str, dict] = {}
        uncategorized = 0
        for model in self.cards:  # Q-130: a group counts once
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
        return [(key, label, sum(1 for m in self.cards if key in m.filter_keys)) for key, label in offered]

    def own_creation_count(self) -> int:
        """Cards of own creations for the filter (SPEC-031 OWN-04; a group counts once, Q-130)."""
        return sum(1 for card in self.cards if card.is_own_creation)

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
