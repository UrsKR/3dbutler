"""The group record `3dbutler-group.json` and the writes a rescan makes for groups (SPEC-014 GRP-09, GRP-11,
GRP-26). Members are ordinary models (Q-127); the group record holds nothing about them."""

import json
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from .sidecar import (
    SCHEMA_VERSION,
    SIDECAR_NAME,
    ModelRecord,
    SidecarError,
    now_iso,
    read_sidecar,
    write_json,
    write_sidecar,
)

GROUP_RECORD_NAME = "3dbutler-group.json"

# GRP-09; everything else is preserved untouched (as MOD-07 for models).
_KNOWN = ("id", "title", "description", "preview_file", "file_info", "created_at", "updated_at")


@dataclass
class GroupRecord:
    id: str
    title: str
    description: str = ""
    preview_file: str | None = None  # relative to the group folder; may be a member's file (GRP-14)
    file_info: dict[str, dict] = field(default_factory=dict)  # part names of the group's own files
    created_at: str = ""
    updated_at: str = ""
    extra: dict = field(default_factory=dict)

    @classmethod
    def new(cls, title: str) -> "GroupRecord":
        title = title.strip()
        if not title:
            raise ValueError("A group needs a title.")
        timestamp = now_iso()
        return cls(id=str(uuid.uuid4()), title=title, created_at=timestamp, updated_at=timestamp)

    def to_dict(self) -> dict:
        data = {"schema_version": SCHEMA_VERSION}
        data.update({name: getattr(self, name) for name in _KNOWN})
        data.update(self.extra)
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "GroupRecord":
        version = data.get("schema_version", 1)
        if not isinstance(version, int) or version > SCHEMA_VERSION:
            raise SidecarError(f"written by a newer 3D Butler (schema version {version})")
        if not isinstance(data.get("id"), str) or not data["id"]:
            raise SidecarError("missing id")
        if not isinstance(data.get("title"), str) or not data["title"].strip():
            raise SidecarError("missing title")
        known = {name: data[name] for name in _KNOWN if name in data and data[name] is not None}
        extra = {k: v for k, v in data.items() if k not in _KNOWN and k != "schema_version"}
        try:
            return cls(**known, extra=extra)
        except TypeError as error:
            raise SidecarError(str(error)) from error


def read_group_record(directory: Path) -> GroupRecord:
    path = directory / GROUP_RECORD_NAME
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SidecarError(f"{path}: {error}") from error
    if not isinstance(data, dict):
        raise SidecarError(f"{path}: not a JSON object")
    return GroupRecord.from_dict(data)


def write_group_record(directory: Path, record: GroupRecord) -> None:
    write_json(directory, GROUP_RECORD_NAME, record.to_dict())


def adopt_group(directory: Path) -> GroupRecord:
    """GRP-11: a group record with the trimmed folder name as title; nothing else is written. Raises OSError."""
    record = GroupRecord.new(directory.name)
    write_group_record(directory, record)
    return record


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
    return "group" if isinstance(record, GroupRecord) else "model"


def read_record(directory: Path) -> "GroupRecord | ModelRecord":
    """The group record of a group folder, otherwise the model's sidecar."""
    if (directory / GROUP_RECORD_NAME).is_file():
        return read_group_record(directory)
    return read_sidecar(directory)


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


def forget_member(group_dir: Path, member_name: str) -> None:
    """SPEC-035 MEM-07: a member left the group; a chosen thumbnail among its files is cleared. Never raises."""
    try:
        record = read_group_record(group_dir)
        if record.preview_file and record.preview_file.split("/", 1)[0] == member_name and "/" in record.preview_file:
            record.preview_file = None
            record.updated_at = now_iso()
            write_group_record(group_dir, record)
    except (OSError, SidecarError):
        pass  # the automatic choice applies once the file is gone (GRP-14)
