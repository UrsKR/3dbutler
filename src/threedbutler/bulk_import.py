"""Bulk import: copy every model folder below a source folder into the library (ADD-21, ADD-24, ADD-28,
ADD-46, ADD-08; Q-119 option B), and groups (GRP-28, CLN-10). Each folder gets its whole path
inside the source as category path, at any depth (DEP-11). Unclear folders are asked about, and the list is
worked through piece by piece (CLN-10, CLN-14); what a row is and becomes is in import_rows.py. The source is
only read."""

import contextlib
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from .category_paths import PathRefused, WithPath, fitting, parse_levels, propose_path
from .download_details import folder_category
from .group_import import GroupMember, import_group
from .import_rows import NOT_A_MEMBER, NOT_IN_A_MODEL, BulkCandidate, Plan, carry_out, find, rows
from .importer import ImportRejected, plan_target
from .known_models import Known, KnownModels, all_it_can_become, new_group
from .library import check_root, list_files
from .sidecar import SidecarError
from .sorting import GROUP, ONE, SEVERAL
from .text import one_line


@dataclass
class BulkGroup(WithPath):
    """The whole list as one group (GRP-28); relative: the source folder's name."""

    source: Path
    relative: str
    title: str
    path: tuple[str, ...]
    files: int  # the group's own files
    members: list[GroupMember]
    target: Path
    known: list[Known] = field(default_factory=list)  # ADD-58


@dataclass
class Progress:
    """CLN-14: what is done of a source; kept until 3D Butler is closed or another folder is chosen."""

    source: Path
    base: tuple[str, ...] = ()  # the category path of the source's own level, if it was imported as "Several models"
    values: dict = field(default_factory=dict)  # the list's settings
    done: set[str] = field(default_factory=set)  # rows imported or not wanted
    opened: set[str] = field(default_factory=set)  # imported as "Several models": what is left is in their sub-folders
    unticked: set[str] = field(default_factory=set)
    errors: dict[str, str] = field(default_factory=dict)

    @property
    def started(self) -> bool:
        return bool(self.done or self.opened)

    def finish(self, row: BulkCandidate) -> None:
        """The row was imported."""
        self.errors.pop(row.relative, None)
        if row.answer == SEVERAL:
            self.opened.add(row.relative)
            self.done |= {part.folder.relative_to(self.source).as_posix() for part in row.plan.parts
                          if part.folder != row.source}
        else:
            self.done.add(row.relative)


@dataclass
class BulkPreview:
    source: Path
    candidates: list[BulkCandidate]
    skipped: list[tuple[str, str]]  # (relative path, reason)
    group_offered: bool = False  # GRP-28: every listed folder lies directly in the source
    as_group: BulkGroup | None = None  # GRP-28, when chosen
    started: bool = False  # CLN-14: these are the rows that are left

    @property
    def rows(self) -> list[BulkCandidate]:
        return self.candidates

    @property
    def has_choice(self) -> bool:
        """CLN-15: some row can become several models or be asked about."""
        return any(len(row.answers) > 1 for row in self.candidates)

    @property
    def says_becomes(self) -> bool:
        """The list says what each row becomes, unless all are plain models."""
        return self.has_choice or any(row.answer == GROUP or row.plan.left_out for row in self.candidates)


def _inside(path: Path, other: Path) -> bool:
    path, other = path.resolve(), other.resolve()
    return path == other or path.is_relative_to(other)


def check_bulk_source(root: Path, source: Path) -> None:
    """ADD-46, and the reverse: a source containing the library would copy the library into itself."""
    if not source.exists():
        raise ImportRejected(f"{source} does not exist.")
    if not source.is_dir():
        raise ImportRejected(f"{source} is neither a folder nor a ZIP archive.")
    if _inside(source, root):
        raise ImportRejected(f"The folder {source} is inside the library. Put new folders into the library "
                             "with the file manager and rescan the library instead.")
    if _inside(root, source):
        raise ImportRejected(f"The folder {source} contains the library. Choose a folder outside the library.")


def _files(directory: Path) -> int:
    return len(list_files(directory))


