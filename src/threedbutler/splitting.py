"""Splitting a model into several models (specs/areas/sorting.md). propose() suggests which files belong together; the user
corrects it on the page; split_model() moves the files into a folder per model, or undoes everything."""

import hashlib
import os
import re
import shutil
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

from .discovery import new_record
from .download_details import fill, read_all, read_shared
from .filetypes import is_ignored, is_model_file
from .groups import GROUP_RECORD_NAME, GroupRecord, write_group_record
from .ignoring import IGNORE_NAME, folder_ignored, ignore_files, ignored_files
from .library import RECORD_NAMES, all_model_files, list_files, model_files, scan_library
from .moving import METADATA_FILES
from .naming import sanitize_name, unique_name
from .sidecar import SIDECAR_NAME, ModelRecord, SidecarError, read_sidecar, write_sidecar
from .subfolders import file_inside, in_sub_folder, info_inside, set_part_names
from .text import one_line

SEPARATE, GROUP, DISSOLVE = "separate", "group", "dissolve"  # SPL-04
LEAVE, COPY, IGNORE, DELETE, OWN = "leave", "copy", "ignore", "delete", "own"  # SPL-03, SPL-10

_SEPARATORS = " _-.("  # SPL-02
_WORDS = re.compile(r"[ _\-.(]+")

# Replaceable in tests to simulate failures (SPL-08).
_rename = os.rename
_delete = os.unlink
_remove_record = os.unlink


class SplitRefused(ValueError):
    """The model was not split; nothing was changed."""


class FilesChanged(SplitRefused):
    """SPL-08: the folder is not as it was when the page was opened."""


@dataclass
class SplitModel:
    title: str
    files: list[str]


@dataclass
class Split:
    result: str  # SEPARATE, GROUP or DISSOLVE
    models: list[SplitModel]
    rest: dict[str, str] = field(default_factory=dict)  # file that goes to no model -> what happens to it


@dataclass
class Outcome:
    directory: Path  # the former model folder, now a category level or a group; its parent if it was dissolved
    not_deleted: list[str]
    moved: list[Path] = field(default_factory=list)  # the sub-folders that went to the parent folder
    left: Path | None = None  # the folder, if it was to be dissolved and could not be removed


# --- the proposal (SPL-02) -------------------------------------------------------------------------------

def _continues(stem: str, head: str) -> bool:
    return stem == head or (stem.startswith(head) and stem[len(head)] in _SEPARATORS)


def _first_word(stem: str) -> str:
    return next((word for word in _WORDS.split(stem) if word), stem)


def propose(names: Iterable[str], by: str = "name") -> tuple[list[SplitModel], list[str]]:
    """The proposed models with their files, and the other files that share no model's name. by: "name" (the same
    name, or one that continues another's) or "word" (the same first word)."""
    names = sorted(names, key=str.casefold)
    stems = {name: Path(name).stem for name in names}
    model_files = [name for name in names if is_model_file(name)]
    heads: dict[str, str] = {}  # what the names of a model have in common, ignoring case -> its title
    if by == "word":
        for name in model_files:
            word = _first_word(stems[name])
            others = {stems[n].casefold() for n in model_files
                      if _first_word(stems[n]).casefold() == word.casefold()}
            heads.setdefault(word.casefold(), stems[name] if len(others) == 1 else word)
    else:
        for name in sorted(model_files, key=lambda n: len(stems[n])):
            if not any(_continues(stems[name].casefold(), head) for head in heads):
                heads[stems[name].casefold()] = stems[name]

    def head_of(name: str) -> str | None:
        stem = stems[name]
        if by == "word":
            word = _first_word(stem).casefold()
            return word if word in heads else None
        return next((head for head in heads if _continues(stem.casefold(), head)), None)

    files: dict[str, list[str]] = {head: [] for head in heads}
    others = []
    for name in names:
        head = head_of(name)
        if head is None:
            others.append(name)
        else:
            files[head].append(name)
    models = [SplitModel(one_line(heads[head]), found) for head, found in files.items()]
    return sorted(models, key=lambda m: m.title.casefold()), others


def can_split(names: Iterable[str]) -> bool:
    """SPL-01."""
    return len(propose(names)[0]) >= 2


def propose_split(directory: Path, by: str = "name", result: str = SEPARATE) -> Split:
    """The proposal for a model folder, with names that are free where the models go. Only reads."""
    models, others = propose([f.name for f in list_files(directory)], by)
    taken = _taken(directory, result)
    for model in models:
        model.title = unique_name(taken, model.title) if model.title.casefold() in {
            n.casefold() for n in taken} else model.title
        taken.add(model.title)
    return Split(result, models, dict.fromkeys(others, {SEPARATE: LEAVE, GROUP: OWN, DISSOLVE: COPY}[result]))


