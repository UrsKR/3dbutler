"""The settings and the library index of the running application."""

import threading
from dataclasses import dataclass
from pathlib import Path

from ..bulk_import import BulkJob, Progress
from ..discovery import AdoptionReport
from ..groups import is_group_folder
from ..importer import ImportRejected
from ..library import Library, check_root
from ..settings import Settings, load_settings
from ..unpacking import Unpacker, category_of, is_archive


@dataclass
class Source:
    """What was chosen in "Add folder / archive"."""

    path: str  # as the user gave it
    folder: Path  # of an archive: its unpacked copy (ADD-31)
    category: str | None = None  # of an archive: the proposal (ADD-64)

    def values(self, values: dict | None) -> dict:
        """The user's title and category; None asks for the proposal (DEP-12), which an archive brings along."""
        found = {"title": None, "category": None} | (values or {})
        if found["category"] is None:
            found["category"] = self.category
        return found


class AppState:
    """Settings and the in-memory library index of the running application."""

    def __init__(self, config_dir: Path, library_override: Path | None, cache_dir: Path):
        self.config_dir = config_dir
        self.library_override = library_override
        self.unpacker = Unpacker(cache_dir / "unpacked")  # ADD-66
        self._library: Library | None = None
        self._lock = threading.Lock()
        self.sample_lock = threading.Lock()  # SET-42: two pages may be opened at once
        self.last_rescan: AdoptionReport | None = None  # ADD-09
        self.fix_messages: list[tuple[str, str]] = []  # FIX-05: ("notice" or "warning", text), shown once
        self.bulk_job: BulkJob | None = None  # ADD-28: one at a time, kept until the next
        self.import_progress: Progress | None = None  # CLN-14: the source that is imported piece by piece

    def settings(self) -> Settings:
        return load_settings(self.config_dir)

    def library_root(self) -> Path | None:
        if self.library_override:
            return self.library_override
        return self.settings().library_root

    def library(self) -> Library:
        """The index for the current root; built on first use. Raises LibraryNotFound."""
        root = self.library_root()
        with self._lock:
            if self._library is None or self._library.root != root:
                self._library = Library(root)
            else:  # LIB-11: e.g. the drive was disconnected; the index is kept for its return
                check_root(root)
            return self._library

    def rescan(self, adopt: bool = False, within: list[Path] | None = None) -> None:
        """adopt for the rescan button (ADD-01), and after an answer or a fix for the folders within (Q-438)."""
        if adopt:
            self.library()  # build the index first if no page has been shown yet
        with self._lock:
            if self._library is None:
                return
            report = self._library.refresh(adopt=adopt, within=within)
            if adopt:
                self.last_rescan = report

    def import_running(self) -> bool:
        return self.bulk_job is not None and not self.bulk_job.finished

    def source(self, path: str) -> Source:
        """ADD-31: the folder to import for a chosen path; an archive is unpacked if it is not yet. Raises ImportRejected
        and OSError."""
        chosen = Path(path).expanduser()
        if not is_archive(chosen):
            if not self.import_running():
                self.unpacker.discard()  # ADD-66
            return Source(path, chosen)
        if self.import_running() and not self.unpacker.has(chosen):
            raise ImportRejected("An import is running. Please wait until it is finished.")
        return Source(path, self.unpacker.folder_of(chosen, path), category_of(chosen, self.library_root()))

    def add(self, directory: Path) -> None:
        """ADD-47: add one new model to the index without a full rescan; a group with its members (ADD-28)."""
        with self._lock:
            if self._library is not None:
                if is_group_folder(directory):
                    self._library.add_group(directory)
                else:
                    self._library.add(directory)

    def remove(self, model_id: str) -> None:
        """TRS-02."""
        with self._lock:
            if self._library is not None:
                self._library.remove(model_id)

    def remove_group(self, group_id: str) -> None:
        """TRS-02, GRP-26."""
        with self._lock:
            if self._library is not None:
                self._library.remove_group(group_id)
