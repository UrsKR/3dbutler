"""What "Add folder / archive" finds in the source and what each answer makes of it (CLN-10, CLN-14, CLN-15): the
source gets the same test as the library. The source is only read; carry_out() copies into the library."""

import shutil
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING

from .category_paths import WithPath
from .discovery import source_links
from .download_details import THINGIVERSE_MODELS, read_shared
from .filetypes import is_ignored, is_model_file
from .folder_import import import_folder
from .group_import import GroupMember, find_members, import_group
from .groups import GROUP_RECORD_NAME
from .ignoring import folder_ignored, keep_separate
from .import_details import UNREADABLE, one_model, title_of
from .import_details import group as group_details
from .importer import Details, UploadedFile, import_model, plan_target
from .library import (
    INSIDE_FOLDER,
    ProblemKind,
    Question,
    Reason,
    all_model_files,
    download_folder,
    list_files,
    model_folders,
    scan_library,
)
from .placing import remove_empty
from .sidecar import SIDECAR_NAME
from .sorting import GROUP, IGNORE, ONE, SEVERAL, look
from .splitting import can_split, propose
from .subfolders import file_inside, info_inside
from .text import one_line

if TYPE_CHECKING:
    from .known_models import Known

IGNORED = "ignored"
NOT_IN_A_MODEL = "belongs to none of the models"
NOT_A_MEMBER = "no model files directly in it"  # CLN-26


@dataclass
class Found:
    """A folder that is imported or asked about as a whole."""

    folder: Path
    reason: Reason | None = None  # why it is unclear
    group: bool = False  # it has a group record


@dataclass
class Part:
    """One of the models that "Several models" makes."""

    title: str
    path: tuple[str, ...]
    folder: Path
    names: list[str]  # its files, as paths in folder
    details: Details
    links: list[str] = field(default_factory=list)  # from the link files of the folder it is made from (Q-430)


@dataclass
class Plan:
    """What an answer does."""

    parts: list[Part] = field(default_factory=list)  # for "Several models"
    members: list[GroupMember] = field(default_factory=list)  # for "A group"
    details: Details = field(default_factory=Details)  # of the one model or the group itself (CLN-17)
    left: list[str] = field(default_factory=list)  # what is not imported, as paths in the folder
    later: list[str] = field(default_factory=list)  # sub-folders that are asked about afterwards, relative to the source

    @property
    def titles(self) -> list[str]:
        return [part.title for part in self.parts]

    @property
    def models(self) -> list[Details]:
        """What each of the new models brings along; for "One model", the plan's own details."""
        return [each.details for each in [*self.parts, *self.members]] or [self.details]

    @property
    def brought(self) -> int:
        """How many of the new models have details."""
        return sum(1 for details in self.models if details.record)

    @property
    def left_out(self) -> list[str]:
        """CLN-17: the details that are not taken over, for the user."""
        own = list(self.details.left_out)
        return own + [f"{text} ({each.title if isinstance(each, Part) else each.name})"
                      for each in [*self.parts, *self.members] for text in each.details.left_out]

    def spell(self, spelling: dict[str, str]) -> None:
        for details in [self.details, *self.models]:
            details.spell(spelling)


@dataclass
class BulkCandidate(WithPath):
    """A row of the list: a folder with its possible answers."""

    source: Path
    relative: str  # "." for the source folder itself
    title: str
    path: tuple[str, ...]  # DEP-11
    files: int
    target: Path
    reason: Reason | None = None
    answers: list[str] = field(default_factory=lambda: [ONE])
    answer: str = ONE  # "" for none yet
    plans: dict[str, Plan] = field(default_factory=dict)
    folders: list[str] = field(default_factory=list)  # of an unclear folder: its sub-folders with model files
    selected: bool = True
    error: str = ""  # why it was not imported last time (CLN-14)
    known: "list[Known]" = field(default_factory=list)  # what it seems to be in the library (ADD-58)

    @property
    def imports(self) -> bool:
        return self.answer not in ("", IGNORE)

    @property
    def plan(self) -> Plan:
        return self.plans.get(self.answer, Plan())

    @property
    def brings_details(self) -> bool:
        """Q-351."""
        return any(plan.brought or plan.details.record for plan in self.plans.values())

    @property
    def unreadable(self) -> bool:
        """CLN-24: the folder's own record cannot be read."""
        return any(UNREADABLE in plan.details.left_out for plan in self.plans.values())


