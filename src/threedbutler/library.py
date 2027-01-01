"""Reading the library from disk and the in-memory index.

specs/areas/library.md, categories.md (from the location), folder-kinds.md (models, groups, unclear folders) and
overview.md (search, filters, sorting). Reading never writes anything (LIB-12).
"""

import os
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import ClassVar

from . import discovery, groups
from .creators import is_own_creation
from .discovery import LABEL, AdoptionReport
from .download_details import THINGIVERSE_MODELS, thingiverse_texts
from .filetypes import (
    FILE_TYPES,
    FileCategory,
    classify,
    filter_types,
    is_archive_type,
    is_ignored,
    is_image,
    is_model_file,
    model_types_text,
    type_key,
)
from .groups import GROUP_RECORD_NAME, GroupRecord, read_group_record
from .ignoring import IGNORE_NAME, RECORD_NAMES, folder_ignored, ignored_files, kept_separate
from .naming import names_equal, sanitize_name
from .placing import remove_leftovers
from .settings import unreadable_reason
from .sidecar import SIDECAR_NAME, ModelRecord, SidecarError, read_sidecar, write_sidecar
from .subfolders import PART_NAME, set_part_names
from .text import inner_path, plural
from .zipfiles import is_zip, look_into


class LibraryNotFound(Exception):
    """The library folder does not exist or, with the reason, cannot be read (LIB-11)."""

    def __init__(self, root: Path, reason: str | None = None):
        super().__init__(f"Library not found: {root}")
        self.root = root
        self.reason = reason


# ADD-50: why a folder without a record is not adopted; also the reasons in the list of "Add folder / archive"
HOLDS_MODELS = "has model files of its own and models in its sub-folders"
INSIDE_FOLDER = "inside a folder that has model files of its own"


class ProblemKind(Enum):
    """In display order (ADD-07). The first ones keep folders out of the library: nested ones (LIB-13),
    ADOPTION_FAILED (ADD-50)."""

    NESTED = f"Not adopted: {HOLDS_MODELS}"
    INSIDE_NESTED = f"Not adopted: {INSIDE_FOLDER}"
    INNER_MODEL = "Not shown: a model inside another model"
    NESTED_GROUP = "Group folder inside a group or model folder"  # GRP-10, Q-115
    ADOPTION_FAILED = "Could not be adopted"
    UNREADABLE = "Cannot be read"  # Q-433
    INVALID_SIDECAR = "Details cannot be read"  # Q-439
    DUPLICATE_ID = "Not shown: a copy with the same ID as another model"
    GROUP_WITHOUT_MEMBERS = "Group without members"  # GRP-26
    LOOSE_FILES = "Files outside any model folder"
    ONLY_OTHER_FILES = f"Folder with only other files, no {model_types_text()}"
    EMPTY_FOLDER = "Empty folder"
    ODD_NAME = "Folder name with leading or trailing spaces, or characters not allowed on other systems"


CREATE_MODELS = "create-models"  # FIX-01
DELETE_FOLDER = "delete-folder"  # FIX-02


@dataclass
class Problem:
    kind: ProblemKind
    path: Path
    detail: str = ""
    fix: str = ""  # the fix the problems list offers: CREATE_MODELS, DELETE_FOLDER or none
    archives: list[str] = field(default_factory=list)  # those that belong to no model (ZIP-22)
    to_unpack: list[str] = field(default_factory=list)  # of them (ZIP-19)

    @property
    def folder_exists(self) -> bool:
        """FIX-06; os.path: also if the folder around it cannot be read."""
        return os.path.isdir(self.path)


class Reason(Enum):
    """Why a folder is unclear (CLN-25)."""

    OWN_FILES = "own files"  # model files of its own and sub-folders with model files
    KINDS = "kinds"  # its sub-folders are named after kinds of files
    INNER_MODEL = "inner model"  # a model with other models in it
    MODELS = "models"  # like KINDS, but its sub-folders are models already; they stay in the library meanwhile
    ARCHIVES = "archives"  # ZIP-10: no model files, but ZIP archives with some


@dataclass
class Question:
    """CLN-01: a folder the user is asked about before anything is done with it."""

    path: Path
    reason: Reason


@dataclass
class FileEntry:
    name: str
    category: FileCategory
    size: int
    modified: datetime


# file type filter keys for all types of images, for archives (ZIP-09) and for other files (FIL-02)
IMAGE_FILES = "image"
ARCHIVES = "archive"
OTHER_FILES = "other"


