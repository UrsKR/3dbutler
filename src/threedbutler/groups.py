"""The group record `3dbutler-group.json` and the writes a rescan makes for groups (SPEC-014 GRP-09, GRP-11,
GRP-26). Members are ordinary models (Q-127); the group record holds nothing about them."""

from dataclasses import dataclass, field
from pathlib import Path

from .sidecar import (
    SIDECAR_NAME,
    ModelRecord,
    Record,
    SidecarError,
    now_iso,
    read_sidecar,
    write_json,
    write_sidecar,
)

GROUP_RECORD_NAME = "3dbutler-group.json"


@dataclass
class GroupRecord(Record):
    KNOWN = ("id", "title", "description", "preview_file", "file_info", "created_at", "updated_at")  # GRP-09
    NOUN = "group"

    id: str
    title: str
    description: str = ""
    preview_file: str | None = None  # relative to the group folder; may be a member's file (GRP-14)
    file_info: dict[str, dict] = field(default_factory=dict)  # part names of the group's own files
    created_at: str = ""
    updated_at: str = ""
    extra: dict = field(default_factory=dict)


def read_group_record(directory: Path, strict: bool = True) -> GroupRecord:
    return GroupRecord.read(directory / GROUP_RECORD_NAME, strict)


def write_group_record(directory: Path, record: GroupRecord) -> None:
    write_json(directory, GROUP_RECORD_NAME, record.to_dict())


def is_empty_group(directory: Path) -> bool:
    """GRP-26: nothing in the folder but the group record and system files (as LIB-19)."""
    # Imported here: moving imports the library, which imports this module.
    from .moving import METADATA_FILES

    return all(entry.is_file() and (entry.name == GROUP_RECORD_NAME or entry.name.lower() in METADATA_FILES)
               for entry in directory.iterdir())


def remove_empty_group(root: Path, directory: Path) -> bool:
    """GRP-26: delete an empty group with its record, and the category folders that become empty (LIB-19).
    Returns False, changing nothing, if the folder is not empty (any more). Raises OSError."""
    if not is_empty_group(directory):
        return False
    from .moving import remove_empty_directories

    (directory / GROUP_RECORD_NAME).unlink()
    remove_empty_directories(root, directory)
    return True


# --- a model's sidecar or a group's record, where both are handled alike (GRP-16) ---------------------

def record_name(record: "GroupRecord | ModelRecord") -> str:
    return GROUP_RECORD_NAME if isinstance(record, GroupRecord) else SIDECAR_NAME


def noun(record: "GroupRecord | ModelRecord") -> str:
    """For messages: "group" or "model"."""
    return record.NOUN


def read_record(directory: Path) -> "GroupRecord | ModelRecord":
    """The group record of a group folder, otherwise the model's sidecar."""
    if (directory / GROUP_RECORD_NAME).is_file():
        return read_group_record(directory)
    return read_sidecar(directory)


def read_own_record(entry) -> "GroupRecord | ModelRecord":
    """The record of a model or group of the index, read fresh."""
    return read_group_record(entry.directory) if entry.is_group else read_sidecar(entry.directory)


def write_record(directory: Path, record: "GroupRecord | ModelRecord") -> None:
    if isinstance(record, GroupRecord):
        write_group_record(directory, record)
    else:
        write_sidecar(directory, record)


def follow_member_rename(group_dir: Path, old_name: str, new_name: str, files: dict[str, str]) -> None:
    """GRP-24: the group's chosen thumbnail follows a renamed member folder and its renamed files
    (files: old name -> new name). Nothing is written if the thumbnail is not affected. Raises OSError."""
    record = read_group_record(group_dir)
    if not record.preview_file or "/" not in record.preview_file:
        return
    folder, name = record.preview_file.split("/", 1)
    if folder != old_name:
        return
    chosen = f"{new_name}/{files.get(name, name)}"
    if chosen != record.preview_file:
        record.preview_file = chosen
        record.updated_at = now_iso()
        write_group_record(group_dir, record)


def forget_member(group_dir: Path, member_name: str, file: str | None = None) -> None:
    """MEM-07: a member left the group, or only this file of it was deleted (Q-415); a chosen thumbnail among them is
    cleared. Never raises."""
    try:
        record = read_group_record(group_dir)
        folder, _, name = (record.preview_file or "").partition("/")
        if name and folder == member_name and file in (None, name):
            record.preview_file = None
            record.updated_at = now_iso()
            write_group_record(group_dir, record)
    except (OSError, SidecarError):
        pass  # the automatic choice applies once the file is gone (GRP-14)
