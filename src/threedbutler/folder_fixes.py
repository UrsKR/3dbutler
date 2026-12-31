"""Fixing folder problems from the problems list (specs/areas/sorting.md).

FIX-01 "Create model folder": loose model files of a folder are grouped by their names (Q-435); each group moves
into a new folder named by LIB-05, which the following rescan adopts as a model (FIX-05). FIX-02 "Delete folder": only a folder holding nothing but
ignored files, never a subfolder, hidden ones included (Q-188).

A group's own model files are moved into new member folders (GRP-32 to GRP-36).
"""

import shutil
from pathlib import Path

from .discovery import source_links
from .download_details import fill, read_all
from .filetypes import is_ignored, is_model_file
from .groups import GROUP_RECORD_NAME, read_group_record, write_group_record
from .ignoring import IGNORE_NAME, ignored_files
from .linkfiles import is_link_file
from .naming import sanitize_name
from .renaming import without_group_title
from .sidecar import SIDECAR_NAME, ModelRecord, now_iso, write_sidecar
from .splitting import propose


class FixError(Exception):
    """A fix could not be done (completely); the message is shown to the user."""


def _stem(name: str) -> str:
    return Path(name).stem


def _visible_files(folder: Path) -> list[str]:
    skipped = {SIDECAR_NAME, GROUP_RECORD_NAME, IGNORE_NAME, *ignored_files(folder)}  # CLN-06
    return sorted(p.name for p in folder.iterdir()
                  if p.is_file() and not is_ignored(p.name) and p.name not in skipped)


def _unique(taken: set[str], name: str) -> str:
    """LIB-05 collisions, ignoring case as macOS and Windows do: name, 'name (2)', 'name (3)', ..."""
    folded = {n.casefold() for n in taken}
    candidate, number = name, 2
    while candidate.casefold() in folded:
        candidate, number = f"{name} ({number})", number + 1
    return candidate


def plan_model_folders(folder: Path) -> list[tuple[str, list[str]]]:
    """The model folders FIX-01 would create in folder: (folder name, files), sorted by folder name. The files belong
    together as in "By name" of splitting (Q-435)."""
    files = _visible_files(folder)
    groups = []
    for model in propose(files)[0]:
        members = sorted(model.files, key=lambda name: (not is_model_file(name), name))
        groups.append((next(s for s in map(_stem, members) if s.strip().casefold() == model.title.casefold()), members))
    return _with_folder_names(folder, groups)


def _by_exact_name(folder: Path) -> list[tuple[str, list[str]]]:
    """GRP-32: the model files with the same name without extension, ignoring case, and the other files of this name."""
    files = _visible_files(folder)
    groups: dict[str, list[str]] = {}
    for name in files:  # sorted, so the first model file of a group gives its name
        if is_model_file(name):
            groups.setdefault(Path(name).stem.casefold(), []).append(name)
    for name in files:  # other files of the same name move along (FIX-01)
        key = Path(name).stem.casefold()
        if not is_model_file(name) and key in groups:
            groups[key].append(name)
    return [(Path(members[0]).stem, members) for members in groups.values()]


def _with_folder_names(folder: Path, groups: list[tuple[str, list[str]]]) -> list[tuple[str, list[str]]]:
    """Each group of files with the name of its new folder, made from the given one (LIB-05), sorted by it."""
    taken = {p.name for p in folder.iterdir()}
    plan = []
    for wanted, members in sorted(groups, key=lambda group: group[0].casefold()):
        try:
            name = sanitize_name(wanted)
        except ValueError:
            name = "Model"
        name = _unique(taken, name)
        taken.add(name)
        plan.append((name, members))
    return sorted(plan, key=lambda entry: entry[0].casefold())


def create_model_folders(folder: Path) -> list[Path]:
    """FIX-01; completely or not at all (Q-434)."""
    created: list[Path] = []
    moved: list[tuple[Path, Path]] = []
    failed = ""
    try:
        for name, files in plan_model_folders(folder):
            target = folder / name
            failed = f"The folder {name} could not be created"
            target.mkdir()
            created.append(target)
            for file in files:
                failed = f"{file} could not be moved into {name}"
                (folder / file).rename(target / file)
                moved.append((folder / file, target / file))
    except OSError as error:
        left = _undo_new_folders(created, moved)
        raise FixError(f"{failed}: {error.strerror or error}. {left or 'Nothing was changed.'}") from error
    return created