def _sub_folders(directory: Path) -> list[str]:
    return [p.name for p in directory.iterdir() if p.is_dir()]


def _beside(directory: Path) -> set[str]:
    """What the parent folder holds besides the folder."""
    return {p.name for p in directory.parent.iterdir()} - {directory.name}


def _taken(directory: Path, result: str) -> set[str]:
    """The names the folders of the new models cannot have."""
    if result == DISSOLVE:  # the sub-folders go there too (SPL-14)
        return _beside(directory) | set(_sub_folders(directory))
    return {p.name for p in directory.iterdir()}


def cannot_dissolve(directory: Path) -> str:
    """SPL-14: why the folder cannot be dissolved, or "". Only reads; raises OSError."""
    ignored = ignored_files(directory)
    beside = {name.casefold() for name in _beside(directory)}
    for path in sorted(directory.iterdir(), key=lambda p: p.name.casefold()):
        name = path.name
        if path.is_dir():
            if is_ignored(name):
                return f"“{name}” is a hidden folder"
            if folder_ignored(path):
                return f"the folder “{name}” is ignored"
            try:
                files = all_model_files(path)
            except OSError:  # Q-433
                return f"the sub-folder “{name}” cannot be read"
            if not any(is_model_file(f.name) for f in files):
                return f"the sub-folder “{name}” has no model files"
            if name.casefold() in beside:
                return f"“{name}” already exists in “{directory.parent.name}”"
        elif not path.is_file():
            return f"“{name}” cannot be read"
        elif name in ignored:
            return f"the file “{name}” is ignored"
        elif is_ignored(name) and name.lower() not in METADATA_FILES and name not in RECORD_NAMES:
            return f"“{name}” is a hidden file"
    return ""


def stamp(directory: Path) -> str:
    """SPL-08: identifies the record and the files the page was made from."""
    record = directory / SIDECAR_NAME
    digest = hashlib.sha256(record.read_bytes() if record.is_file() else b"")
    for f in list_files(directory):
        digest.update(f"{f.name}\0{f.size}\0{f.modified.timestamp()}\0".encode("utf-8", "surrogatepass"))
    return digest.hexdigest()


# --- the change (SPL-03 to SPL-05, SPL-07, SPL-08, SPL-10) ------------------------------------------------------

def _folders(directory: Path, split: Split) -> dict[str, SplitModel]:
    """Folder name -> model; refuses names that cannot be used."""
    taken = {name.casefold() for name in _taken(directory, split.result)}
    where = f"“{directory.parent.name}”" if split.result == DISSOLVE else "the folder"
    moving = {name.casefold() for name in _sub_folders(directory)} if split.result == DISSOLVE else set()
    folders: dict[str, SplitModel] = {}
    for model in split.models:
        title = one_line(model.title)
        if not title:
            raise SplitRefused(f"The model with {', '.join(model.files)} needs a name.")
        try:
            name = sanitize_name(title)
        except ValueError:
            raise SplitRefused(f"“{title}” does not give a usable folder name.") from None
        if name.casefold() in {n.casefold() for n in folders}:
            raise SplitRefused(f"The name “{title}” is used twice. Combine the two models or rename one.")
        if name.casefold() in moving:
            raise SplitRefused(f"“{name}” is also the name of a sub-folder. Please choose another name.")
        if name.casefold() in taken:
            raise SplitRefused(f"“{name}” already exists in {where}. Please choose another name.")
        if not any(is_model_file(f) for f in model.files):
            raise SplitRefused(f"“{title}” has no model file.")
        folders[name] = model
    return folders


def _check(directory: Path, split: Split, least: int) -> dict[str, SplitModel]:
    if split.result not in (SEPARATE, GROUP, DISSOLVE):
        raise SplitRefused("Please choose what happens to the folder.")
    if split.result == DISSOLVE and (reason := cannot_dissolve(directory)):
        raise SplitRefused(f"The folder cannot be dissolved: {reason}. Nothing was changed.")
    assigned = [name for model in split.models for name in model.files] + list(split.rest)
    if sorted(assigned) != sorted(f.name for f in list_files(directory)):
        raise FilesChanged("The files in the folder have changed. Nothing was split.")
    for name, choice in split.rest.items():
        if split.result == DISSOLVE:  # nothing can stay in the folder (SPL-10)
            if is_model_file(name):
                raise SplitRefused(f"{name} has to belong to a model.")
            allowed = {COPY, DELETE}
        elif split.result == GROUP:
            allowed = {OWN}
        else:
            allowed = {IGNORE} if is_model_file(name) else {LEAVE, COPY, IGNORE, DELETE}
        if choice not in allowed:
            raise SplitRefused(f"Please choose what happens to {name}.")
    stays = any(is_model_file(name) for name in split.rest)
    if len(split.models) < (1 if stays else least):
        raise SplitRefused("There must be at least two models to split into.")
    return _folders(directory, split)