def filter_keys(files: list[FileEntry]) -> set[str]:
    """FIL-02: the entries of the file type filter that these files match."""
    keys = {type_key(f.name) for f in files} - {None}
    keys |= {IMAGE_FILES if is_image(f.name) else ARCHIVES if is_archive_type(f.name) else OTHER_FILES
             for f in files if f.category is FileCategory.OTHER}
    return keys


class Entry:
    """What a model and a group in the index have in common: what the overview shows and searches (GRP-04)."""

    record: ModelRecord | GroupRecord
    path: tuple[str, ...]
    is_group: ClassVar[bool]

    @property
    def location(self) -> str:
        return " / ".join(self.path)

    @property
    def id(self) -> str:
        return self.record.id

    @property
    def url(self) -> str:
        return f"/{'groups' if self.is_group else 'models'}/{self.record.id}"

    @property
    def title(self) -> str:
        return self.record.title

    @property
    def created_at(self) -> str:
        return self.record.created_at

    @property
    def type_keys(self) -> list[str]:
        """Supported file types present in this model or group, in registry order."""
        present = {type_key(f.name) for f in self.all_files} - {None}
        return [key for key, _ in filter_types() if key in present]

    @property
    def filter_keys(self) -> set[str]:
        return filter_keys(self.all_files)


@dataclass
class ModelEntry(Entry):
    record: ModelRecord
    directory: Path
    path: tuple[str, ...]  # the category path: the folders above (CAT-01; a member: its group's)
    files: list[FileEntry]
    group: str | None = None  # id of the group the model is a member of (GRP-10)
    is_group = False

    @property
    def all_files(self) -> list[FileEntry]:
        return self.files

    @property
    def keywords(self) -> list[str]:
        return self.record.keywords

    @property
    def updated_at(self) -> str:
        return self.record.updated_at

    @property
    def search_texts(self) -> list[str]:
        record = self.record
        return [t for t in (record.title, record.creator_name, record.description, self.location,  # DEP-05
                            *record.keywords) if t]

    @property
    def is_own_creation(self) -> bool:
        """OWN-01: the creator is the reserved value."""
        return is_own_creation(self.record.creator_name)


@dataclass
class GroupEntry(Entry):
    """A group folder (GRP-01); its members are models (Q-127). Search and filters see the group and its
    members together."""

    record: GroupRecord
    directory: Path
    path: tuple[str, ...]  # the category path (CAT-01)
    files: list[FileEntry]  # the group's own files
    members: list[str] = field(default_factory=list)  # model ids
    member_models: list["ModelEntry"] = field(default_factory=list)  # in title order, kept by the Library
    is_group = True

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
    def updated_at(self) -> str:
        """GRP-04: the latest change of the group or any member."""
        return max([self.record.updated_at, *(m.record.updated_at for m in self.member_models)])

    @property
    def is_own_creation(self) -> bool:
        """OWN-05, Q-150: at least one member is an own creation."""
        return any(m.is_own_creation for m in self.member_models)

    @property
    def search_texts(self) -> list[str]:
        own = [t for t in (self.record.title, self.record.description, self.location) if t]
        return own + [t for m in self.member_models for t in m.search_texts]


@dataclass
class ScanResult:
    models: list[ModelEntry] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)
    candidates: list[Path] = field(default_factory=list)  # folders a rescan adopts (ADD-02)
    not_adoptable: int = 0  # candidates reported as nested (ADD-07 a)
    groups: list[GroupEntry] = field(default_factory=list)
    empty_groups: list[GroupEntry] = field(default_factory=list)  # a rescan removes them (GRP-26)
    ignored: list[tuple[Path, str]] = field(default_factory=list)  # (folder, file name), CLN-06;
    # without a name, the folder itself (CLN-06)
    questions: list[Question] = field(default_factory=list)  # in path order (CLN-01)
    separate: list[Path] = field(default_factory=list)  # folders whose models are kept separate (CLN-12)
    unreadable: list[tuple[Path, str]] = field(default_factory=list)  # folders that may not be read, with the reason


def check_root(root: Path) -> None:
    """LIB-11: a folder that cannot be read must not look like an empty library."""
    if not root.is_dir():
        raise LibraryNotFound(root)
    reason = unreadable_reason(root)
    if reason:
        raise LibraryNotFound(root, reason)