def preview_bulk(root: Path, source: Path, category: str | None = None, as_group: bool = False,
                 title: str | None = None, answers: dict[str, str] | None = None, selected: set[str] | None = None,
                 progress: Progress | None = None, known: KnownModels | None = None,
                 categories: list[tuple[str, ...]] | None = None) -> BulkPreview:
    """ADD-21, DEP-11, CLN-10: the folders to import, with the folders between the source and each as category path
    (DEP-11), or the one path for all (category, Q-119 B). GRP-28: with as_group, title and category are the
    group's (None: proposed as in DEP-12). answers and selected are the user's, by relative path; progress says what
    is done already (CLN-14). known: the library to compare the folders with (ADD-58).
    categories: those of the library, for the category in the files of a download (PCA-06). Only reads."""
    check_root(root)
    check_bulk_source(root, source)
    progress = progress or Progress(source)
    for_all = () if as_group else parse_levels(category)  # CAT-09
    found, left_out = find(source, frozenset(source / name for name in progress.opened))
    names = {each.folder: each.folder.relative_to(source).as_posix() for each in found}
    found = [each for each in found if names[each.folder] not in progress.done]
    offered = bool(found) and all(each.folder.parent == source for each in found)
    skipped = [(path.relative_to(source).as_posix(), reason) for path, reason in left_out]
    candidates = []

    def in_files(folder: Path) -> tuple[str, ...]:
        """PCA-06: also for what is left in a folder that became several models."""
        top = source / folder.relative_to(source).parts[0] if folder != source else source
        if not categories or folder != top and top.name not in progress.opened:
            return ()
        levels = folder_category(top)
        return levels and fitting(levels, categories) or ()

    for each in found:
        name = names[each.folder]
        try:
            base = progress.base or (() if for_all or as_group else in_files(each.folder))
            for row in rows(root, source, [each], for_all, base, as_group and offered):
                row.target, _ = plan_target(root, row.title, row.path)
                if answers and name in answers:
                    row.answer = answers[name] if answers[name] in row.answers else ""
                row.selected = name not in progress.unticked if selected is None else name in selected
                row.error = progress.errors.get(name, "")
                if known:
                    row.known = known.like(all_it_can_become(row))
                    if row.known and selected is None and not row.error:  # one that failed was ticked by the user
                        row.selected = False
                candidates.append(row)
        except PathRefused as refused:  # DEP-13: e.g. a level that is a model folder in the library
            skipped.append((name, str(refused)))
        except (OSError, SidecarError) as error:
            skipped.append((name, f"it could not be read: {getattr(error, 'strerror', None) or error}"))
    candidates.sort(key=lambda c: c.relative.casefold())
    skipped.sort(key=lambda s: s[0].casefold())
    preview = BulkPreview(source, candidates, skipped, offered and bool(candidates), started=progress.started)
    if as_group and preview.group_offered:
        preview.as_group = group = _as_group(root, source, candidates, title, category)
        if known:
            group.known = known.like(new_group(group.title, source, []))
    return preview


def _as_group(root: Path, source: Path, candidates: list[BulkCandidate], title: str | None,
              category: str | None) -> BulkGroup:
    """GRP-28: the listed folders as members of one group named after the source; None means proposed (DEP-12)."""
    title = one_line(source.name if title is None else title)
    path = propose_path(source) if category is None else parse_levels(category)
    if not title:
        raise ValueError("Please enter a title.")
    target, _ = plan_target(root, title, path)
    members = [GroupMember(c.source, c.title, c.files, c.plans[ONE].details) for c in candidates]
    return BulkGroup(source, source.name, title, path, _files(source), members, target)


@dataclass
class BulkJob:
    """One bulk import; run() copies the folders one after another (ADD-24, ADD-28)."""

    root: Path
    candidates: list  # BulkCandidate and BulkGroup
    label: str  # ADD-08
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
    stopped: bool = False  # the library cannot be reached any more (Q-426)
    progress: Progress | None = None  # CLN-14
    spelling: dict[str, str] = field(default_factory=dict)  # keywords as the library spells them (KEY-04a)
    with_details: int = 0  # models that brought their details along (CLN-17)
    member_details: int = 0  # the same for members of groups
    not_taken_over: list[tuple[str, str]] = field(default_factory=list)  # (relative, details)

    def __post_init__(self):
        self.total = len(self.candidates)

    @property
    def not_tried(self) -> int:
        """How many folders were left when the import stopped."""
        return self.total - self.done

    def run(self) -> None:
        """ADD-28: it always ends, whatever happens (Q-426)."""
        try:
            for candidate in self.candidates:
                self.current = candidate.relative
                try:
                    self._import(candidate)
                except Exception as error:  # noqa: BLE001 - ADD-24: report and go on
                    if not self.root.is_dir():  # e.g. its disk was disconnected; the rows stay in the list
                        self.stopped = True
                        return
                    reason = getattr(error, "strerror", None) or str(error) or type(error).__name__
                    self.errors.append((candidate.relative, reason))
                    if self.progress and not isinstance(candidate, BulkGroup):
                        self.progress.errors[candidate.relative] = reason
                self.done += 1
        finally:
            self.current = None
            self.finished = True

    def _import(self, candidate) -> None:
        whole = isinstance(candidate, BulkGroup)
        plan = Plan(members=candidate.members) if whole else candidate.plan
        plan.spell(self.spelling)
        if whole:  # CLN-10
            directories = [import_group(self.root, candidate.source, candidate.title, "/".join(candidate.path),
                                        label=self.label, members=candidate.members)]
        else:
            directories = carry_out(self.root, candidate, self.label)
        self._imported(candidate, plan, directories, whole)

    def _imported(self, candidate, plan: Plan, directories: list[Path], whole: bool) -> None:
        if plan.members:
            self.member_details += plan.brought
        else:
            self.with_details += plan.brought
        self.not_taken_over += [(candidate.relative, text) for text in plan.left_out]
        for directory in directories:
            if whole or candidate.answer == GROUP:
                self.imported_groups.append((candidate.relative, directory, len(plan.members)))
            else:
                self.imported.append((candidate.relative, directory))
            if self.on_imported:
                with contextlib.suppress(Exception):  # it is in the library; the next rescan shows it
                    self.on_imported(directory)
        if not whole:
            reason = NOT_A_MEMBER if candidate.answer == GROUP else NOT_IN_A_MODEL
            prefix = "" if candidate.relative == "." else f"{candidate.relative}/"
            self.skipped.extend((prefix + name, reason) for name in plan.left)
        if self.progress and whole:
            self.progress.done |= {m.source.relative_to(candidate.source).as_posix() for m in candidate.members}
        elif self.progress:
            self.progress.finish(candidate)
