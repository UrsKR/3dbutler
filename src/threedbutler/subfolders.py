"""Files in a model's sub-folders (SPEC-059): they are named by their path in the model folder, with "/" on every
platform ("Base/base.stl"), and get the sub-folder's name as part name once."""

from collections.abc import Iterable
from pathlib import PurePosixPath

from .sidecar import ModelRecord

PART_NAME = "part_name"  # the key in file_info (SPEC-027)


def in_sub_folder(name: str) -> bool:
    return "/" in name


def folder_part(name: str) -> str:
    """The part name a file in a sub-folder gets (Q-330): "Base", or "Base / Large" for a deeper one."""
    return " / ".join(part.strip() for part in PurePosixPath(name).parts[:-1])


def moved_info(record: ModelRecord, folder: str) -> dict[str, dict]:
    """What a record says about its files, when they become files of the model around it (SPEC-050 Q-339): part names
    the user gave stay; those taken from a sub-folder are left out, since the path is longer now."""
    found = {}
    for name, info in record.file_info.items():
        if not isinstance(info, dict):
            continue
        if in_sub_folder(name) and info.get(PART_NAME) == folder_part(name):
            info = {key: value for key, value in info.items() if key != PART_NAME}
        if info:
            found[f"{folder}/{name}"] = info
    return found


def set_part_names(record: ModelRecord, names: Iterable[str]) -> list[str]:
    """SUB-03: give each file in a sub-folder its part name, unless it has an entry, which is empty when the user
    cleared it. Changes only record; returns the files that got one."""
    new = []
    for name in names:
        info = record.file_info.get(name)
        info = info if isinstance(info, dict) else {}
        if in_sub_folder(name) and PART_NAME not in info:
            record.file_info[name] = {**info, PART_NAME: folder_part(name)}
            new.append(name)
    return new