def plan_member_folders(group_dir: Path) -> list[tuple[str, list[str]]]:
    """GRP-32, GRP-33: the member folders to create from the group's own model files, as FIX-01;
    with exactly one, the group's link files go along too. Named without the title of the group (GRP-32)."""
    title = read_group_record(group_dir).title
    plan = _with_folder_names(group_dir, [(without_group_title(stem, title), files)
                                          for stem, files in _by_exact_name(group_dir)])
    if len(plan) == 1:
        name, files = plan[0]
        links = [f for f in _visible_files(group_dir) if is_link_file(f) and f not in files]
        plan = [(name, sorted(files + links))]
    return plan


def staying_files(group_dir: Path, plan: list[tuple[str, list[str]]]) -> list[str]:
    """GRP-35: the group's own files that stay with the group."""
    moving = {f for _, files in plan for f in files}
    return [f for f in _visible_files(group_dir) if f not in moving]


def create_member_folders(group_dir: Path) -> list[Path]:
    """GRP-32 to GRP-34, GRP-36: new members with a sidecar each (no keyword, Q-202); part names and the chosen
    thumbnail follow the files. Completely or not at all (Q-410): the group record is written last."""
    group = read_group_record(group_dir)
    created: list[Path] = []
    moved: list[tuple[Path, Path]] = []
    failed = ""
    try:
        for name, files in plan_member_folders(group_dir):
            target = group_dir / name
            failed = f"The folder {name} could not be created"
            target.mkdir()
            created.append(target)
            for file in files:
                failed = f"{file} could not be moved into {name}"
                (group_dir / file).rename(target / file)
                moved.append((group_dir / file, target / file))
            failed = f"The information of {name} could not be saved"
            member = ModelRecord.new(name)
            member.source_urls = source_links(target)  # ADD-06, GRP-33
            fill(member, read_all(target))  # RDM-02
            member.file_info = {f: group.file_info.pop(f) for f in files if f in group.file_info}
            if group.preview_file in files:
                group.preview_file = f"{name}/{group.preview_file}"
            write_sidecar(target, member)
        failed = "The information of the group could not be saved"
        group.updated_at = now_iso()
        write_group_record(group_dir, group)
    except OSError as error:
        left = _undo_new_folders(created, moved)
        raise FixError(f"{failed}: {error.strerror or error}. {left or 'Nothing was changed.'}") from error
    return created


def _undo_new_folders(created: list[Path], moved: list[tuple[Path, Path]]) -> str:
    """FIX-01, GRP-36: files back, new folders gone; returns what could not be undone, "" if nothing is left. A folder that
    still has files keeps its record."""
    left = []
    for before, after in reversed(moved):
        try:
            after.rename(before)
        except OSError:
            left.append(f"{after.name} could not be moved back and is still in {after.parent.name}.")
    for folder in reversed(created):
        if any(p.name != SIDECAR_NAME for p in folder.iterdir()):
            continue
        try:
            (folder / SIDECAR_NAME).unlink(missing_ok=True)
            folder.rmdir()
        except OSError:
            left.append(f"The empty folder {folder.name} could not be removed.")
    return " ".join(left)


def delete_empty_folder(root: Path, folder: Path) -> None:
    """FIX-02, Q-188: refuses anything but a folder inside the library holding only ignored files."""
    label = folder.name
    try:
        inside = folder.resolve() != root.resolve() and folder.resolve().is_relative_to(root.resolve())
    except OSError:
        inside = False
    if not inside or not folder.is_dir():
        raise FixError(f"{label} is not a folder in the library.")
    entries = list(folder.iterdir())
    for entry in entries:
        if entry.is_dir():
            what = "the hidden folder" if is_ignored(entry.name) else "the folder"
            raise FixError(f"{label} was not deleted: it holds {what} {entry.name}.")
        if not is_ignored(entry.name) and entry.name != IGNORE_NAME:  # a note whose files are gone
            raise FixError(f"{label} was not deleted: it is no longer empty ({entry.name}).")
    try:
        shutil.rmtree(folder)
    except OSError as error:
        raise FixError(f"{label} could not be deleted: {error.strerror or error}.") from error