def _new_record(old: ModelRecord, title: str, files: Iterable[str]) -> ModelRecord:
    """SPL-07: the old model's details; part names and the chosen thumbnail follow their files."""
    record = ModelRecord.new(one_line(title))
    record.description, record.creator_name, record.license = old.description, old.creator_name, old.license
    record.keywords, record.source_urls, record.extra = list(old.keywords), list(old.source_urls), dict(old.extra)
    record.created_at = old.created_at  # Q-437
    files = set(files)
    record.file_info = {name: info for name, info in old.file_info.items() if name in files}
    record.preview_file = old.preview_file if old.preview_file in files else None
    return record


def _sub_models(old: ModelRecord, home: Path, tops: list[Path]) -> list[tuple[Path, ModelRecord]]:
    """SPL-05, SPL-07 (Q-436): the clear sub-folders in tops with their new records, which take over the details, too.
    home is the folder that the names of the old files start from now. Unclear ones are asked about (CLN-25)."""
    found = []
    for folder in (path for top in tops for path in scan_library(top.parent, top).candidates):
        inside = folder.relative_to(home).as_posix()
        record = _new_record(old, folder.name, [])
        record.file_info = info_inside(old.file_info, inside)
        record.preview_file = file_inside(old.preview_file, inside)
        set_part_names(record, (f.name for f in model_files(folder)))
        found.append((folder, record))
    return found


def _new_group(old: ModelRecord, split: Split, folders: dict[str, SplitModel]) -> GroupRecord:
    group = GroupRecord.new(old.title)
    group.description, group.created_at, group.extra = old.description, old.created_at, dict(old.extra)  # Q-437
    group.file_info = {name: info for name, info in old.file_info.items() if name in split.rest}
    if old.preview_file in split.rest or in_sub_folder(old.preview_file or ""):
        group.preview_file = old.preview_file
    else:
        group.preview_file = next((f"{folder}/{old.preview_file}" for folder, model in folders.items()
                                   if old.preview_file in model.files), None)
    return group


def _restore(path: Path, content: bytes | None) -> None:
    if content is None:
        path.unlink(missing_ok=True)
    else:
        path.write_bytes(content)


