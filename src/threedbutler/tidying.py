"""Tidying file names: the renaming of a title change, applied with the current title (SPEC-034 TDY-01 to
TDY-06; decisions D-1 to D-3). The rules themselves stay in renaming.py, so both always agree."""

from pathlib import Path

from .groups import GroupRecord, noun
from .library import FileEntry, list_files
from .naming import sanitize_name
from .parts import direct_files, missing_part_names, part_names
from .renaming import (
    FileRename,
    RenamePlan,
    conflicts,
    follow_leaders,
    gcode_leaders,
    plan_rename,
    single_part,
    split_name,
)
from .sidecar import ModelRecord

Record = ModelRecord | GroupRecord


def plan_tidy(directory: Path, record: Record) -> RenamePlan:
    """TDY-02: as if the title had been changed away and back."""
    return plan_rename(directory, record, record.title)


def tidy_offered(files: list[FileEntry], record: Record, plan: RenamePlan) -> bool:
    """TDY-01: single-part, or every CAD and printable file has a part name; and something would change."""
    if not plan.changes:
        return False
    files = direct_files(files)  # SPEC-059 SUB-06
    if single_part(files, record):
        return True
    missing, total = missing_part_names(files, part_names(record.file_info))
    return total > 0 and missing == 0


def _file_renames(directory: Path, record: Record) -> list[FileRename]:
    """TDY-04: per file, its tidy name. A file with a part name (in a multi-part model) is named
    `<title> - <part name>`; any other file gets the name of TDY-02."""
    files = list_files(directory)
    multi_part = not single_part(files, record)
    names = part_names(record.file_info)
    title = sanitize_name(record.title)
    renames = []
    for entry in plan_tidy(directory, record).files:
        part = names.get(entry.old)
        if multi_part and part:
            entry = FileRename(entry.old, sanitize_name(f"{title} - {part}{split_name(entry.old)[1]}"),
                               entry.category, part)
        renames.append(entry)
    return follow_leaders(renames, gcode_leaders(files), names)


def tidy_names(directory: Path, record: Record) -> dict[str, str]:
    """TDY-04: the new name of every file whose tidy name differs from its name. G-code files named like a model
    file are renamed with it, never alone (Q-403)."""
    followers = gcode_leaders(list_files(directory))
    return {f.old: f.new for f in _file_renames(directory, record) if f.changed and f.old not in followers}


def tidied_along(directory: Path) -> dict[str, list[str]]:
    """TDY-05: per model file, the G-code files that are renamed with it (Q-403)."""
    along: dict[str, list[str]] = {}
    for follower, leader in gcode_leaders(list_files(directory)).items():
        along.setdefault(leader, []).append(follower)
    return along


def plan_tidy_file(directory: Path, record: Record, name: str) -> RenamePlan | None:
    """TDY-05: renames only this file and the G-code files that follow it; None if it is not a file of the model or
    follows another one."""
    if name in gcode_leaders(list_files(directory)):
        return None
    along = tidied_along(directory).get(name, [])
    entries = [f for f in _file_renames(directory, record) if f.old == name or f.old in along]
    if not any(f.old == name for f in entries):
        return None
    entries.sort(key=lambda f: f.old != name)  # the file itself first
    plan = RenamePlan(directory, directory, record.title.strip(), entries, noun=noun(record))
    plan.conflicts = conflicts(plan, directory)
    return plan
