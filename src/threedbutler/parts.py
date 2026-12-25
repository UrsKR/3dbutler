"""Part names for the files of a model (SPEC-027 PRT-01, PRT-03 to PRT-05, PRT-08, PRT-09; D-1 to D-5)."""

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import PurePath

from .library import FileCategory, FileEntry
from .naming import sanitize_name
from .sidecar import ModelRecord
from .subfolders import PART_NAME, folder_part, in_sub_folder
from .text import plural

WITHOUT_PART = "Without part name"
_ORDER = {FileCategory.CAD: 0, FileCategory.PRINTABLE: 1, FileCategory.OTHER: 2}


class InvalidPartNames(ValueError):
    """Part names that cannot be saved; problems maps a file name to its message."""

    def __init__(self, problems: dict[str, str]):
        self.problems = problems
        super().__init__("Part names not saved: " + " ".join(problems.values()))


@dataclass
class PartChanges:
    """What the edit form sends: present files, typed part names, and an action per orphaned name."""

    present: list[str]
    names: dict[str, str]
    orphan_actions: dict[str, str] = field(default_factory=dict)  # "keep", "drop" or "assign:<file name>"


def normalize_part_name(text: str) -> str:
    """D-1: trimmed, inner whitespace collapsed; "" means no part name."""
    return re.sub(r"\s+", " ", text).strip()


def part_names(file_info: dict) -> dict[str, str]:
    return {name: info[PART_NAME] for name, info in file_info.items()
            if isinstance(info, dict) and isinstance(info.get(PART_NAME), str) and info[PART_NAME]}


def check_part_names(names: dict[str, str]) -> dict[str, str]:
    """PRT-09, D-3: unusable names and names that would give the same file name under rule 0. Files in sub-folders
    are never renamed and may share a part name (SPEC-059 SUB-04)."""
    problems: dict[str, str] = {}
    seen: dict[tuple[str, str], list[str]] = {}
    for file_name, typed in names.items():
        part = normalize_part_name(typed)
        if not part or in_sub_folder(file_name):
            continue
        try:
            key = (sanitize_name(part).casefold(), PurePath(file_name).suffix.casefold())
        except ValueError:
            problems[file_name] = f"“{part}” for {file_name} does not give a usable file name."
            continue
        seen.setdefault(key, []).append(file_name)
    for files in seen.values():
        if len(files) > 1:
            for file_name in files:
                others = ", ".join(f for f in files if f != file_name)
                problems[file_name] = (f"The part name of {file_name} is already used by {others} "
                                       "(same part name and file type).")
    return problems


def orphaned_parts(file_info: dict, present: Iterable[str]) -> list[tuple[str, str]]:
    """PRT-05, D-5: (old file name, part name) for part names whose file is gone, by file name."""
    files = set(present)
    return sorted((name, part) for name, part in part_names(file_info).items() if name not in files)


def missing_part_names(files: list[FileEntry], names: dict[str, str]) -> tuple[int, int]:
    """PRT-08: (CAD and printable files without part name, CAD and printable files)."""
    relevant = [f for f in files if f.category in (FileCategory.CAD, FileCategory.PRINTABLE)]
    return sum(1 for f in relevant if not normalize_part_name(names.get(f.name) or "")), len(relevant)


def shown_part_names(files: list[FileEntry], file_info: dict) -> dict[str, str]:
    """SPEC-045 PNF-01: file name -> part name for every file with one, when all CAD and printable files have
    a part name (the condition of rule 0, PRT-07; Q-207) and no part name occurs twice for a file type
    (SPEC-059 SUB-05); otherwise empty, and so for single-part models (PRT-11, Q-211)."""
    if is_single_part(files):
        return {}
    names = part_names(file_info)
    missing, total = missing_part_names(files, names)
    if total == 0 or missing:
        return {}
    shown = {f.name: part for f in files if (part := normalize_part_name(names.get(f.name) or ""))}
    kinds = {(part.casefold(), PurePath(name).suffix.casefold()) for name, part in shown.items()}
    return shown if len(kinds) == len(shown) else {}


def short_names(files: Iterable[FileEntry], names: dict[str, str]) -> dict[str, str]:
    """SPEC-059 SUB-02: the names without the sub-folder, for files whose part name still repeats it. For pages
    that show the part name next to the file name."""
    return {f.name: PurePath(f.name).name for f in files if in_sub_folder(f.name)
            and normalize_part_name(names.get(f.name) or "") == normalize_part_name(folder_part(f.name))}


