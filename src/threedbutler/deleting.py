"""Deleting files and models for good (SPEC-029 TRS-01 to TRS-04; Q-118 option A: standard library only)."""

import os
from collections.abc import Iterable
from pathlib import Path

from .filetypes import is_ignored
from .groups import (
    GROUP_RECORD_NAME,
    GroupRecord,
    noun,
    read_record,
    remove_empty_group,
    write_record,
)
from .ignoring import ignore_folder
from .library import RECORD_NAMES, list_files, model_files
from .moving import remove_empty_directories
from .sidecar import SIDECAR_NAME, SidecarError, now_iso
from .text import inner_path

# Replaceable in tests to simulate locked files (TRS-01b, TRS-04).
_unlink = os.unlink


class DeleteFailed(Exception):
    """Nothing or not everything could be deleted; the message says what is left."""


def _reason(exc: OSError) -> str:
    return exc.strerror or str(exc)


def delete_file(directory: Path, name: str) -> None:
    """TRS-01, TRS-01a, TRS-01b: one file of the model (SPEC-059 SUB-01), never the sidecar; for a group, one of
    its own files (SPEC-014 GRP-16), never a member's."""
    record = read_record(directory)
    files = list_files if isinstance(record, GroupRecord) else model_files
    if name not in {f.name for f in files(directory)}:
        raise DeleteFailed(f"{name} is not a file of this {noun(record)}.")
    try:
        _unlink(directory / name)
    except OSError as exc:
        raise DeleteFailed(f"{name} could not be deleted: {_reason(exc)}. Nothing was changed.") from None
    remove_empty_directories(directory, (directory / name).parent)  # a sub-folder left empty (LIB-19)
    record.file_info.pop(name, None)  # part name and anything else stored for the file
    if record.preview_file == name:
        record.preview_file = None  # back to automatic (SPEC-009)
    record.updated_at = now_iso()
    try:
        write_record(directory, record)
    except OSError as exc:
        raise DeleteFailed(f"{name} was deleted, but the {noun(record)} information could not be updated: "
                           f"{_reason(exc)}.") from None


def forget_model(directory: Path) -> None:
    """SPEC-061 DLG-13: the folder is ignored (SPEC-050 CLN-06); its files and its record stay."""
    try:
        ignore_folder(directory)
    except OSError as exc:
        raise DeleteFailed(f"The folder could not be ignored: {_reason(exc)}. Nothing was changed.") from None


def not_shown(directory: Path, shown: int, members: Iterable[Path] = ()) -> tuple[int, list[str]]:
    """TRS-02: what deleting the folder takes with it beyond the files shown: the number of other files, except hidden
    and system ones and 3D Butler's own, and the names of models and groups in it that are no members."""
    members = set(members)
    files, others = 0, []
    for current, folders, names in os.walk(directory):
        folders[:] = [f for f in folders if not is_ignored(f)]
        files += sum(1 for name in names if name not in RECORD_NAMES and not is_ignored(name))
        folder = Path(current)
        if folder != directory and folder not in members and {SIDECAR_NAME, GROUP_RECORD_NAME}.intersection(names):
            try:
                others.append(read_record(folder).title)
            except SidecarError:
                others.append(folder.name)
    return max(files - shown, 0), sorted(others, key=str.casefold)


def delete_model(root: Path, directory: Path) -> None:
    """TRS-02, TRS-03, TRS-04: the whole model folder."""
    root, directory = root.resolve(), directory.resolve()
    if directory == root or not directory.is_relative_to(root) or not (directory / SIDECAR_NAME).is_file():
        raise DeleteFailed(f"{directory} is not a model folder in the library. Nothing was deleted.")
    _delete_tree(root, directory, "model")


def delete_group(root: Path, directory: Path) -> None:
    """SPEC-014 GRP-18: the group folder with all its members and files."""
    root, directory = root.resolve(), directory.resolve()
    if directory == root or not directory.is_relative_to(root) or not (directory / GROUP_RECORD_NAME).is_file():
        raise DeleteFailed(f"{directory} is not a group folder in the library. Nothing was deleted.")
    _delete_tree(root, directory, "group")


def remove_if_empty(root: Path, directory: Path) -> bool:
    """SPEC-014 GRP-26: after a deletion in the app, a group folder with nothing left in it goes. Never raises."""
    try:
        return (directory / GROUP_RECORD_NAME).is_file() and remove_empty_group(root, directory)
    except OSError:
        return False  # stays; reported as a group without members


def _delete_tree(root: Path, directory: Path, what: str) -> None:
    for current, folders, files in os.walk(directory, topdown=False):
        for name in files + [f for f in folders if (Path(current) / f).is_symlink()]:
            try:
                _unlink(Path(current) / name)
            except OSError:
                pass  # reported below with everything else that is left
        try:
            os.rmdir(current)
        except OSError:
            pass
    if directory.exists():
        left = sorted(inner_path(p, directory) for p in directory.rglob("*") if not p.is_dir())
        raise DeleteFailed(f"The {what} was not deleted completely. Left in {directory}: {', '.join(left)}.")
    remove_empty_directories(root, directory.parent)
