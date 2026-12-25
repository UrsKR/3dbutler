"""Fixing folder problems from the problems list (SPEC-041).

FIX-01 "Create model folder(s)": loose model files of a folder are grouped by their name without
extension (ignoring case, Q-185); each group moves into a new folder named by LIB-05, which the
following rescan adopts as a model (FIX-05). FIX-02 "Delete folder": only a folder holding nothing but
ignored files, never a subfolder, hidden ones included (Q-188).

SPEC-043: the same grouping moves a group's own model files into new member folders (OWN-01 to OWN-08).
"""

import shutil
from pathlib import Path

from .discovery import source_links
from .filetypes import is_ignored, is_model_file
from .groups import GROUP_RECORD_NAME, read_group_record, write_group_record
from .ignoring import IGNORE_NAME, ignored_files
from .linkfiles import is_link_file
from .naming import sanitize_name
from .sidecar import SIDECAR_NAME, ModelRecord, now_iso, write_sidecar


class FixError(Exception):
    """A fix could not be done (completely); the message is shown to the user."""


def _visible_files(folder: Path) -> list[str]:
    skipped = {SIDECAR_NAME, GROUP_RECORD_NAME, IGNORE_NAME, *ignored_files(folder)}  # SPEC-060 SPL-11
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
    """The model folders FIX-01 would create in folder: (folder name, files), sorted by folder name."""
    files = _visible_files(folder)
    groups: dict[str, list[str]] = {}
    for name in files:  # sorted, so the first model file of a group gives its name
        if is_model_file(name):
            groups.setdefault(Path(name).stem.casefold(), []).append(name)
    for name in files:  # other files of the same name move along (AC-3)
        key = Path(name).stem.casefold()
        if not is_model_file(name) and key in groups:
            groups[key].append(name)
    taken = {p.name for p in folder.iterdir()}
    plan = []
    for members in sorted(groups.values(), key=lambda m: Path(m[0]).stem.casefold()):
        try:
            name = sanitize_name(Path(members[0]).stem)
        except ValueError:
            name = "Model"
        name = _unique(taken, name)
        taken.add(name)
        plan.append((name, members))
    return sorted(plan, key=lambda entry: entry[0].casefold())


def create_model_folders(folder: Path) -> list[Path]:
    """FIX-01; stops at the first failure and names what was done (FIX-05)."""
    created: list[Path] = []
    for name, members in plan_model_folders(folder):
        target = folder / name
        moved: list[str] = []
        try:
            target.mkdir()
            created.append(target)
            for member in members:
                (folder / member).rename(target / member)
                moved.append(member)
        except OSError as error:
            done = f"Created {', '.join(p.name for p in created)}. " if created else ""
            failed = next((m for m in members if m not in moved), name)
            raise FixError(f"{done}{failed} could not be moved into {name}: {error.strerror or error}. "
                           "The list shows the current state.") from error
    return created


def plan_member_folders(group_dir: Path) -> list[tuple[str, list[str]]]:
    """SPEC-043 OWN-02, OWN-03: the member folders to create from the group's own model files, as FIX-01;
    with exactly one, the group's link files go along too."""
    plan = plan_model_folders(group_dir)
    if len(plan) == 1:
        name, files = plan[0]
        links = [f for f in _visible_files(group_dir) if is_link_file(f) and f not in files]
        plan = [(name, sorted(files + links))]
    return plan


def staying_files(group_dir: Path, plan: list[tuple[str, list[str]]]) -> list[str]:
    """OWN-06: the group's own files that stay with the group."""
    moving = {f for _, files in plan for f in files}
    return [f for f in _visible_files(group_dir) if f not in moving]


def create_member_folders(group_dir: Path) -> list[Path]:
    """SPEC-043: new members with a sidecar each (OWN-04, no keyword, Q-202); part names and the chosen
    thumbnail follow the files (OWN-04, OWN-05). Stops at the first failure and names what was done (OWN-07)."""
    created: list[Path] = []
    for name, files in plan_member_folders(group_dir):
        target = group_dir / name
        moved: list[str] = []
        try:
            target.mkdir()
            created.append(target)
            for file in files:
                (group_dir / file).rename(target / file)
                moved.append(file)
            group = read_group_record(group_dir)
            member = ModelRecord.new(name)
            member.source_urls = source_links(target)  # ADD-06, OWN-03
            member.file_info = {f: group.file_info.pop(f) for f in files if f in group.file_info}
            if group.preview_file in files:
                group.preview_file = f"{name}/{group.preview_file}"
            write_sidecar(target, member)
            group.updated_at = now_iso()
            write_group_record(group_dir, group)
        except OSError as error:
            done = f"Created {', '.join(p.name for p in created)}. " if created else ""
            failed = next((f for f in files if f not in moved), name)
            raise FixError(f"{done}{failed} could not be moved into {name}: {error.strerror or error}. "
                           "The page shows the current state.") from error
    return created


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