def _inside(path: Path, others: dict[Path, "Found"]) -> bool:
    return any(parent in others for parent in path.parents)


def sub_folders(folder: Path) -> list[Path]:
    return sorted((p for p in folder.iterdir() if p.is_dir() and not is_ignored(p.name) and not folder_ignored(p)),
                  key=lambda p: p.name.casefold())


def _inner_folders(folder: Path) -> list[Path]:
    """The sub-folders that are looked at on their own when the folder becomes several models. Those in the folder "files" of
    a download from Thingiverse count as if they were directly in it (TDL-06)."""
    download = download_folder(folder)
    return [inner for sub in sub_folders(folder) for inner in (sub_folders(sub) if sub.name == download else [sub])]


def find(top: Path, opened: frozenset[Path] = frozenset()) -> tuple[list[Found], list[tuple[Path, str]]]:
    """The folders in top, or top itself, and what is not imported, with the reason. Of folders inside each other,
    only the highest counts; those of opened are looked into instead. Only reads."""
    scan = scan_library(top.parent, top)
    found = {m.directory: Found(m.directory) for m in scan.models} | {p: Found(p) for p in scan.candidates}
    found |= {g.directory: Found(g.directory, group=True) for g in scan.groups}
    skipped = [(folder / name if name else folder, IGNORED) for folder, name in scan.ignored]
    skipped += [(path, f"it could not be read: {reason}") for path, reason in scan.unreadable]  # Q-429
    nested = []
    for problem in scan.problems:
        path = problem.path
        if problem.kind is ProblemKind.NESTED:  # a loose file next to models: here nothing can be left where it is
            found[path] = Found(path, Reason.OWN_FILES)
        elif problem.kind in (ProblemKind.INVALID_SIDECAR, ProblemKind.DUPLICATE_ID):
            group = (path / GROUP_RECORD_NAME).is_file() and not (path / SIDECAR_NAME).is_file()
            inner = not group and model_folders(path)[1]
            found[path] = Found(path, Reason.INNER_MODEL if inner else None, group)
        elif problem.kind in (ProblemKind.INSIDE_NESTED, ProblemKind.NESTED_GROUP):
            nested.append((path, INSIDE_FOLDER if problem.kind is ProblemKind.INSIDE_NESTED else problem.kind.value))
    found |= {q.path: Found(q.path, q.reason) for q in scan.questions}
    highest = [f for path, f in found.items() if not _inside(path, found)]
    skipped += [(path, reason) for path, reason in nested if not _inside(path, found) and path not in found]
    result = []
    for each in highest:
        if each.folder in opened:
            for sub in _inner_folders(each.folder):
                result += find(sub, opened)[0]  # what is ignored there is in skipped already
        else:
            result.append(each)
    return result, skipped


def _details_inside(own: Details, folder: str) -> Details:
    """Q-436: the details of the folder around it, for a sub-folder without a record that becomes a model."""
    old = own.record
    return Details(replace(old, file_info=info_inside(old.file_info, folder),
                           preview_file=file_inside(old.preview_file, folder)))


def _several(found: Found, source: Path, at) -> Plan:
    """The proposal of SPL-02 for the folder's own files; its clear sub-folders are models as they are."""
    top, plan = found.folder, Plan()
    download = download_folder(top)
    folder = top / (download or "")  # with the model files
    models, others = propose([f.name for f in list_files(folder)])
    if (folder / SIDECAR_NAME).is_file():  # SPL-07: each gets the details of the folder's record
        own = one_model(folder)
        own.file_info, own.left_out = {}, [text for text in own.left_out if text == UNREADABLE]
    else:
        own = Details(found=read_shared(folder))
    links = source_links(folder)
    plan.parts = [Part(m.title, at(folder), folder, m.files, own, links) for m in models]
    if len(plan.parts) == 1 and own.record:
        plan.parts[0].title = own.record.title
    if own.left_out:  # once, not for each of them
        plan.details.left_out, own.left_out = own.left_out, []
    plan.left = [(folder / name).relative_to(top).as_posix() for name in others]
    if download:
        plan.left += [f.name for f in list_files(top)]
    for sub in _inner_folders(top):
        inner = find(sub)[0]
        for each in inner:
            if each.reason or each.group:
                plan.later.append(each.folder.relative_to(source).as_posix())
            else:
                plan.parts.append(Part(title_of(each.folder), at(each.folder.parent), each.folder,
                                       [f.name for f in all_model_files(each.folder)],
                                       _details_inside(own, each.folder.relative_to(folder).as_posix())
                                       if own.record and not (each.folder / SIDECAR_NAME).is_file() else one_model(each.folder)))
        if not inner and all_model_files(sub):
            plan.left.append(f"{sub.relative_to(top).as_posix()}/")
    return plan


