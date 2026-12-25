"""Importing a folder as a group (SPEC-014 GRP-28, GRP-30; SPEC-050 CLN-10). The source folder is only read."""

import shutil
from dataclasses import dataclass, field
from pathlib import Path

from .category_paths import levels_of
from .filetypes import is_ignored, is_model_file
from .folder_import import _is_inside
from .groups import GroupRecord, write_group_record
from .ignoring import folder_ignored
from .import_details import one_model, title_of
from .importer import Details, ImportRejected, UploadedFile, plan_target, write_model
from .library import all_model_files, check_root, list_files
from .naming import sanitize_name, unique_dir_name, unique_name
from .sidecar import SIDECAR_NAME, ModelRecord


@dataclass
class GroupMember:
    source: Path
    name: str  # its title: the folder name (GRP-30), or that of its record (SPEC-050 CLN-17)
    files: int  # with those in its sub-folders (SPEC-059 SUB-08)
    details: Details = field(default_factory=Details)


def _sorted(directory: Path) -> list[Path]:
    return sorted((p for p in directory.iterdir() if not is_ignored(p.name)), key=lambda p: p.name.casefold())


def find_members(source: Path) -> tuple[list[GroupMember], list[str]]:
    """The sub-folders that become members, with everything in them: those with model files directly in them or a
    model record (as sorting.look); and the other sub-folders, which are not imported."""
    members: list[GroupMember] = []
    skipped: list[str] = []
    for path in _sorted(source):
        if not path.is_dir() or folder_ignored(path):
            continue
        files = all_model_files(path)
        if any(is_model_file(f.name) and ("/" not in f.name or (path / SIDECAR_NAME).is_file()) for f in files):
            members.append(GroupMember(path, title_of(path), len(files), one_model(path)))
        else:
            skipped.append(path.name)
    return members, sorted(skipped, key=str.casefold)


def _copy(source: Path, target: Path) -> None:
    with source.open("rb") as stream, target.open("xb") as out:
        shutil.copyfileobj(stream, out, length=1024 * 1024)


def import_group(root: Path, source: Path, title: str, category: str | None, subcategory: str | None, *,
                 label: str, members: list[GroupMember] | None = None, details: Details | None = None) -> Path:
    """GRP-30: copy the group's own files and each member's files; write the group record and a sidecar per
    member, labelled. All or nothing (ADD-45). members: the member folders (GRP-28), else those of find_members.
    details: what the group itself takes over (SPEC-050 CLN-17). Returns the group folder."""
    check_root(root)
    if _is_inside(source, root) or _is_inside(root, source):  # ADD-25, ADD-46 b
        raise ImportRejected(f"The folder {source} cannot be imported into the library it belongs to.")
    record = GroupRecord.new(title)  # raises ValueError for an empty title
    path = levels_of(category, subcategory)  # SPEC-048 DEP-06, DEP-07
    found = find_members(source)[0] if members is None else sorted(members, key=lambda m: m.source)
    if not found:
        raise ImportRejected(f"The folder {source} has no folder with model files to import as member.")
    group_dir, created = plan_target(root, record.title, path)
    try:
        group_dir.mkdir(parents=True)
        names: set[str] = set()
        copied: dict[str, str] = {}  # file in the source folder -> file in the group folder
        for entry in list_files(source):  # the group's own files (ADD-43)
            name = unique_name(names, sanitize_name(entry.name))
            names.add(name)
            _copy(source / entry.name, group_dir / name)
            copied[entry.name] = name
        for member in found:
            member_record = ModelRecord.new(member.name)
            member_dir = group_dir / unique_dir_name(group_dir, sanitize_name(member_record.title))
            uploads = [UploadedFile.from_model(member.source, f.name) for f in all_model_files(member.source)]
            new = write_model(member_dir, member_record, uploads, [], keywords=[label],  # ADD-06, ADD-27
                              details=member.details)
            copied |= {f"{member.source.name}/{old}": f"{member_dir.name}/{name}" for old, name in new.items()}
        if details:
            details.fill(record, copied)
        write_group_record(group_dir, record)
    except BaseException:
        for directory in reversed(created):
            shutil.rmtree(directory, ignore_errors=True)
        raise
    return group_dir
