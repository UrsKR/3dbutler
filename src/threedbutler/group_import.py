"""Importing a folder as a group (SPEC-014 GRP-27, GRP-30; Q-129). The source folder is only read."""

import shutil
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path

from .filetypes import is_ignored, is_model_file
from .folder_import import _is_inside, _values, category_flags, check_source
from .groups import GroupRecord, write_group_record
from .importer import ImportRejected, UploadedFile, plan_target, write_model
from .library import FileEntry, check_root, list_files
from .naming import sanitize_name, unique_dir_name, unique_name
from .sidecar import ModelRecord


@dataclass
class GroupMember:
    source: Path
    name: str  # the folder name; the member's title (GRP-30)
    files: int  # files directly in it (ADD-43)


@dataclass
class GroupPreview:
    """What importing a folder as a group would create (GRP-27)."""

    source: Path
    title: str
    category: str | None
    subcategory: str | None
    files: list[FileEntry]  # the group's own files
    members: list[GroupMember]
    skipped_directories: list[str]  # relative to the group folder
    target: Path
    category_is_new: bool
    subcategory_is_new: bool
    is_group: bool = True


def _sorted(directory: Path) -> list[Path]:
    return sorted((p for p in directory.iterdir() if not is_ignored(p.name)), key=lambda p: p.name.casefold())


def find_members(source: Path) -> tuple[list[GroupMember], list[str]]:
    """The sub-folders with model files directly in them, and the folders that are not imported: sub-folders
    without model files, and folders below a member (GRP-27)."""
    members: list[GroupMember] = []
    skipped: list[str] = []
    for path in _sorted(source):
        if not path.is_dir():
            continue
        entries = _sorted(path)
        files = [p for p in entries if p.is_file()]
        if any(is_model_file(p.name) for p in files):
            members.append(GroupMember(path, path.name, len(files)))
            skipped.extend(f"{path.name}/{p.name}" for p in entries if p.is_dir())
        else:
            skipped.append(path.name)
    return members, sorted(skipped, key=str.casefold)


def is_group_folder(source: Path) -> bool:
    """GRP-27: model files directly in the folder and at least one member folder."""
    try:
        return (source.is_dir()
                and any(p.is_file() and is_model_file(p.name) for p in _sorted(source))
                and bool(find_members(source)[0]))
    except OSError:
        return False


def preview_group(root: Path, source: Path, title: str | None = None, category: str | None = None,
                  subcategory: str | None = None) -> GroupPreview:
    """GRP-27: the proposal (or the user's values) and the resulting group folder. Only reads."""
    check_root(root)
    check_source(root, source)
    title, category, subcategory = _values(source, title, category, subcategory)
    if not title:
        raise ValueError("Please enter a title.")
    if subcategory and not category:
        raise ValueError("A subcategory needs a category.")
    members, skipped = find_members(source)
    target, _ = plan_target(root, title, category, subcategory)
    category_is_new, subcategory_is_new = category_flags(root, category, subcategory)
    return GroupPreview(source, title, category, subcategory, list_files(source), members, skipped, target,
                        category_is_new, subcategory_is_new)


def _copy(source: Path, target: Path) -> None:
    with source.open("rb") as stream, target.open("xb") as out:
        shutil.copyfileobj(stream, out, length=1024 * 1024)


def import_group(root: Path, source: Path, title: str, category: str | None, subcategory: str | None, *,
                 label: str, members: list[Path] | None = None) -> Path:
    """GRP-30: copy the group's own files and each member's files; write the group record and a sidecar per
    member, labelled. All or nothing (ADD-45). members limits the member folders (GRP-28). Returns the
    group folder."""
    check_root(root)
    if _is_inside(source, root) or _is_inside(root, source):  # ADD-25, ADD-46 b
        raise ImportRejected(f"The folder {source} cannot be imported into the library it belongs to.")
    record = GroupRecord.new(title)  # raises ValueError for an empty title
    category = (category or "").strip() or None
    subcategory = (subcategory or "").strip() or None
    if subcategory and not category:
        raise ValueError("A subcategory needs a category.")
    found = find_members(source)[0]
    if members is not None:
        wanted = set(members)
        found = [m for m in found if m.source in wanted]
    if not found:
        raise ImportRejected(f"The folder {source} has no folder with model files to import as member.")
    group_dir, created = plan_target(root, record.title, category, subcategory)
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
            with ExitStack() as stack:
                uploads = [UploadedFile(f.name, stack.enter_context((member.source / f.name).open("rb")))
                           for f in list_files(member.source)]
                write_model(member_dir, member_record, uploads, [], keywords=[label])  # ADD-06, ADD-27
        write_group_record(group_dir, record)
    except BaseException:
        for directory in reversed(created):
            shutil.rmtree(directory, ignore_errors=True)
        raise
    return group_dir