def list_files(directory: Path) -> list[FileEntry]:
    """Files directly in a folder, without records, hidden and ignored files (LIB-18, CLN-06)."""
    entries = []
    ignored = ignored_files(directory)  # CLN-06
    for entry in os.scandir(directory):
        if not entry.is_file() or entry.name in RECORD_NAMES or is_ignored(entry.name) or entry.name in ignored:
            continue
        stat = entry.stat()
        entries.append(FileEntry(
            name=entry.name,
            category=classify(entry.name),
            size=stat.st_size,
            modified=datetime.fromtimestamp(stat.st_mtime, UTC),
        ))
    return sorted(entries, key=lambda f: f.name.casefold())


def model_folders(directory: Path) -> tuple[list[str], list[str]]:
    """SUB-01: the sub-folders of a model at any depth, and those left out because they have a record of
    their own; as paths in the model folder with "/"."""
    own, left_out = [], []
    for current, dirs, _ in os.walk(directory):
        inside = Path(current).relative_to(directory)
        kept = []
        for name in sorted((d for d in dirs if not is_ignored(d)), key=str.casefold):
            path = (inside / name).as_posix()
            if folder_ignored(directory / path):  # CLN-06
                continue
            if any(os.path.isfile(directory / path / record) for record in (SIDECAR_NAME, GROUP_RECORD_NAME)):
                left_out.append(path)
            else:
                kept.append(name)
                own.append(path)
        dirs[:] = kept
    return sorted(own, key=lambda path: path.casefold().split("/")), left_out


def model_files(directory: Path, strict: bool = True) -> list[FileEntry]:
    """SUB-01: the files of a model: those directly in its folder, then those in its sub-folders,
    named by their path in the model folder ("Base/base.stl"). Raises OSError if a sub-folder cannot be read; without
    strict, it is left out: the library is shown nevertheless and reports it (Q-433)."""
    files = list_files(directory)
    for folder in model_folders(directory)[0]:
        try:
            inside = list_files(directory / folder)
        except OSError:
            if strict:
                raise
            continue
        files.extend(FileEntry(f"{folder}/{f.name}", f.category, f.size, f.modified) for f in inside)
    return files


def all_model_files(directory: Path) -> list[FileEntry]:
    """As model_files, with the files of the models and groups inside: the folder as one model (CLN-10)."""
    files = model_files(directory)
    for folder in model_folders(directory)[1]:
        files.extend(FileEntry(f"{folder}/{f.name}", f.category, f.size, f.modified)
                     for f in all_model_files(directory / folder))
    return files


def download_folder(directory: Path) -> str | None:
    """TDL-01: the name of the sub-folder with the model files, if this is a download from Thingiverse with its folders. Such
    a folder is one model."""
    try:
        name = next((d.name for d in os.scandir(directory) if d.name.casefold() == THINGIVERSE_MODELS and d.is_dir()), None)
        if name is None or any((directory / record).is_file() for record in (SIDECAR_NAME, GROUP_RECORD_NAME)):
            return None
        own, with_record = model_folders(directory)
        if with_record or any(kept_separate(directory / folder) for folder in ("", *own)):
            return None
        places = {f.name.partition("/")[0] if "/" in f.name else "" for f in model_files(directory, strict=False)
                  if is_model_file(f.name)}
    except OSError:
        return None
    return name if name in places and "" not in places and thingiverse_texts(directory) else None


@dataclass
class _Folder:
    path: Path
    sidecar: bool
    group: bool  # has a group record (GRP-09)
    model_files: int
    other_files: int
    subfolders: int
    archives: list[str]
    ignored: list[str]  # files the user told 3D Butler to ignore (CLN-06)


def _odd_name(name: str) -> bool:
    """ADD-07 (e): the name is not valid on all platforms as it is (LIB-05)."""
    try:
        return sanitize_name(name) != name
    except ValueError:
        return True


def _path_order(path: Path) -> list[str]:
    return [part.casefold() for part in path.parts]


# CLN-25: the file formats and words that name a kind of file rather than a model, as whole words
_KINDS = re.compile(r"(?<![^\W_])(?:" + "|".join(sorted(
    {re.escape(key) for ext, (_, _, label) in FILE_TYPES.items() for key in (ext[1:], label.lower())}
    | {"supported", "unsupported", "presupported"})) + r")s?(?![^\W_])", re.IGNORECASE)


def _above(root: Path, paths: Iterable[Path]) -> set[Path]:
    """The folders around these, below the library folder."""
    return {p for path in paths for p in path.parents if p != root and p.is_relative_to(root)}