class _Splitting:
    """The change of one folder in steps. Each step first notes in what it works on, for the message if it fails, and
    then in undo how to take it back."""

    def __init__(self, directory: Path, split: Split, folders: dict[str, SplitModel], label: str):
        """Only reads; raises OSError and SidecarError."""
        self.directory, self.split, self.folders = directory, split, folders
        self.dissolving = split.result == DISSOLVE
        self.recorded = (directory / SIDECAR_NAME).is_file()
        self.old = read_sidecar(directory) if self.recorded else new_record(directory, label, read=False)
        self.found = [] if self.recorded else read_shared(directory)  # RDM-02
        note = directory / IGNORE_NAME
        self.note = note.read_bytes() if note.is_file() else None
        self.sub_folders = _sub_folders(directory) if self.dissolving else []  # they go to the parent folder (SPL-14)
        self.beside = _beside(directory) if self.dissolving else set()
        self.home = directory.parent if self.dissolving else directory  # where the folders of the models go
        self.source = directory  # where the files are
        self.what = directory
        self.undo: list[Callable[[], None]] = []

    def _chosen(self, choice: str) -> list[str]:
        return [name for name, chosen in self.split.rest.items() if chosen == choice]

    def run(self) -> None:
        """Everything but deleting; raises OSError."""
        self._step_aside()
        self._make_models()
        self._move_sub_folders()
        if self.split.result == GROUP:
            self._make_group()
        self._ignore_files()
        if self.recorded:
            self._replace_record()

    def _move(self, path: Path, target: Path) -> None:
        self.what = path
        _rename(path, target)
        self.undo.append(lambda: _rename(target, path))

    def _step_aside(self) -> None:
        """If its name is needed in the parent folder: under a name that is visible, should anything stop here."""
        needed = [*self.folders, *self.sub_folders]
        if not self.dissolving or self.directory.name.casefold() not in {name.casefold() for name in needed}:
            return
        aside = self.home / unique_name(self.beside | set(needed), f"{self.directory.name} (rest)")
        self._move(self.directory, aside)
        self.source = aside

    def _make_models(self) -> None:
        copied = self._chosen(COPY)
        first = self.home / next(iter(self.folders))
        for folder, model in self.folders.items():
            self.what = target = self.home / folder
            target.mkdir()
            self.undo.append(target.rmdir)
            for name in model.files:
                self._move(self.source / name, target / name)
            for name in copied:
                if target == first:  # moved there, so that no original is left over
                    self._move(self.source / name, target / name)
                else:
                    self._copy(name, first, target)
            self.what = target / SIDECAR_NAME
            record = _new_record(self.old, model.title, [*model.files, *copied])
            if not self.recorded:
                fill(record, [*read_all(target), *self.found])
            write_sidecar(target, record)
            self.undo.append(self.what.unlink)

    def _copy(self, name: str, first: Path, target: Path) -> None:
        self.what = self.directory / name
        self.undo.append(lambda: (target / name).unlink(missing_ok=True))
        shutil.copy2(first / name, target / name)

    def _move_sub_folders(self) -> None:
        for name in self.sub_folders:
            self._move(self.source / name, self.home / name)

    def _make_group(self) -> None:
        self.what = self.directory / GROUP_RECORD_NAME
        write_group_record(self.directory, _new_group(self.old, self.split, self.folders))
        self.undo.append(self.what.unlink)

    def _ignore_files(self) -> None:
        if ignored := self._chosen(IGNORE):
            self.what = note = self.directory / IGNORE_NAME
            self.undo.append(lambda: _restore(note, self.note))
            ignore_files(self.directory, ignored)

    def _replace_record(self) -> None:
        self.what = record_file = self.source / SIDECAR_NAME
        content = record_file.read_bytes()
        _remove_record(record_file)
        self.undo.append(lambda: _restore(record_file, content))
        self.what = self.source  # now the sub-folders are no longer part of the model
        tops = [self.home / name for name in self.sub_folders] if self.dissolving else [self.directory]
        for folder, record in _sub_models(self.old, self.home, tops):
            self.what = folder / SIDECAR_NAME
            write_sidecar(folder, record)
            self.undo.append(self.what.unlink)

    def delete_files(self) -> list[str]:
        """The files that were to be deleted and could not be."""
        not_deleted = []
        for name in self._chosen(DELETE):
            try:
                _delete(self.source / name)
            except OSError:
                not_deleted.append(name)
        return not_deleted


def _prepare(directory: Path, split: Split, seen: str, label: str, least: int) -> _Splitting:
    """Check the split and read what it needs. Raises SplitRefused; nothing is changed."""
    try:
        if stamp(directory) != seen:
            raise FilesChanged("The model or its files have changed since the page was opened. Nothing was split.")
        return _Splitting(directory, split, _check(directory, split, least), label)
    except (OSError, SidecarError) as error:
        raise SplitRefused(f"The model could not be read: {error}. Nothing was changed.") from None


def split_model(directory: Path, split: Split, seen: str, label: str = "", least: int = 2) -> Outcome:
    """Split the model as given; seen is the stamp of the page. Raises SplitRefused and leaves everything as it
    was if that is not possible (LIB-16). Files are deleted last, when nothing else can fail.
    A folder without a record (CLN-03) is split like a new model with the keyword label; least is the
    number of models needed. When the folder is dissolved (SPL-04), the models and the sub-folders go to its parent
    folder, and it is removed."""
    work = _prepare(directory, split, seen, label, least)
    try:
        work.run()
    except OSError as error:
        left = take_back(work.undo)
        done = "Nothing was changed." if not left else (
            "Not everything could be put back; please check the folder " + str(directory) + ".")
        raise SplitRefused(f"The model could not be split: {work.what.name}: {error.strerror or error}. "
                           f"{done}") from None
    not_deleted = work.delete_files()
    if not work.dissolving:
        return Outcome(directory, not_deleted)
    removed = not not_deleted and _remove_folder(work.source)
    return Outcome(work.home, not_deleted, [work.home / name for name in work.sub_folders],
                   None if removed else work.source)


def _remove_folder(directory: Path) -> bool:
    """Remove the emptied folder with 3D Butler's note and the files of the operating system, but nothing else."""
    try:
        for path in list(directory.iterdir()):
            if path.name == IGNORE_NAME or path.name.lower() in METADATA_FILES:
                _delete(path)
        directory.rmdir()
    except OSError:
        return False
    return True


def take_back(steps: list[Callable[[], None]]) -> int:
    """Take the steps back, last first; returns how many could not be."""
    failed = 0
    for step in reversed(steps):
        try:
            step()
        except OSError:
            failed += 1
    return failed
