"""Importing a folder as a group (SPEC-014 GRP-28, GRP-30; SPEC-050 CLN-10). The source folder is only read."""

import shutil
from dataclasses import dataclass
from pathlib import Path

from .category_paths import levels_of
from .filetypes import is_ignored, is_model_file
from .folder_import import _is_inside
from .groups import GroupRecord, write_group_record
from .ignoring import folder_ignored
from .importer import ImportRejected, UploadedFile, plan_target, write_model
from .library import all_model_files, check_root, list_files
from .naming import sanitize_name, unique_dir_name, unique_name
from .sidecar import SIDECAR_NAME, ModelRecord


@dataclass
class GroupMember:
    source: Path
    name: str  # the folder name; the member's title (GRP-30)
    files: int  # with those in its sub-folders (SPEC-059 SUB-08)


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
            members.append(GroupMember(path, path.name, len(files)))
        else:
            skipped.append(path.name)
    return members, sorted(skipped, key=str.casefold)


def _copy(source: Path, target: Path) -> None:
    with source.open("rb") as stream, target.open("xb") as out:
        shutil.copyfileobj(stream, out, length=1024 * 1024)


def import_group(root: Path, source: Path, title: str, category: str | None, subcategory: str | None, *,
                 label: str, members: list[Path] | None = None) -> Path:
    """GRP-30: copy the group's own files and each member's files; write the group record and a sidecar per
    member, labelled. All or nothing (ADD-45). members: the member folders (GRP-28), else those of find_members.
    Returns the group folder."""
    check_root(root)
    if _is_inside(source, root) or _is_inside(root, source):  # ADD-25, ADD-46 b
        raise ImportRejected(f"The folder {source} cannot be imported into the library it belongs to.")
    record = GroupRecord.new(title)  # raises ValueError for an empty title
    path = levels_of(category, subcategory)  # SPEC-048 DEP-06, DEP-07
    found = [m.source for m in find_members(source)[0]] if members is None else sorted(members)
    if not found:
        raise ImportRejected(f"The folder {source} has no folder with model files to import as member.")
    group_dir, created = plan_target(root, record.title, path)
    try:
        group_dir.mkdir(parents=True)
        names: set[str] = set()
        for entry in list_files(source):  # the group's own files (ADD-43)
            name = unique_name(names, sanitize_name(entry.name))
            names.add(name)
            _copy(source / entry.name, group_dir / name)
        for member in found:
            member_record = ModelRecord.new(member.name)
            member_dir = group_dir / unique_dir_name(group_dir, sanitize_name(member_record.title))
            uploads = [UploadedFile.from_model(member, f.name) for f in all_model_files(member)]
            write_model(member_dir, member_record, uploads, [], keywords=[label])  # ADD-06, ADD-27
        write_group_record(group_dir, record)
    except BaseException:
        for directory in reversed(created):
            shutil.rmtree(directory, ignore_errors=True)
        raise
    return group_dir