def is_single_part(files: Iterable[FileEntry]) -> bool:
    """PRT-11 (Q-094, Q-098): no CAD format and no printable format (extension, case ignored) occurs twice, and none
    is in a sub-folder (SPEC-059 SUB-06)."""
    relevant = [f.name for f in files if f.category in (FileCategory.CAD, FileCategory.PRINTABLE)]
    formats = [PurePath(name).suffix.casefold() for name in relevant]
    return not any(in_sub_folder(name) for name in relevant) and len(formats) == len(set(formats))


def direct_files(files: Iterable[FileEntry]) -> list[FileEntry]:
    """The files directly in the folder, the only ones a rename changes (SPEC-059 SUB-06)."""
    return [f for f in files if not in_sub_folder(f.name)]


def rename_note(files: list[FileEntry], names: dict[str, str], title: str) -> str | None:
    """PRT-08, SPEC-059 SUB-06: the note of the edit page's part names, for the files a rename changes."""
    direct = direct_files(files)
    if len(direct) < len(files) and is_single_part(direct):
        if missing_part_names(direct, {})[1] == 0:
            return None
        return f"Renaming the model names the CAD and printable files directly in its folder “{title}.<extension>”."
    return rule_zero_note(*missing_part_names(direct, names), title)


def single_part_note(files: Iterable[FileEntry], title: str) -> str | None:
    """D-6; no note when the model has no CAD or printable file."""
    if not any(f.category in (FileCategory.CAD, FileCategory.PRINTABLE) for f in files):
        return None
    return ("This model has a single part, so renaming the model names its CAD and printable files "
            f"“{title}.<extension>”.")


def rule_zero_note(missing: int, total: int, title: str, noun: str = "model") -> str | None:
    """D-4; the browser repeats this wording in edit.js. noun is "group" on a group's edit page (GRP-16)."""
    if total == 0:
        return None
    if missing == 0:
        return (f"Every CAD and printable file has a part name, so renaming the {noun} "
                f"will use the pattern “{title} - part name”.")
    verb = "has" if missing == 1 else "have"
    return (f"{plural(missing, 'CAD or printable file')} {verb} no part name yet. "
            f"Renaming the {noun} names files by part name only when all have one.")


def sorted_files(files: Iterable[FileEntry]) -> list[FileEntry]:
    return sorted(files, key=lambda f: (_ORDER[f.category], in_sub_folder(f.name), f.name.casefold(), f.name))


def group_by_part(files: list[FileEntry], names: dict[str, str]) -> list[tuple[str, list[FileEntry]]]:
    """PRT-03, D-2: one group per part name (case ignored), alphabetical, then the files without one."""
    groups: dict[str, list[FileEntry]] = {}
    without: list[FileEntry] = []
    for entry in sorted_files(files):
        part = normalize_part_name(names.get(entry.name) or "")
        if part:
            groups.setdefault(part.casefold(), []).append(entry)
        else:
            without.append(entry)
    result = [(normalize_part_name(names[members[0].name]), members) for _, members in sorted(groups.items())]
    if without:
        result.append((WITHOUT_PART, without))
    return result


def apply_part_changes(record: ModelRecord, changes: PartChanges) -> None:
    """D-1, D-5: change record.file_info in place; raises InvalidPartNames and then changes nothing."""
    present = set(changes.present)
    stored = part_names(record.file_info)
    names = {name: normalize_part_name(changes.names.get(name, stored.get(name, ""))) for name in changes.present}
    problems: dict[str, str] = {}
    orphans = dict(orphaned_parts(record.file_info, present))
    removed: list[str] = []
    for old_name, action in changes.orphan_actions.items():
        if old_name not in orphans:
            continue
        if action == "drop":
            removed.append(old_name)
        elif action.startswith("assign:"):
            target = action.removeprefix("assign:")
            if target not in present:
                problems[old_name] = f"{target} is not a file of this model."
            elif names[target]:
                problems[target] = (f"{target} already has a part name; clear it to assign "
                                    f"“{orphans[old_name]}”.")
            else:
                names[target] = orphans[old_name]
                removed.append(old_name)
    if not problems:
        problems = check_part_names(names)
    if problems:
        raise InvalidPartNames(problems)
    for old_name in removed:
        del record.file_info[old_name]
    for name, part in names.items():
        info = dict(record.file_info.get(name) or {})
        if part:
            info[PART_NAME] = part
        elif in_sub_folder(name) and PART_NAME in info:
            info[PART_NAME] = ""  # cleared, so that it is not filled in again (SPEC-059 SUB-03)
        else:
            info.pop(PART_NAME, None)
        if info:
            record.file_info[name] = info
        else:
            record.file_info.pop(name, None)
