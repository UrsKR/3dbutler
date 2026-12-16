"""Renaming a model: folder and files follow the title (SPEC-001 LIB-14, LIB-14a, LIB-16; SPEC-027 PRT-02,
PRT-07, PRT-10, PRT-11; decisions D-1 to D-6 of SPEC-001)."""

import hashlib
import json
import os
import uuid
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path, PurePath

from .groups import (
    GROUP_RECORD_NAME,
    GroupRecord,
    follow_member_rename,
    noun,
    record_name,
    write_record,
)
from .library import FileCategory, list_files
from .naming import names_equal, sanitize_name
from .parts import PART_NAME, is_single_part, part_names
from .sidecar import ModelRecord, now_iso

# Replaceable in tests to simulate failures (D-5).
_rename = os.rename

_SEPARATORS = " -_"
_WORD_BREAKS = " -_."  # Q-131: a part name with one of these has more than one word


class RenameFailed(Exception):
    """The rename could not be carried out; what could be undone was undone (LIB-16)."""


@dataclass(frozen=True)
class FileRename:
    old: str
    new: str
    category: FileCategory
    part_after: str | None

    @property
    def changed(self) -> bool:
        return self.old != self.new


@dataclass
class RenamePlan:
    directory: Path
    new_directory: Path
    new_title: str
    files: list[FileRename]
    conflicts: list[str] = field(default_factory=list)
    noun: str = "model"  # "group" for a group folder (SPEC-014 GRP-16)

    @property
    def folder_changed(self) -> bool:
        return self.new_directory.name != self.directory.name

    @property
    def changes(self) -> bool:
        return self.folder_changed or any(f.changed for f in self.files)

    @property
    def cad_affected(self) -> bool:
        """LIB-14a: CAD documents may refer to other files by name."""
        return any(f.changed and f.category is FileCategory.CAD for f in self.files)

    @property
    def signature(self) -> str:
        """D-1: identifies exactly what the preview showed."""
        content = [self.directory.name, self.new_directory.name, [(f.old, f.new) for f in self.files]]
        return hashlib.sha256(json.dumps(content).encode("utf-8")).hexdigest()[:32]


def split_name(name: str) -> tuple[str, str]:
    extension = PurePath(name).suffix
    return (name[:-len(extension)] if extension else name), extension


def _title_forms(title: str) -> list[str]:
    """D-2: the old title as typed and after the naming rule, longest first, case folded."""
    forms = {title.casefold()}
    try:
        forms.add(sanitize_name(title).casefold())
    except ValueError:
        pass
    return sorted(forms, key=len, reverse=True)


def _without_title(stem: str, forms: list[str]) -> str | None:
    """The rest of stem after a leading old title, or None if it does not start with it (D-2)."""
    for form in forms:
        if form and stem.casefold().startswith(form):
            return stem[len(form):]
    return None


def single_part(files, record: ModelRecord | GroupRecord) -> bool:
    """PRT-11; never for a group's own files (SPEC-014 GRP-16)."""
    return not isinstance(record, GroupRecord) and is_single_part(files)


def plan_rename(directory: Path, record: ModelRecord | GroupRecord, new_title: str) -> RenamePlan:
    """The new names of folder and files under LIB-14; record holds the old title and the part names to use.
    For a group, its own files (GRP-16); member folders are entries of the folder and are not renamed."""
    title = sanitize_name(new_title)
    forms = _title_forms(record.title)
    files = list_files(directory)
    names = part_names(record.file_info)
    single = single_part(files, record)
    relevant = [f for f in files if f.category in (FileCategory.CAD, FileCategory.PRINTABLE)]
    rule_zero = bool(relevant) and not single and all(names.get(f.name) for f in relevant)
    per_type = Counter(split_name(f.name)[1].casefold() for f in relevant)
    per_other = Counter(split_name(f.name)[1].casefold() for f in files if f not in relevant)

    renames: list[FileRename] = []
    for entry in files:
        stem, extension = split_name(entry.name)
        part = names.get(entry.name)
        if entry.category in (FileCategory.CAD, FileCategory.PRINTABLE):
            if rule_zero:  # rule 0, PRT-07
                new, after = f"{title} - {part}{extension}", part
            elif per_type[extension.casefold()] == 1:  # rule 1, PRT-10 (not for single-part models, Q-096)
                keeps_old = not single and _without_title(stem, forms) != ""
                new, after = f"{title}{extension}", part or (stem if keeps_old else None)
            else:  # rule 2, D-3
                rest = _without_title(stem, forms)
                new, after = (entry.name if rest is None else f"{title}{rest}{extension}"), part
        else:  # other files (Q-055, Q-097)
            if part is None:
                rest = _without_title(stem, forms)
                part = (stem if rest is None else rest).lstrip(_SEPARATORS) or None
            if (single and part and per_other[extension.casefold()] == 1
                    and any(c in part for c in _WORD_BREAKS)):  # Q-131: a long name becomes the title
                new, after = f"{title}{extension}", None
            else:
                new, after = (f"{title} - {part}{extension}" if part else f"{title}{extension}"), part
        renames.append(FileRename(entry.name, sanitize_name(new), entry.category, after))

    plan = RenamePlan(directory, directory.parent / title, new_title.strip(), renames, noun=noun(record))
    plan.conflicts = conflicts(plan, directory)
    return plan


