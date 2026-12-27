"""Files in a model's sub-folders (SUB-01 to SUB-03): they are named by their path in the model folder, with "/" on every
platform ("Base/base.stl"), and get the sub-folder's name as part name once."""

from collections.abc import Iterable
from pathlib import PurePosixPath

from .sidecar import ModelRecord

PART_NAME = "part_name"  # the key in file_info (PRT-02)


def in_sub_folder(name: str) -> bool:
    return "/" in name


def folder_part(name: str) -> str:
    """The part name a file in a sub-folder gets (Q-330): "Base", or "Base / Large" for a deeper one."""
    return " / ".join(part.strip() for part in PurePosixPath(name).parts[:-1])


def moved_info(record: ModelRecord, folder: str) -> dict[str, dict]:
    """What a record says about its files, when they become files of the model around it (CLN-07, Q-339): part names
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


def info_inside(file_info: dict[str, dict], folder: str) -> dict[str, dict]:
    """The other way round: what a record says about the files in a sub-folder, when that becomes a model of its own.
    Part names taken from the sub-folder are left out, since the path is shorter now."""
    found = {}
    for name, info in file_info.items():
        if name.startswith(f"{folder}/") and isinstance(info, dict):
            if info.get(PART_NAME) == folder_part(name):
                info = {key: value for key, value in info.items() if key != PART_NAME}
            if info:
                found[name.removeprefix(f"{folder}/")] = info
    return found


def file_inside(name: str | None, folder: str) -> str | None:
    """The name of a file in a sub-folder that becomes a model of its own; None for any other file."""
    return name.removeprefix(f"{folder}/") if name and name.startswith(f"{folder}/") else None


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
