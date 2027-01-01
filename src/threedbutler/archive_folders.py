"""Unpacking ZIP archives in the library (specs/areas/sorting.md): a folder that only has archives, archives
next to models, and those of a model or group. Everything is unpacked into a hidden folder in the library first and moved
to its place at the end, so that it happens completely or not at all (ZIP-15). The archives themselves are only read; if
the user wants them deleted, that comes last (ZIP-18)."""

import hashlib
import os
import shutil
import threading
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path

from .ignoring import ask_again, ignore_files, ignored_files, keep_separate, kept_separate
from .importer import ImportRejected
from .library import Question, Reason, named_after_kinds, scan_library
from .naming import unique_name
from .placing import move, workplace
from .sidecar import SidecarError
from .sorting import (
    GROUP,
    ONE,
    SEVERAL,
    UNPACK,
    AnswerRefused,
    FolderChanged,
    FolderView,
    look,
    make_group,
    make_member,
    make_one_model,
)
from .splitting import take_back
from .text import filesize, listed
from .unpacking import unpack
from .zipfiles import Archive, look_into

NOTHING = "Nothing was changed."
MODEL, QUESTION, CATEGORY = "model", "question", "category"  # ZIP-12: what a folder with a single archive becomes

# Replaceable in tests to simulate locked files (ZIP-18).
_remove = os.unlink

_one_at_a_time = threading.Lock()  # a second click finds the folder changed

Undo = list[Callable[[], None]]


class NothingChosen(AnswerRefused):
    """ZIP-13: no archive is ticked."""


def free_room(folder: Path) -> int:
    return shutil.disk_usage(folder).free


def outcome(view: FolderView) -> str:
    """ZIP-12: what the folder becomes when its only archive is unpacked into it."""
    archive = view.archives[0]
    inside = {levels[0] for levels in archive.model_files if len(levels) > 1}
    if view.in_group or not inside or archive.download:
        return MODEL
    direct_parts = {levels[0] for levels in archive.model_files if len(levels) == 2}
    if archive.direct or named_after_kinds(direct_parts) and not kept_separate(view.question.path):
        return QUESTION
    return CATEGORY


def _taken(folder: Path) -> set[str]:
    return {*os.listdir(folder), *ignored_files(folder)}


def new_folders(archives: list[Archive]) -> list[str]:
    """ZIP-17: the names of the folders that the archives get, each next to its archive."""
    taken: dict[Path, set[str]] = {}
    names = []
    for archive in archives:
        there = taken.setdefault(archive.path.parent, _taken(archive.path.parent))
        names.append(unique_name(there, archive.folder))
        there.add(names[-1])
    return names


def stamp(archives: list[Archive]) -> str:
    """Identifies the archives and folder names that a page has shown. Raises OSError."""
    digest = hashlib.sha256()
    for archive, name in zip(archives, new_folders(archives), strict=True):
        status = archive.path.stat()
        digest.update(f"{archive.name}\0{status.st_size}\0{status.st_mtime_ns}\0{name}\0".encode("utf-8", "surrogatepass"))
    return digest.hexdigest()


def _move_back(target: Path, source: Path) -> None:
    move(target, source)
    if target.exists():
        raise OSError(f"{target} is still there")


def _unpack_all(root: Path, archives: list[Archive], names: list[str], then: Callable[[list[Path], Undo], None]) -> list[Path]:
    """Unpack the archives, each into a folder with its name next to it or, without names, into its folder; then() does the rest.
    Returns the new files and folders. Raises AnswerRefused and leaves everything as it was."""
    needed, free = sum(a.size for a in archives), min(free_room(root), *(free_room(a.path.parent) for a in archives))
    if needed > free:
        raise AnswerRefused(f"There is too little room: {filesize(needed)} are needed, but only {filesize(free)} are free. "
                            f"{NOTHING}")
    undo: Undo = []
    left = 0
    try:
        with workplace(root) as holder:
            try:
                moves = []
                for number, archive in enumerate(archives):
                    unpacked = unpack(archive.path, holder / str(number), in_library=True)
                    if names:
                        moves.append((unpacked, archive.path.parent, names[number]))
                    else:
                        moves += [(path, archive.path.parent, path.name)
                                  for path in sorted(unpacked.iterdir(), key=lambda p: p.name.casefold())]
                placed = []
                for source, folder, name in moves:
                    target = folder / unique_name(_taken(folder), name)
                    move(source, target)
                    undo.append(lambda target=target, source=source: _move_back(target, source))
                    placed.append(target)
                then(placed, undo)
                return placed
            except BaseException:
                left = take_back(undo)  # while the hidden folder is still there
                raise
    except (OSError, SidecarError, ImportRejected) as error:
        done = "Not everything could be put back; please check the folder." if left else NOTHING
        reason = str(error) if isinstance(error, ImportRejected) else \
            f"The archives could not be unpacked: {getattr(error, 'strerror', None) or error}."
        raise AnswerRefused(f"{reason} {done}") from None