def conflicts(plan: RenamePlan, directory: Path) -> list[str]:
    """D-4."""
    conflicts: list[str] = []
    by_name: dict[str, list[str]] = {}
    for f in plan.files:
        by_name.setdefault(f.new.casefold(), []).append(f.old)
    for olds in by_name.values():
        if len(olds) > 1:
            new = next(f.new for f in plan.files if f.old == olds[0])
            conflicts.append(f"{' and '.join(olds)} would all be named “{new}”. Change the title or the part names.")
    renamed = {f.old for f in plan.files}
    kept = {entry.name.casefold(): entry.name for entry in directory.iterdir() if entry.name not in renamed}
    for f in plan.files:
        if f.changed and f.new.casefold() in kept:
            conflicts.append(f"{f.old} would be named “{f.new}”, but “{kept[f.new.casefold()]}” is already in the "
                             f"{plan.noun} folder and is not renamed.")
    if plan.folder_changed:
        for entry in directory.parent.iterdir():
            if entry != directory and names_equal(entry.name, plan.new_directory.name):
                conflicts.append(f"{entry} already exists, so the {plan.noun} folder cannot be renamed.")
    return conflicts


def _updated_file_info(record: ModelRecord | GroupRecord, plan: RenamePlan) -> dict:
    """D-6: entries follow their files; the part names of the plan are stored (PRT-02, PRT-10)."""
    moved = {f.old: f for f in plan.files}
    info = {name: entry for name, entry in record.file_info.items() if name not in moved}
    for f in plan.files:
        entry = dict(record.file_info.get(f.old) or {})
        if f.part_after:
            entry[PART_NAME] = f.part_after
        else:
            entry.pop(PART_NAME, None)
        if entry:
            info[f.new] = entry
    return info


def apply_rename(plan: RenamePlan, record: ModelRecord | GroupRecord) -> Path:
    """Carry out the plan and save record with the new title; returns the new folder (D-5). A member of a group
    takes the group's chosen thumbnail along (GRP-24).

    Raises RenameFailed after undoing the steps already done.
    """
    if plan.conflicts:
        raise RenameFailed(" ".join(plan.conflicts))
    directory = plan.directory
    done: list[tuple[Path, Path]] = []  # (from, to) of renames carried out, for undoing
    record_file = record_name(record)
    sidecar_before = (directory / record_file).read_bytes()
    sidecar_written = False
    token = uuid.uuid4().hex[:8]
    changed = [f for f in plan.files if f.changed]
    try:
        temporary = {f.old: directory / f".3dbutler-rename-{token}-{i}" for i, f in enumerate(changed)}
        for f in changed:  # first pass
            _move(directory / f.old, temporary[f.old], done)
        for f in changed:  # second pass
            _move(temporary[f.old], directory / f.new, done)
        record.file_info = _updated_file_info(record, plan)
        if record.preview_file:
            record.preview_file = next((f.new for f in plan.files if f.old == record.preview_file),
                                       record.preview_file)
        record.title = plan.new_title
        record.updated_at = now_iso()
        write_record(directory, record)
        sidecar_written = True
        if plan.folder_changed:
            if names_equal(directory.name, plan.new_directory.name):  # change of case only
                between = directory.parent / f".3dbutler-rename-{token}"
                _move(directory, between, done)
                _move(between, plan.new_directory, done)
            else:
                _move(directory, plan.new_directory, done)
    except OSError as exc:
        problems = _undo(done, directory, sidecar_before if sidecar_written else None, record_file)
        message = f"The {plan.noun} could not be renamed: {exc.strerror or exc}."
        if problems:
            message += " These could not be restored: " + ", ".join(problems) + "."
        else:
            message += " Nothing was changed."
        raise RenameFailed(message) from None
    if isinstance(record, ModelRecord) and (directory.parent / GROUP_RECORD_NAME).is_file():  # GRP-24
        try:
            follow_member_rename(directory.parent, directory.name, plan.new_directory.name,
                                 {f.old: f.new for f in plan.files})
        except (OSError, ValueError):
            pass  # the automatic choice applies when the chosen file is missing (GRP-14)
    return plan.new_directory


def _move(source: Path, target: Path, done: list[tuple[Path, Path]]) -> None:
    _rename(source, target)
    done.append((source, target))


def _undo(done: list[tuple[Path, Path]], directory: Path, sidecar: bytes | None, record_file: str) -> list[str]:
    problems: list[str] = []
    for source, target in reversed(done):
        try:
            _rename(target, source)
        except OSError:
            problems.append(f"{target} (was {source.name})")
    if sidecar is not None:
        try:
            temporary = directory / f".3dbutler-restore-{uuid.uuid4().hex[:8]}"
            temporary.write_bytes(sidecar)
            os.replace(temporary, directory / record_file)
        except OSError:
            problems.append(str(directory / record_file))
    return problems