class _Folders:
    """What there is on disk, before anything is decided: all folders in path order, with what the user noted."""

    def __init__(self, root: Path, top: Path | None):
        self.root = root
        self.all: list[_Folder] = []
        self.left_out: list[tuple[Path, str]] = []  # ignored folders (CLN-06)
        self.separate: set[Path] = set()  # CLN-12
        self.unreadable: list[tuple[Path, str]] = []  # Q-433
        for current, dirs, files in os.walk(top or root, onerror=self._not_read):
            dirs[:] = sorted(d for d in dirs if not is_ignored(d))
            if not self._add(Path(current), files, len(dirs)):
                dirs[:] = []
        self.ignored = sorted([*self.left_out, *((f.path, name) for f in self.all for name in f.ignored)],  # CLN-29
                              key=lambda entry: (_path_order(entry[0]), entry[1].casefold()))
        self._join_downloads()

    def _join_downloads(self) -> None:
        """TDL-07: a download from Thingiverse counts as one folder with model files; nothing in it is looked at on its own."""
        may_be = {f.path.parent for f in self.all if f.path.name.casefold() == THINGIVERSE_MODELS} - {self.root}
        downloads = {path for path in may_be if download_folder(path)}
        if downloads:
            self.all = [f for f in self.all if downloads.isdisjoint(f.path.parents)]
            for folder in self.all:
                if folder.path in downloads:
                    folder.model_files = 1  # at least

    def _not_read(self, error: OSError) -> None:
        self.unreadable.append((Path(error.filename), error.strerror or str(error)))

    def _add(self, path: Path, files: list[str], subfolders: int) -> bool:
        """False if the folder is ignored, with everything in it."""
        noted: set[str] = set()
        if IGNORE_NAME in files:
            if path != self.root and folder_ignored(path):  # CLN-06
                self.left_out.append((path, ""))
                return False
            noted = ignored_files(path)
            if SIDECAR_NAME not in files and GROUP_RECORD_NAME not in files and kept_separate(path):
                self.separate.add(path)
        visible = [f for f in files if not is_ignored(f) and f not in RECORD_NAMES and f not in noted]
        count = sum(1 for f in visible if is_model_file(f))
        self.all.append(_Folder(path, SIDECAR_NAME in files, GROUP_RECORD_NAME in files, count, len(visible) - count,
                                subfolders, sorted((f for f in visible if is_zip(f)), key=str.casefold), sorted(noted.intersection(files), key=str.casefold)))
        return True


class _Layout:
    """How the models, groups and candidates lie in each other; decides nothing about a single folder."""

    def __init__(self, found: _Folders):
        self.root = root = found.root
        self.separate = found.separate
        below = [f for f in found.all if f.path != root]
        self.models = {f.path for f in below if f.sidecar}
        self.records = {f.path for f in below if f.group and not f.sidecar}  # a sidecar wins
        with_files = {f.path for f in below if f.model_files}
        # Models and candidates; neither the files of a group folder (GRP-09) nor loose files in a level of a category
        # with records below it (CLN-32) make it one
        first = self.models | (with_files - self.records - _above(root, self.models | self.records))
        self.groups = {p for p in self.records  # GRP-01, GRP-10, Q-115; at any depth (DEP-04); no guessing (Q-291)
                       if not self.inside(p, first) and not self.inside(p, self.records)}
        self.units = self.models | (with_files - self.groups)
        self.over_units = _above(root, self.units)
        self.over_models = _above(root, self.models)
        self.over_records = _above(root, self.models | self.records)
        self.parts: dict[Path, list[Path]] = {}  # folder -> its direct sub-folders with model files or a model record
        for f in below:
            if f.model_files or f.sidecar:
                self.parts.setdefault(f.path.parent, []).append(f.path)

    def inside(self, path: Path, outer: set[Path]) -> bool:
        return any(p in outer for p in path.parents if p.is_relative_to(self.root) and p != self.root)

    def by_kind(self, path: Path) -> Reason | None:
        """CLN-25: sub-folders named after kinds of files, without records or with models among them."""
        found = self.parts.get(path, [])
        if not named_after_kinds(p.name for p in found) or path in self.separate:
            return None
        if path not in self.over_records:
            return Reason.KINDS
        if any(path in r.parents for r in self.records) or any(
                path in m.parents and m.parent != path for m in self.models):
            return None  # groups or deeper models
        return Reason.MODELS


def named_after_kinds(names: Iterable[str]) -> bool:
    """CLN-25: several sub-folders with these names may belong to one model."""
    found = list(names)
    return len(found) > 1 and all(_KINDS.search(name) for name in found)