def _ignore(archives: list[Archive], undo: Undo) -> None:
    """ZIP-21: all of them are in the same folder."""
    folder = archives[0].path.parent
    ignore_files(folder, [a.name for a in archives])
    for archive in archives:
        undo.append(lambda name=archive.name: ask_again(folder, name))


def delete_archives(archives: list[Archive]) -> list[str]:
    """ZIP-18: what could not be deleted, with the reason."""
    left = []
    for archive in archives:
        try:
            _remove(archive.path)
        except OSError as error:
            left.append(f"{archive.name} could not be deleted: {error.strerror or error}.")
    return left


def answer_archives(root: Path, question: Question, what: str, chosen: list[str], label: str, seen: str,
                    stay: bool = True) -> tuple[list[Archive], bool]:
    """ZIP-12, ZIP-13: unpack the chosen archives of the folder and carry out the answer; stay: they are
    not deleted afterwards. Returns those archives, and whether they are ignored now (ZIP-21); after SEVERAL and UNPACK, the
    next rescan adopts what is in the folder. Raises AnswerRefused and OSError."""
    folder = question.path
    with _one_at_a_time:
        view = look(root, question)
        if view.stamp != seen:
            raise FolderChanged(f"{folder.name} has changed since the page was opened. {NOTHING}")
        if what not in view.answers:
            raise AnswerRefused(f"This answer is not possible for {folder.name}. {NOTHING}")
        archives = [a for a in view.archives if a.flaw is None and (what == UNPACK or a.name in chosen)]
        if not archives:
            raise NothingChosen("Please tick at least one archive.")
        if what == GROUP and (deeper := [a.name for a in archives if not a.direct]):
            raise AnswerRefused(f"This cannot be a group with {listed(deeper)}. To form a group, every archive needs model "
                                f"files directly in its folder. {NOTHING}")

        ignored = stay and (what == SEVERAL or what == UNPACK and outcome(view) == CATEGORY)

        def then(placed: list[Path], undo: Undo) -> None:
            if ignored:
                _ignore(archives, undo)
            if what == ONE or what == UNPACK and view.in_group:  # CLN-26
                make_one_model(look(root, Question(folder, Reason.OWN_FILES)), label, undo)
            elif what == GROUP:
                make_group(look(root, Question(folder, Reason.OWN_FILES)), label, undo)
            elif what == SEVERAL and any(q.path == folder and q.reason is Reason.KINDS
                                         for q in scan_library(root, folder).questions):
                keep_separate(folder)  # the user has just said so

        _unpack_all(root, archives, [] if what == UNPACK else new_folders(archives), then)
        return archives, ignored


def unpack_beside(root: Path, paths: list[Path], chosen: list[str], seen: str, member_label: str | None = None,
                  ignore: bool = False) -> tuple[list[Archive], list[Path]]:
    """ZIP-19, ZIP-20: unpack the chosen ones of the archives that a page has shown, each into a folder of its own next to
    it. With member_label, each of these folders becomes a model; with ignore, the archives are
    ignored from then on (ZIP-21). Raises AnswerRefused and OSError."""
    with _one_at_a_time:
        shown = [look_into(path) for path in paths]
        with suppress(OSError):
            if stamp(shown) == seen and all(a.can_be_unpacked for a in shown):
                wanted = {a.name: name for a, name in zip(shown, new_folders(shown), strict=True) if a.name in chosen}
                archives = [a for a in shown if a.name in wanted]
                if not archives:
                    raise NothingChosen("Please tick at least one archive.")

                def then(placed: list[Path], undo: Undo) -> None:
                    for folder in placed if member_label is not None else []:
                        make_member(folder, member_label, undo)
                    if ignore:
                        _ignore(archives, undo)

                return archives, _unpack_all(root, archives, list(wanted.values()), then)
        raise FolderChanged(f"{'An archive' if len(paths) > 1 else paths[0].name} has changed since the page was opened. {NOTHING}")