def rows(root: Path, source: Path, found: list[Found], for_all: tuple[str, ...], base: tuple[str, ...],
         as_group: bool = False) -> Iterator[BulkCandidate]:
    """A row for each folder with model files, without its target; base is the category path of the source's own level.
    as_group: the rows become members of one group (GRP-28), so each is one model (CLN-03)."""
    def at(folder: Path) -> tuple[str, ...]:
        """The category path that a folder of the source becomes (DEP-11); the folder "files" is no level (TDL-06)."""
        if for_all:
            return for_all
        levels = [level for level in (folder, *folder.parents) if level.is_relative_to(source) and level != source]
        return (*base, *(level.name.strip() for level in reversed(levels) if level.name.strip() and not (
            level.name.casefold() == THINGIVERSE_MODELS and download_folder(level.parent) == level.name)))

    for each in found:
        folder = each.folder
        files = all_model_files(folder)
        if not any(is_model_file(f.name) for f in files):
            continue
        path = for_all or (base if folder == source else at(folder.parent))
        row = BulkCandidate(folder, folder.relative_to(source).as_posix(),
                            one_line(folder.name) if each.reason is Reason.MODELS else title_of(folder), path, len(files), root,
                            each.reason)
        members, left = find_members(folder)
        if each.group and members:
            row.answers = [GROUP]
        elif each.reason:
            view = look(folder.parent, Question(folder, each.reason), strict=False)  # CLN-34
            row.answers = [*(a for a in view.answers if a != IGNORE), IGNORE]
            row.folders = [name for name, _ in view.folders]
        elif can_split(f.name for f in list_files(folder / (download_folder(folder) or ""))):
            row.answers = [ONE, SEVERAL]
        if as_group:
            row.answers = [a for a in row.answers if a in (ONE, IGNORE)] or [ONE]
        row.answer = "" if each.reason is Reason.OWN_FILES else row.answers[0]  # CLN-04
        if ONE in row.answers:
            row.plans[ONE] = Plan(details=one_model(folder, each.reason))
        if SEVERAL in row.answers:
            row.plans[SEVERAL] = _several(each, source, at)
        if GROUP in row.answers:
            row.plans[GROUP] = Plan(members=members, left=[f"{name}/" for name in left], details=group_details(folder))
        yield row


def carry_out(root: Path, row: BulkCandidate, label: str) -> list[Path]:
    """Import a row as answered; returns the new model folders, or the one group folder. All or nothing (ADD-45)."""
    category = "/".join(row.path)
    if row.answer == GROUP:
        return [import_group(root, row.source, row.title, category, label=label, members=row.plan.members,
                             details=row.plan.details)]
    if row.answer != SEVERAL:
        return [import_folder(root, row.source, row.title, category, keywords=[label], whole=True,
                              details=row.plan.details)]
    made: list[Path] = []
    created: list[Path] = []
    try:
        for part in row.plan.parts:
            levels = plan_target(root, part.title, part.path)[1][:-1]
            made.append(import_model(root, part.title, [UploadedFile.from_model(part.folder, n) for n in part.names],
                                     category="/".join(part.path), keywords=[label], source_urls=part.links, details=part.details))
            created += levels
        for level in {folder.parent for folder in made} - {root}:  # the user has said that they are separate (CLN-12)
            if any(q.path == level and q.reason is Reason.MODELS for q in scan_library(level.parent, level).questions):
                keep_separate(level)
    except BaseException:
        for folder in made:
            shutil.rmtree(folder, ignore_errors=True)
        remove_empty(created)
        raise
    return made