class _Scan:
    """Decides for every folder, from the top down, what it is and what there is to report or to ask."""

    def __init__(self, root: Path, top: Path | None, archives: bool):
        self.root = root
        self.archives = archives
        self.folders = _Folders(root, top)
        self.layout = _Layout(self.folders)
        self.asked: set[Path] = set()  # nothing in these is looked at until the user has answered
        self.undecided: set[Path] = set()  # Reason.MODELS
        self.seen_ids: dict[str, Path] = {}
        self.result = ScanResult(unreadable=self.folders.unreadable, ignored=self.folders.ignored,
                                 separate=sorted(self.folders.separate, key=_path_order))

    def run(self) -> ScanResult:
        for path, reason in self.folders.unreadable:
            self._report(ProblemKind.UNREADABLE, path, reason)
        for folder in self.folders.all:
            if folder.path == self.root:
                self._library_folder(folder)
            elif self.layout.inside(folder.path, self.asked):
                continue  # only the highest folder is asked about (CLN-01, ADD-50)
            elif folder.path in self.layout.records:
                self._group(folder)
            elif not self._part_of_another(folder):
                if folder.sidecar:
                    self._model(folder)
                else:
                    self._without_record(folder)
        self._link_members()
        self.result.questions.sort(key=lambda q: _path_order(q.path))
        return self.result

    def _report(self, kind: ProblemKind, path: Path, detail: str = "", fix: str = "",
                archives: Iterable[str] = (), to_unpack: Iterable[str] = ()) -> None:
        self.result.problems.append(Problem(kind, path, detail, fix, list(archives), list(to_unpack)))

    def _to_unpack(self, folder: _Folder) -> list[str]:
        """ZIP-10, ZIP-16, ZIP-19: the archives directly in the folder that can be unpacked and have a model file."""
        return [name for name in folder.archives if look_into(folder.path / name).flaw is None] if self.archives else []

    def _ask(self, path: Path, reason: Reason) -> None:
        (self.undecided if reason is Reason.MODELS else self.asked).add(path)
        self.result.questions.append(Question(path, reason))

    def _report_odd_name(self, path: Path) -> None:
        if _odd_name(path.name):
            self._report(ProblemKind.ODD_NAME, path)

    def _read[R: (ModelRecord, GroupRecord)](self, path: Path, read: Callable[[Path], R]) -> R | None:
        """The record in the folder; None if it cannot be read or its ID is taken, which is reported."""
        try:
            record = read(path)
        except SidecarError as error:
            self._report(ProblemKind.INVALID_SIDECAR, path, str(error))
            return None
        if record.id in self.seen_ids:
            self._report(ProblemKind.DUPLICATE_ID, path, str(self.seen_ids[record.id]))
            return None
        self.seen_ids[record.id] = path
        return record

    def _library_folder(self, folder: _Folder) -> None:
        if count := folder.model_files + folder.other_files:
            self._report(ProblemKind.LOOSE_FILES, folder.path, plural(count, "file"),
                         CREATE_MODELS if folder.model_files else "",  # FIX-01
                         folder.archives, self._to_unpack(folder))

    def _group(self, folder: _Folder) -> None:
        path = folder.path
        if path not in self.layout.groups:
            self._report(ProblemKind.NESTED_GROUP, path)
            return
        self._report_odd_name(path)
        record = self._read(path, read_group_record)
        if record is None:
            return
        entry = make_group_entry(self.root, path, record)
        self.result.groups.append(entry)
        if not folder.model_files and not folder.other_files and not folder.subfolders:
            self.result.empty_groups.append(entry)  # GRP-26

    def _part_of_another(self, folder: _Folder) -> bool:
        """LIB-13: a model counts as nested only inside another model, a candidate inside another candidate; a folder
        without a record inside a model belongs to it (SUB-01)."""
        path, layout = folder.path, self.layout
        if folder.sidecar:
            if layout.inside(path, layout.models):
                self._report(ProblemKind.INNER_MODEL, path)
                return True
            return False
        if layout.inside(path, self.undecided):  # a sub-folder that is no model yet waits for the answer
            return True
        if not layout.inside(path, layout.units):
            return False
        if folder.model_files and not layout.inside(path, layout.models):
            self._report(ProblemKind.INSIDE_NESTED, path)
            self.result.not_adoptable += 1
        return True

    def _model(self, folder: _Folder) -> None:
        path = folder.path
        self._report_odd_name(path)
        record = self._read(path, read_sidecar)
        if record is None:
            return
        group = path.parent if path.parent in self.layout.groups else None  # a member (GRP-01, GRP-10)
        self.result.models.append(make_entry(self.root, path, record, group))
        if path in self.layout.over_models:
            self._ask(path, Reason.INNER_MODEL)

    def _without_record(self, folder: _Folder) -> None:
        path, layout = folder.path, self.layout
        self._report_odd_name(path)
        kind = layout.by_kind(path)
        if kind is Reason.MODELS:
            self._ask(path, kind)
        elif folder.model_files:
            if path not in layout.over_units:
                self.result.candidates.append(path)
            elif path not in layout.over_records:
                self._ask(path, Reason.OWN_FILES)
            else:  # LIB-13; Q-190: a category; its loose files can get model folders
                self._report(ProblemKind.NESTED, path, fix=CREATE_MODELS)
                self.result.not_adoptable += 1
        elif kind:
            self._ask(path, kind)
        elif folder.other_files:
            to_unpack = self._to_unpack(folder)
            if to_unpack and path not in layout.over_units and path not in layout.over_records:
                self._ask(path, Reason.ARCHIVES)
            else:
                self._report(ProblemKind.LOOSE_FILES if folder.subfolders else ProblemKind.ONLY_OTHER_FILES, path,
                             plural(folder.other_files, "file"), archives=folder.archives, to_unpack=to_unpack)
        elif not folder.subfolders and not folder.ignored:
            self._report(ProblemKind.EMPTY_FOLDER, path, fix=DELETE_FOLDER)  # FIX-02

    def _link_members(self) -> None:
        groups_by_folder = {g.directory: g for g in self.result.groups}
        for model in self.result.models:
            if group := groups_by_folder.get(model.directory.parent):
                model.group = group.record.id
                group.members.append(model.record.id)
        for group in self.result.groups:
            if not group.members:
                self._report(ProblemKind.GROUP_WITHOUT_MEMBERS, group.directory)  # GRP-26


