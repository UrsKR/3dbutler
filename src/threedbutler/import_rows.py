"""What "Import folder" finds in the source and what each answer makes of it (SPEC-050 CLN-10, CLN-11, CLN-15): the
source gets the same test as the library. The source is only read; carry_out() copies into the library."""

import shutil
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from .category_paths import WithPath
from .filetypes import is_ignored, is_model_file
from .folder_import import import_folder
from .group_import import find_members, import_group
from .groups import GROUP_RECORD_NAME
from .ignoring import folder_ignored, keep_separate
from .importer import UploadedFile, import_model, plan_target
from .library import (
    INSIDE_FOLDER,
    ProblemKind,
    Question,
    Reason,
    all_model_files,
    list_files,
    model_folders,
    scan_library,
)
from .sidecar import SIDECAR_NAME
from .sorting import GROUP, IGNORE, ONE, SEVERAL, look
from .splitting import can_split, propose

IGNORED = "ignored"
NOT_IN_A_MODEL = "belongs to none of the models"
NOT_A_MEMBER = "no model files directly in it"  # SPEC-014 GRP-27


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


@dataclass
class Plan:
    """What an answer does."""

    parts: list[Part] = field(default_factory=list)  # for "Several models"
    members: list[str] = field(default_factory=list)  # for "A group"
    left: list[str] = field(default_factory=list)  # what is not imported, as paths in the folder
    later: list[str] = field(default_factory=list)  # sub-folders that are asked about afterwards, relative to the source

    @property
    def titles(self) -> list[str]:
        return [part.title for part in self.parts]


@dataclass
class BulkCandidate(WithPath):
    """A row of the list: a folder with its possible answers."""

    source: Path
    relative: str  # "." for the source folder itself
    title: str
    path: tuple[str, ...]  # SPEC-048 DEP-11
    files: int
    target: Path
    reason: Reason | None = None
    answers: list[str] = field(default_factory=lambda: [ONE])
    answer: str = ONE  # "" for none yet
    plans: dict[str, Plan] = field(default_factory=dict)
    folders: list[str] = field(default_factory=list)  # of an unclear folder: its sub-folders with model files
    selected: bool = True
    error: str = ""  # why it was not imported last time (CLN-14)

    @property
    def imports(self) -> bool:
        return self.answer not in ("", IGNORE)

    @property
    def plan(self) -> Plan:
        return self.plans.get(self.answer, Plan())


def _inside(path: Path, others) -> bool:
    return any(other in path.parents for other in others)


def sub_folders(folder: Path) -> list[Path]:
    return sorted((p for p in folder.iterdir() if p.is_dir() and not is_ignored(p.name) and not folder_ignored(p)),
                  key=lambda p: p.name.casefold())


def find(top: Path, opened: frozenset[Path] = frozenset()) -> tuple[list[Found], list[tuple[Path, str]]]:
    """The folders in top, or top itself, and what is not imported, with the reason. Of folders inside each other,
    only the highest counts; those of opened are looked into instead. Only reads."""
    scan = scan_library(top.parent, top)
    found = {m.directory: Found(m.directory) for m in scan.models} | {p: Found(p) for p in scan.candidates}
    found |= {g.directory: Found(g.directory, group=True) for g in scan.groups}
    skipped = [(folder / name if name else folder, IGNORED) for folder, name in scan.ignored]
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
            for sub in sub_folders(each.folder):
                result += find(sub, opened)[0]  # what is ignored there is in skipped already
        else:
            result.append(each)
    return result, skipped


def _several(found: Found, source: Path, at) -> Plan:
    """The proposal of SPL-02 for the folder's own files; its clear sub-folders are models as they are."""
    folder, plan = found.folder, Plan()
    models, others = propose([f.name for f in list_files(folder)])
    plan.parts = [Part(m.title, at(folder), folder, m.files) for m in models]
    plan.left = list(others)
    for sub in sub_folders(folder):
        inner = find(sub)[0] if found.reason else []
        for each in inner:
            if each.reason or each.group:
                plan.later.append(each.folder.relative_to(source).as_posix())
            else:
                plan.parts.append(Part(each.folder.name.strip(), at(each.folder.parent), each.folder,
                                       [f.name for f in all_model_files(each.folder)]))
        if not inner and all_model_files(sub):
            plan.left.append(f"{sub.name}/")
    return plan


def rows(root: Path, source: Path, found: list[Found], for_all: tuple[str, ...], base: tuple[str, ...],
         as_group: bool = False) -> Iterator[BulkCandidate]:
    """A row for each folder with model files, without its target; base is the category path of the source's own level.
    as_group: the rows become members of one group (GRP-28), so each is one model (CLN-03)."""
    def at(folder: Path) -> tuple[str, ...]:
        """The category path that a folder of the source becomes (DEP-11)."""
        return for_all or (*base, *(p.strip() for p in folder.relative_to(source).parts if p.strip()))

    for each in found:
        folder = each.folder
        files = all_model_files(folder)
        if not any(is_model_file(f.name) for f in files):
            continue
        path = for_all or (base if folder == source else at(folder.parent))
        row = BulkCandidate(folder, folder.relative_to(source).as_posix(), folder.name.strip(), path, len(files), root,
                            each.reason)
        members, left = find_members(folder)
        if each.group and members:
            row.answers = [GROUP]
        elif each.reason:
            view = look(folder.parent, Question(folder, each.reason))
            row.answers = [*(a for a in view.answers if a != IGNORE), IGNORE]
            row.folders = [name for name, _ in view.folders]
        elif can_split(f.name for f in list_files(folder)):
            row.answers = [ONE, SEVERAL]
        if as_group:
            row.answers = [a for a in row.answers if a in (ONE, IGNORE)] or [ONE]
        row.answer = "" if each.reason is Reason.OWN_FILES else row.answers[0]  # CLN-04
        if SEVERAL in row.answers:
            row.plans[SEVERAL] = _several(each, source, at)
        if GROUP in row.answers:
            row.plans[GROUP] = Plan(members=[m.name for m in members], left=[f"{name}/" for name in left])
        yield row


def carry_out(root: Path, row: BulkCandidate, label: str) -> list[Path]:
    """Import a row as answered; returns the new model folders, or the one group folder. All or nothing (ADD-45)."""
    category = "/".join(row.path)
    if row.answer == GROUP:
        return [import_group(root, row.source, row.title, category, None, label=label)]
    if row.answer != SEVERAL:
        return [import_folder(root, row.source, row.title, category, "", keywords=[label], whole=True)]
    made: list[Path] = []
    created: list[Path] = []
    try:
        for part in row.plan.parts:
            new = plan_target(root, part.title, part.path)[1]
            made.append(import_model(root, part.title, [UploadedFile.from_model(part.folder, n) for n in part.names],
                                     category="/".join(part.path), keywords=[label]))
            created += new
        for level in {folder.parent for folder in made} - {root}:  # the user has said that they are separate (CLN-12)
            if any(q.path == level and q.reason is Reason.MODELS for q in scan_library(level.parent, level).questions):
                keep_separate(level)
    except BaseException:
        for folder in reversed(created):
            shutil.rmtree(folder, ignore_errors=True)
        raise
    return made
