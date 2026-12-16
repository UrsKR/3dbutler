"""Tidying file names: the renaming of a title change, applied with the current title (SPEC-034 TDY-01 to
TDY-06; decisions D-1 to D-3). The rules themselves stay in renaming.py, so both always agree."""

from pathlib import Path

from .library import FileEntry, list_files
from .naming import sanitize_name
from .parts import is_single_part, missing_part_names, part_names
from .renaming import FileRename, RenamePlan, conflicts, plan_rename, split_name
from .sidecar import ModelRecord


def plan_tidy(directory: Path, record: ModelRecord) -> RenamePlan:
    """TDY-02: as if the title had been changed away and back."""
    return plan_rename(directory, record, record.title)


def tidy_offered(files: list[FileEntry], record: ModelRecord, plan: RenamePlan) -> bool:
    """TDY-01: single-part, or every CAD and printable file has a part name; and something would change."""
    if not plan.changes:
        return False
    if is_single_part(files):
        return True
    missing, total = missing_part_names(files, part_names(record.file_info))
    return total > 0 and missing == 0


def _file_renames(directory: Path, record: ModelRecord) -> list[FileRename]:
    """TDY-04: per file, its tidy name. A file with a part name (in a multi-part model) is named
    `<title> - <part name>`; any other file gets the name of TDY-02."""
    multi_part = not is_single_part(list_files(directory))
    names = part_names(record.file_info)
    title = sanitize_name(record.title)
    renames = []
    for entry in plan_tidy(directory, record).files:
        part = names.get(entry.old)
        if multi_part and part:
            entry = FileRename(entry.old, sanitize_name(f"{title} - {part}{split_name(entry.old)[1]}"),
                               entry.category, part)
        renames.append(entry)
    return renames


def tidy_names(directory: Path, record: ModelRecord) -> dict[str, str]:
    """TDY-04: the new name of every file whose tidy name differs from its name."""
    return {f.old: f.new for f in _file_renames(directory, record) if f.changed}


def plan_tidy_file(directory: Path, record: ModelRecord, name: str) -> RenamePlan | None:
    """TDY-05: renames only this file; None if it is not a file of the model."""
    entry = next((f for f in _file_renames(directory, record) if f.old == name), None)
    if entry is None:
        return None
    plan = RenamePlan(directory, directory, record.title.strip(), [entry])
    plan.conflicts = conflicts(plan, directory)
    return plan