def scan_library(root: Path, top: Path | None = None, archives: bool = False) -> ScanResult:
    """Read the library: models (directories with a sidecar), groups (folders with a group record),
    candidates for adoption (directories with model files but no sidecar, ADD-01, ADD-02) and
    everything to report (ADD-07), at any depth (CAT-01, DEP-04). Only reads. With top, a folder below root,
    only that folder and what is in it. With archives, those that could be unpacked are looked for (ZIP-10, ZIP-19);
    an import does not ask about them (Q-523)."""
    check_root(root)
    return _Scan(root, top, archives).run()


def category_path(root: Path, directory: Path) -> tuple[str, ...]:
    """The category path of a model or group folder: the folders above it (CAT-01)."""
    return tuple(p.strip() for p in directory.relative_to(root).parts[:-1])


def make_group_entry(root: Path, directory: Path, record: GroupRecord) -> GroupEntry:
    return GroupEntry(record, directory, category_path(root, directory), list_files(directory))


def make_entry(root: Path, directory: Path, record: ModelRecord, group_dir: Path | None = None) -> ModelEntry:
    """Index entry for a model directory; its category path from its location (CAT-01), for a member from its
    group's (GRP-01)."""
    return ModelEntry(record=record, directory=directory, path=category_path(root, group_dir or directory),
                      files=model_files(directory, strict=False))


# --- index -------------------------------------------------------------------------------

@dataclass
class CategoryLevel:
    """A level of the category tree (DEP-02): its path, the cards at and below it, and those directly
    in it (DEP-03)."""

    name: str
    path: tuple[str, ...]
    count: int = 0
    groups: int = 0  # of them
    direct: int = 0
    children: list["CategoryLevel"] = field(default_factory=list)

    @property
    def key(self) -> str:
        """The overview's filter value for this level: the folders joined with "/" (LIB-05: no "/" in names)."""
        return "/".join(self.path)

    @property
    def label(self) -> str:
        return " / ".join(self.path)

    def levels(self) -> list["CategoryLevel"]:
        """This level and all below it, in tree order."""
        return [self, *(level for child in self.children for level in child.levels())]


@dataclass
class CategoryTree:
    categories: list[CategoryLevel]  # the first level
    uncategorized: int  # cards directly in the root (DEP-03)

    def levels(self) -> list[CategoryLevel]:
        return [level for category in self.categories for level in category.levels()]


def _sort_key(text: str) -> str:
    return text.casefold()


