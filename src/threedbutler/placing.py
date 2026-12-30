"""Adding completely or not at all (specs/areas/adding.md ADD-45): a new model or group is built in a hidden folder in
the library, which no scan looks into, and moved to its place when it is complete, with its record."""

import contextlib
import errno
import os
import shutil
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path

PREFIX = ".3dbutler-import-"

_lock = threading.Lock()
_in_use: set[Path] = set()


def remove_leftovers(root: Path) -> None:
    """Remove what an interrupted import has left; not the folders of a running one."""
    with _lock:
        try:
            with os.scandir(root) as scan:
                left = [Path(e.path) for e in scan if e.name.startswith(PREFIX) and e.is_dir(follow_symlinks=False)]
        except OSError:
            return
        for path in left:
            if path not in _in_use:
                shutil.rmtree(path, ignore_errors=True)


@contextlib.contextmanager
def workplace(root: Path) -> Iterator[Path]:
    """A new hidden folder in the library, which is gone afterwards."""
    remove_leftovers(root)
    with _lock:
        holder = Path(tempfile.mkdtemp(prefix=PREFIX, dir=root))
        _in_use.add(holder)
    try:
        yield holder
    finally:
        shutil.rmtree(holder, ignore_errors=True)
        with _lock:
            _in_use.discard(holder)


def add_complete(root: Path, plan: Callable[[], tuple[Path, list[Path]]], build: Callable[[Path], object]) -> Path:
    """build(folder) creates the folder with everything in it; then it is moved to its place. plan() gives the place
    and the folders that do not exist yet, outermost first, the place included; it is asked again after building,
    since the library may have changed in the meantime. Returns the place."""
    name = plan()[0].name
    with workplace(root) as holder:
        folder = holder / name  # with its final name: one that the system refuses fails before anything is copied
        build(folder)
        target, created = plan()
        _place(folder, target, created[:-1])
        return target


def _place(folder: Path, target: Path, levels: list[Path]) -> None:
    made: list[Path] = []
    try:
        for level in levels:
            level.mkdir()
            made.append(level)
        move(folder, target)
    except BaseException:
        remove_empty(made)
        raise


def remove_empty(levels: list[Path]) -> None:
    """New levels of a category, outermost first; one that got something else in the meantime stays."""
    for level in reversed(levels):
        try:
            level.rmdir()
        except OSError:
            return


def move(folder: Path, target: Path) -> None:
    """A folder or a file to its place, which must be free."""
    # Windows refuses to rename a folder while e.g. a virus scanner reads one of its new files
    waits = [0.2, 0.5, 1.0, 2.0] if sys.platform == "win32" else []
    while True:
        try:
            os.rename(folder, target)
            return
        except PermissionError:
            if not waits:
                raise
            time.sleep(waits.pop(0))
        except OSError as error:
            if error.errno != errno.EXDEV:
                raise
            break
    try:  # the category is on another disk
        if folder.is_dir():
            shutil.copytree(folder, target)
        else:
            shutil.copy2(folder, target)
    except BaseException:
        if folder.is_dir():
            shutil.rmtree(target, ignore_errors=True)
        else:
            target.unlink(missing_ok=True)
        raise
    if folder.is_dir():
        shutil.rmtree(folder, ignore_errors=True)
    else:
        with contextlib.suppress(OSError):
            folder.unlink()
