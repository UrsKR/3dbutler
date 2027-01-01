""""What is this folder?" (CLN-02, CLN-03): look() gathers what the page shows about an unclear folder, answer() does what
the user chose. No answer here moves a file; "Several models" for a folder with files of its own goes through
splitting.py, and the answers for a folder of ZIP archives through archive_folders.py."""

import hashlib
import os
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from .discovery import new_record
from .filetypes import is_ignored, is_model_file
from .groups import GROUP_RECORD_NAME, GroupRecord, read_group_record, write_group_record
from .ignoring import folder_ignored, ignore_folder, keep_separate
from .library import FileEntry, Question, Reason, download_folder, list_files, model_files
from .sidecar import SIDECAR_NAME, ModelRecord, SidecarError, now_iso, read_sidecar, write_sidecar
from .splitting import take_back
from .subfolders import in_sub_folder, moved_info, set_part_names
from .zipfiles import Archive, is_zip, look_into

ONE, SEVERAL, GROUP, IGNORE = "one", "several", "group", "ignore"  # CLN-03
UNPACK = "unpack"  # ZIP-12

# Replaceable in tests to simulate failures (CLN-08).
_write_model = write_sidecar
_write_group = write_group_record
_remove = os.unlink


class AnswerRefused(ValueError):
    """The answer was not carried out; nothing was changed."""


class FolderChanged(AnswerRefused):
    """The folder is not as it was when the page was opened."""


@dataclass
class FolderView:
    question: Question
    own: list[FileEntry]  # the files directly in the folder
    folders: list[tuple[str, int]]  # sub-folders with model files, at any depth, with their number
    members: list[str]  # the direct sub-folders that would be members of a group
    models: list[tuple[Path, str]]  # inner folders with a model record, with their titles
    groups: list[tuple[Path, str]]  # the same with a group record
    record: ModelRecord | None  # the folder's own (Reason.INNER_MODEL)
    answers: list[str]
    stamp: str  # identifies what the page was made from
    in_group: bool = False
    archives: list[Archive] = field(default_factory=list)  # Reason.ARCHIVES: all of them (ZIP-11, ZIP-16)

    @property
    def preselected(self) -> str:
        """CLN-04, Q-335."""
        return "" if self.question.reason in (Reason.OWN_FILES, Reason.ARCHIVES) else ONE


def _title(directory: Path, read: Callable) -> str:
    try:
        return read(directory).title
    except SidecarError:
        return directory.name


def look(root: Path, question: Question, strict: bool = True) -> FolderView:
    """Only reads. Raises OSError if the folder is gone, and also if its own record cannot be read, unless strict is off."""
    top = question.path
    own = list_files(top)
    folders, members, models, groups = [], [], [], []
    digest = hashlib.sha256()
    for current, dirs, files in os.walk(top):
        folder = Path(current)
        dirs[:] = sorted((d for d in dirs if not is_ignored(d) and not folder_ignored(folder / d)), key=str.casefold)
        name = folder.relative_to(top).as_posix()
        for file in sorted(f for f in files if not is_ignored(f)):
            stat = (folder / file).stat()
            digest.update(f"{name}/{file}\0{stat.st_size}\0{stat.st_mtime_ns}\0".encode("utf-8", "surrogatepass"))
        if folder == top:
            continue
        count = sum(1 for f in list_files(folder) if is_model_file(f.name))
        if count:
            folders.append((name, count))
        if SIDECAR_NAME in files:
            models.append((folder, _title(folder, read_sidecar)))
        elif GROUP_RECORD_NAME in files:
            groups.append((folder, _title(folder, read_group_record)))
        if folder.parent == top and (count or SIDECAR_NAME in files or download_folder(folder)):
            members.append(name)
    try:
        record = read_sidecar(top) if (top / SIDECAR_NAME).is_file() else None
    except SidecarError as error:
        if strict:
            raise OSError(str(error)) from error
        record = None
    in_group = any((p / GROUP_RECORD_NAME).is_file() for p in top.parents if p != root and p.is_relative_to(root))
    answers = [ONE]
    if not in_group:  # CLN-03: a group's member folder holds one model
        if question.reason is Reason.KINDS or any(is_model_file(f.name) for f in own):
            answers.append(SEVERAL)
        if members and not groups:  # no group in a group (GRP-10)
            answers.append(GROUP)
    if question.reason is Reason.MODELS:
        answers = [ONE, SEVERAL, *(a for a in answers if a == GROUP)]
    else:
        answers.append(IGNORE)
    archives = []
    if question.reason is Reason.ARCHIVES:
        archives = [look_into(top / f.name) for f in own if is_zip(f.name)]
        if len(archives) == 1:  # ZIP-12
            answers = [UNPACK, IGNORE]
        else:  # ZIP-13, CLN-26
            answers = [ONE, IGNORE] if in_group else [ONE, SEVERAL, GROUP, IGNORE]
    return FolderView(question, own, folders, members, models, groups, record, answers, digest.hexdigest(), in_group,
                      archives)