def _within(path: tuple[str, ...], wanted: list[str], direct: bool) -> bool:
    """DEP-02: the path is the wanted level or below it; with direct (DEP-03), the wanted level itself."""
    if len(path) < len(wanted) or (direct and len(path) != len(wanted)):
        return False
    return all(names_equal(a, b) for a, b in zip(path, wanted, strict=False))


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
        self.ignored: list[tuple[Path, str]] = []
        self.questions: list[Question] = []
        self.separate: list[Path] = []
        self.adoption_label = LABEL
        self.adoptable: list[Path] = []  # new folders that a rescan would adopt (SET-39, SET-47)
        self.refresh()

    def refresh(self, adopt: bool = False, within: list[Path] | None = None) -> AdoptionReport:
        """Read the library again. With adopt (only the rescan button, ADD-01), new model folders
        that can be adopted get a sidecar first (ADD-03); after an answer or a fix, only those in the folders within
        (Q-438). What an interrupted import left is removed (ADD-45)."""
        if adopt:
            remove_leftovers(self.root)
        result = scan_library(self.root, archives=True)
        to_adopt = [p for p in result.candidates
                    if within is None or any(p == f or f in p.parents for f in within)]
        report = AdoptionReport(not_adoptable=result.not_adoptable)
        spelling = {k.casefold(): k for m in result.models for k in m.record.keywords}
        self.adoption_label = label = spelling.get(LABEL.casefold(), LABEL)  # KEY-04a
        if adopt and (to_adopt or result.empty_groups):  # no groups adopted (Q-291)
            for directory in to_adopt:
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
            result = scan_library(self.root, archives=True)
        if adopt:
            report.gained = self._name_sub_folder_parts(result.models, set(report.adopted))
        self.models = sorted(result.models, key=lambda m: _sort_key(m.record.title))
        self.groups = sorted(result.groups, key=lambda g: _sort_key(g.record.title))
        self._groups_by_id = {g.record.id: g for g in self.groups}
        self.problems = sorted([*report.failed, *result.problems], key=lambda p: _KIND_ORDER[p.kind])
        self.ignored = result.ignored
        self.questions = result.questions
        self.adoptable = sorted(result.candidates, key=lambda p: inner_path(p, self.root).casefold())
        self.separate = result.separate
        report.questions = len(result.questions)
        self._by_id = {m.record.id: m for m in self.models}
        self._link_groups()
        return report

    @staticmethod
    def _name_sub_folder_parts(models: list[ModelEntry], adopted: set[str]) -> list[str]:
        """SUB-03: files in sub-folders get their part name once, also in existing records; the date of
        change stays. Returns the titles of the existing models that gained model files this way (SUB-09)."""
        gained = []
        for model in models:
            new = set_part_names(model.record, (f.name for f in model.files))
            if not new:
                continue
            try:
                write_sidecar(model.directory, model.record)
            except OSError:
                for name in new:  # tried again at the next rescan
                    del model.record.file_info[name][PART_NAME]
                continue
            if model.record.id not in adopted and any(is_model_file(name) for name in new):
                gained.append(model.record.title)
        return sorted(gained, key=_sort_key)

    def _link_groups(self) -> None:
        for group in self.groups:
            group.member_models = sorted((self._by_id[i] for i in group.members if i in self._by_id),
                                         key=lambda m: _sort_key(m.record.title))

    @property
    def cards(self) -> list:
        """GRP-04: what the overview lists: models that are no member, and groups, in title order."""
        return sorted([*(m for m in self.models if not m.group), *self.groups], key=lambda e: _sort_key(e.title))

    def problem_groups(self) -> list[tuple[ProblemKind, list[Problem]]]:
        """ADD-07: problems grouped by reason, in the order of ProblemKind."""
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
        for other in self.groups:  # MEM-03: it left its former group
            if other is not group and entry.record.id in other.members:
                other.members.remove(entry.record.id)
        others = [m for m in self.models if m.record.id != entry.record.id]
        self.models = sorted([*others, entry], key=lambda m: _sort_key(m.record.title))
        self._by_id[entry.record.id] = entry
        self._link_groups()
        return entry

    def add_group(self, directory: Path) -> GroupEntry:
        """A group imported by 3D Butler, with its members, joins the index without a scan (ADD-28)."""
        entry = make_group_entry(self.root, directory, read_group_record(directory))
        self.groups = sorted([*(g for g in self.groups if g.record.id != entry.record.id), entry],
                             key=lambda g: _sort_key(g.record.title))
        self._groups_by_id[entry.record.id] = entry
        for member in sorted(p for p in directory.iterdir() if (p / SIDECAR_NAME).is_file()):
            self.add(member)
        return entry

    def moved(self, old: Path, new: Path) -> None:
        """SET-48: the folders that are not adopted yet have moved with their category."""
        self.adoptable = [new / p.relative_to(old) if p.is_relative_to(old) else p for p in self.adoptable]

    def remove(self, model_id: str) -> None:
        """A model deleted by 3D Butler leaves the index without a scan (TRS-02)."""
        self.models = [m for m in self.models if m.record.id != model_id]
        self._by_id.pop(model_id, None)
        for group in self.groups:
            if model_id in group.members:
                group.members.remove(model_id)
        self._link_groups()

    def remove_group(self, group_id: str) -> None:
        """A group deleted or removed by 3D Butler leaves the index with its members (TRS-02, GRP-26)."""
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

    def group_of(self, entry: ModelEntry | GroupEntry) -> GroupEntry | None:
        """The group that a model is a member of; None for others, and for a group (MEM-06)."""
        return None if entry.is_group or not entry.group else self.get_group(entry.group)

    def search(self, text: str = "", keywords: list[str] | None = None, sort: str = "title",
               file_types: list[str] | None = None, ids: set[str] | None = None, own: bool = False,
               path: list[str] | None = None, direct: bool = False) -> list:
        """The overview's cards (GRP-04): models that are no member, and groups, which match with what they and
        their members have. path is a category path (DEP-02), direct its "Uncategorized" (DEP-03)."""
        wanted = [name.strip() for name in path or [] if name.strip()]
        needle = (text or "").strip().casefold()
        wanted_keywords = [k.strip().casefold() for k in keywords or [] if k.strip()]
        types = {t.strip().casefold() for t in file_types or [] if t.strip()}
        found = []
        for entry in self.cards:
            if ids is not None and entry.id not in ids and not (  # ADD-09
                    entry.is_group and any(m.id in ids for m in entry.member_models)):
                continue
            if (wanted or direct) and not _within(entry.path, wanted, direct):
                continue
            if own and not entry.is_own_creation:  # OWN-04
                continue
            if types and not types & entry.filter_keys:  # one of the selected types (Q-058)
                continue
            if needle and not _matches_text(entry, needle):
                continue
            entry_keywords = {k.casefold() for k in entry.keywords}
            if any(k not in entry_keywords for k in wanted_keywords):
                continue
            found.append(entry)
        if sort == "added":
            found.sort(key=lambda e: e.created_at, reverse=True)
        elif sort == "modified":
            found.sort(key=lambda e: e.updated_at, reverse=True)
        return found

    def category_tree(self) -> CategoryTree:
        """DEP-02, DEP-03: every level with the cards at and below it (Q-130: a group counts once); levels are
        compared ignoring case (CAT-09), the spelling first met is shown."""
        top = CategoryLevel("", ())
        index: dict[tuple[str, ...], CategoryLevel] = {}
        for card in self.cards:
            level = top
            for depth, name in enumerate(card.path, start=1):
                key = tuple(n.casefold() for n in card.path[:depth])
                child = index.get(key)
                if child is None:
                    child = index[key] = CategoryLevel(name, level.path + (name,))
                    level.children.append(child)
                child.count += 1
                child.groups += card.is_group
                level = child
            level.direct += 1

        def order(level: CategoryLevel) -> None:
            level.children.sort(key=lambda c: _sort_key(c.name))
            for child in level.children:
                order(child)

        order(top)
        return CategoryTree(top.children, top.direct)

    def file_type_counts(self) -> list[tuple[str, str, int]]:
        """(key, label, number of models) for the file type filter (OVR-08)."""
        offered = [*filter_types(), (IMAGE_FILES, "Image files"), (ARCHIVES, "Archives"),
                   (OTHER_FILES, "Other files")]  # FIL-02, ZIP-09
        return [(key, label, sum(1 for m in self.cards if key in m.filter_keys)) for key, label in offered]

    def own_creation_count(self) -> int:
        """Cards of own creations for the filter (OWN-04; a group counts once, Q-130)."""
        return sum(1 for card in self.cards if card.is_own_creation)

    def keyword_counts(self, cards: bool = False) -> list[tuple[str, int]]:
        """The keywords in use with the number of their models, or of their cards in the overview, where a group counts
        once (KEY-05, GRP-04); the spelling first met is kept (KEY-04a)."""
        counts: dict[str, list] = {}
        for item in self.cards if cards else self.models:
            for keyword in item.keywords:
                entry = counts.setdefault(keyword.casefold(), [keyword, 0])
                entry[1] += 1
        return [(name, count) for name, count in sorted(counts.values(), key=lambda e: _sort_key(e[0]))]
