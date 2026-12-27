"""Renaming a model: folder and files follow the title (LIB-14, LIB-14a, LIB-16, PRT-02,
PRT-11). The rules named here are those of LIB-14 by their numbers."""

import hashlib
import json
import os
import re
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
from .library import FileCategory, list_files, model_files
from .naming import names_equal, sanitize_name
from .parts import PART_NAME, is_single_part, part_names
from .sidecar import ModelRecord, now_iso

# Replaceable in tests to simulate failures (LIB-16).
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
    noun: str = "model"  # "group" for a group folder (GRP-16)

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
        """LIB-14a: identifies exactly what the preview showed."""
        content = [self.directory.name, self.new_directory.name, [(f.old, f.new) for f in self.files]]
        return hashlib.sha256(json.dumps(content).encode("utf-8")).hexdigest()[:32]


def split_name(name: str) -> tuple[str, str]:
    extension = PurePath(name).suffix
    return (name[:-len(extension)] if extension else name), extension


def _title_forms(title: str) -> list[str]:
    """Rule 4: the old title as typed and after the naming rule, longest first, case folded."""
    forms = {title.casefold()}
    try:
        forms.add(sanitize_name(title).casefold())
    except ValueError:
        pass
    return sorted(forms, key=len, reverse=True)


def _without_title(stem: str, forms: list[str]) -> str | None:
    """The rest of stem after a leading old title, or None if it does not start with it (rule 4). A title within a
    longer word is none (Q-401): "Pencil" does not start with "Pen"."""
    for form in forms:
        if form and stem.casefold().startswith(form):
            rest = stem[len(form):]
            if not rest[:1].isalnum():
                return rest
    return None


def without_group_title(stem: str, title: str) -> str:
    """specs/areas/groups.md GRP-32 (Q-411): "frame" for "Kit - frame" in the group "Kit"; stem itself if it does not
    start with the title or if no letter would be left, as in "Kit 2"."""
    rest = (_without_title(stem, _title_forms(title)) or "").lstrip(_SEPARATORS)
    return rest if any(c.isalpha() for c in rest) else stem


GCODE_SUFFIXES = (".gcode", ".bgcode")


def gcode_leaders(files) -> dict[str, str]:
    """GCO-09 (Q-403): per G-code file that is named like a model file (without extension, case ignored),
    that model file, whose name it follows; a printable file goes before a CAD file."""
    leaders: dict[str, str] = {}
    for category in (FileCategory.CAD, FileCategory.PRINTABLE):  # the later one wins
        for f in files:
            stem, extension = split_name(f.name)
            if f.category is category and extension.casefold() not in GCODE_SUFFIXES:
                leaders[stem.casefold()] = f.name
    return {f.name: leaders[stem.casefold()] for f in files for stem, extension in [split_name(f.name)]
            if extension.casefold() in GCODE_SUFFIXES and stem.casefold() in leaders}


def follow_leaders(renames: list[FileRename], leaders: dict[str, str], names: dict[str, str]) -> list[FileRename]:
    """Q-403: G-code files get the new names of their model files; names holds the part names before. If the model
    file keeps its old name as part name (rule 3), so does a G-code file without one."""
    by_name = {f.old: f for f in renames}
    result = []
    for f in renames:
        if leader := by_name.get(leaders.get(f.old, "")):
            made = None if names.get(leader.old) else leader.part_after
            f = FileRename(f.old, split_name(leader.new)[0] + split_name(f.old)[1], f.category,
                           names.get(f.old) or made)
        result.append(f)
    return result


def _folder_name(directory: Path, name: str) -> str:
    """LIB-05: a numbered folder ("Clip (2)") keeps its name while the one without number is taken (Q-402)."""
    numbered = re.fullmatch(r"(.+) \(\d+\)", directory.name)
    if numbered and names_equal(numbered[1], name) and any(
            entry != directory and names_equal(entry.name, name) for entry in directory.parent.iterdir()):
        return directory.name
    return name


def single_part(files, record: ModelRecord | GroupRecord) -> bool:
    """PRT-11; never for a group's own files (GRP-16)."""
    return not isinstance(record, GroupRecord) and is_single_part(files)


def plan_rename(directory: Path, record: ModelRecord | GroupRecord, new_title: str) -> RenamePlan:
    """The new names of folder and files under LIB-14; record holds the old title and the part names to use.
    For a group, its own files (GRP-16); member folders are entries of the folder and are not renamed."""
    title = sanitize_name(new_title)
    forms = _title_forms(record.title)
    files = list_files(directory)
    names = part_names(record.file_info)
    single = single_part(files, record)
    parts_hidden = single_part(model_files(directory, strict=False), record)  # PRT-11: as on the page
    relevant = [f for f in files if f.category in (FileCategory.CAD, FileCategory.PRINTABLE)]
    rule_zero = bool(relevant) and not single and all(names.get(f.name) for f in relevant)
    per_type = Counter(split_name(f.name)[1].casefold() for f in relevant)
    per_other = Counter(split_name(f.name)[1].casefold() for f in files if f not in relevant)

    renames: list[FileRename] = []
    for entry in files:
        stem, extension = split_name(entry.name)
        part = names.get(entry.name)
        if entry.category in (FileCategory.CAD, FileCategory.PRINTABLE):
            if rule_zero:  # rule 2
                new, after = f"{title} - {part}{extension}", part
            elif per_type[extension.casefold()] == 1:  # rule 3 (rule 1 for single-part models, Q-096)
                keeps_old = not single and _without_title(stem, forms) != ""
                new, after = f"{title}{extension}", part or (stem if keeps_old else None)
            else:  # rules 4 and 5
                rest = _without_title(stem, forms)
                new, after = (entry.name if rest is None else f"{title}{rest}{extension}"), part
        else:  # other files, rule 6 (Q-055, Q-097)
            if part is None:
                rest = _without_title(stem, forms)
                part = (stem if rest is None else rest).lstrip(_SEPARATORS) or None
            if (parts_hidden and part and per_other[extension.casefold()] == 1
                    and any(c in part for c in _WORD_BREAKS)):  # rule 7 (Q-131, Q-404)
                new, after = f"{title}{extension}", None
            else:
                new, after = (f"{title} - {part}{extension}" if part else f"{title}{extension}"), part
        renames.append(FileRename(entry.name, sanitize_name(new), entry.category, after))

    renames = follow_leaders(renames, gcode_leaders(files), names)
    plan = RenamePlan(directory, directory.parent / _folder_name(directory, title), new_title.strip(), renames, noun=noun(record))
    plan.conflicts = conflicts(plan, directory)
    return plan


def conflicts(plan: RenamePlan, directory: Path) -> list[str]:
    """LIB-14, LIB-16: why the new names cannot be used; empty if they can."""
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
    """PRT-02: entries follow their files; the part names of the plan are stored (rule 3)."""
    moved = {f.old: f for f in plan.files}
    info = {name: entry for name, entry in record.file_info.items() if name not in moved}
    for f in plan.files:
        info.pop(f.new, None)  # Q-405: left by a missing file of this name
        entry = dict(record.file_info.get(f.old) or {})
        if f.part_after:
            entry[PART_NAME] = f.part_after
        else:
            entry.pop(PART_NAME, None)
        if entry:
            info[f.new] = entry
    return info


def apply_rename(plan: RenamePlan, record: ModelRecord | GroupRecord) -> Path:
    """Carry out the plan and save record with the new title; returns the new folder (LIB-16). A member of a group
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