def losses(view: FolderView, what: str) -> list[str]:
    """CLN-07: the models whose details "One model" removes; the details of the model that a group cannot hold."""
    if what == ONE and view.question.reason is not Reason.MODELS:  # combining keeps the details (CLN-12)
        return [title for _, title in [*view.models, *view.groups]]
    if what == GROUP and view.record:
        r = view.record
        return [label for label, value in (("Keywords", r.keywords), ("Creator", r.creator_name),
                                           ("License", r.license), ("Source links", r.source_urls)) if value]
    return []


def answer(root: Path, question: Question, what: str, label: str, seen: str) -> None:
    """Carry out an answer; label is the keyword of adopted models, seen the stamp of the page. Raises
    AnswerRefused and leaves everything as it was if that is not possible (CLN-08, LIB-16)."""
    folder = question.path
    undo: list[Callable[[], None]] = []
    try:
        view = look(root, question)
        if view.stamp != seen:
            raise FolderChanged(f"{folder.name} has changed since the page was opened. Nothing was changed.")
        if what not in view.answers:
            raise AnswerRefused(f"This answer is not possible for {folder.name}. Nothing was changed.")
        if question.reason is Reason.ARCHIVES and what != IGNORE:
            raise AnswerRefused(f"The archives in {folder.name} have to be unpacked. Nothing was changed.")
        if what == ONE and question.reason is Reason.MODELS:
            raise AnswerRefused(f"The models in {folder.name} have to be combined. Nothing was changed.")
        if what == ONE:
            make_one_model(view, label, undo)
        elif what == GROUP:
            make_group(view, label, undo)
        elif what == IGNORE:
            ignore_folder(folder)
        elif question.reason in (Reason.KINDS, Reason.MODELS):
            keep_separate(folder)  # the next rescan adopts the sub-folders where they are
        else:
            raise AnswerRefused(f"The files of {folder.name} have to be split first. Nothing was changed.")
    except (OSError, SidecarError) as error:
        left = take_back(undo)
        done = "Not everything could be put back; please check the folder." if left else "Nothing was changed."
        reason = getattr(error, "strerror", None) or error
        raise AnswerRefused(f"The answer for {folder.name} could not be carried out: {reason}. {done}") from None


def remove_record(path: Path, undo: list[Callable[[], None]], remove: Callable) -> None:
    content = path.read_bytes()
    remove(path)
    undo.append(lambda: path.write_bytes(content))


def make_one_model(view: FolderView, label: str, undo: list[Callable[[], None]]) -> None:
    """One record; the sub-folders become parts (SUB-01). The inner records go, so that nothing is a model in
    a model (CLN-07)."""
    folder = view.question.path
    path = folder / SIDECAR_NAME
    record, before = view.record, path.read_bytes() if view.record else None
    if record is None:
        record = new_record(folder, label)
    else:
        record.updated_at = now_iso()
    # the files below the inner records belong to the model as soon as those are gone
    names = [f.name for f in model_files(folder)]
    for inner, _ in [*view.models, *view.groups]:
        try:  # part names the user gave there stay (Q-339)
            old = read_sidecar(inner) if (inner / SIDECAR_NAME).is_file() else read_group_record(inner)
            record.file_info |= moved_info(old, inner.relative_to(folder).as_posix())
        except SidecarError:
            pass  # it cannot be read; the page has named it
        names += [f"{inner.relative_to(folder).as_posix()}/{f.name}" for f in model_files(inner)]
    set_part_names(record, names)
    undo.append(lambda: path.unlink(missing_ok=True) if before is None else path.write_bytes(before))
    _write_model(folder, record)
    for inner, _ in view.models:
        remove_record(inner / SIDECAR_NAME, undo, _remove)
    for inner, _ in view.groups:
        remove_record(inner / GROUP_RECORD_NAME, undo, _remove)


def make_member(folder: Path, label: str, undo: list[Callable[[], None]]) -> None:
    record = new_record(folder, label)
    set_part_names(record, (f.name for f in model_files(folder)))
    undo.append(lambda: (folder / SIDECAR_NAME).unlink(missing_ok=True))
    _write_model(folder, record)


def make_group(view: FolderView, label: str, undo: list[Callable[[], None]]) -> None:
    """A group record; each direct sub-folder with model files is a member, with its own details if it has any."""
    folder = view.question.path
    for name in view.members:
        if not (folder / name / SIDECAR_NAME).is_file():
            make_member(folder / name, label, undo)
    group = GroupRecord.new(view.record.title if view.record else folder.name)
    if view.record:
        group.description, group.preview_file = view.record.description, view.record.preview_file
        group.created_at, group.extra = view.record.created_at, dict(view.record.extra)  # Q-437
        group.file_info = {name: info for name, info in view.record.file_info.items() if not in_sub_folder(name)}
    undo.append(lambda: (folder / GROUP_RECORD_NAME).unlink(missing_ok=True))
    _write_group(folder, group)
    if view.record:
        remove_record(folder / SIDECAR_NAME, undo, _remove)
