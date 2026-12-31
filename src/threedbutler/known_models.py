"""Which models of the library a new one seems to be (ADD-26, ADD-51 to ADD-54): one file, source link or title in
common is enough. Only reads."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from unicodedata import normalize
from urllib.parse import urlsplit

from .download_details import link_of, read_all
from .filetypes import is_model_file
from .import_rows import BulkCandidate
from .importer import Details
from .library import Entry, Library, all_model_files, list_files
from .linkfiles import is_link_file, is_web_url, read_link_file
from .naming import sanitize_name
from .sidecar import ModelRecord
from .sorting import GROUP, IGNORE, SEVERAL
from .text import one_line

NAMED_FILES = 3
USUAL_PORTS = {None, 80, 443}


def _plain(text: str) -> str:
    return normalize("NFC", text).casefold()  # macOS may hand out names with decomposed letters


def file_key(name: str, size: int) -> tuple[str, int] | None:
    """ADD-51: the name, as it is or would be in the library, and the size; None for other files."""
    name = PurePosixPath(name).name
    try:
        return (_plain(sanitize_name(name)), size) if is_model_file(name) else None
    except ValueError:  # refused when it is added
        return None


def link_key(url: str) -> tuple | None:
    """ADD-52: the address without what makes no difference; None if it is none."""
    url = url.strip()
    if not is_web_url(url):
        return None
    try:
        parts = urlsplit(url)
        host, port = (parts.hostname or "").removeprefix("www."), parts.port
    except ValueError:
        return None
    return host, None if port in USUAL_PORTS else port, parts.path.rstrip("/"), parts.query


def page_key(url: str) -> tuple | None:
    """The same, but None as well if it only names a website, which says nothing about the model (RDM-10)."""
    key = link_key(url)
    return key if key and (key[2] or key[3]) else None


@dataclass
class New:
    """What is compared of a new model, or of a new group itself. A title of a group is compared with those of groups."""

    title: str = ""
    files: Iterable[tuple[str, int]] = ()  # name and size
    links: Iterable[str] = ()
    group: bool = False


@dataclass
class Known:
    """A model or group of the library, and what it has in common with the new ones."""

    entry: Entry
    files: list[str]
    link: bool
    title: bool

    @property
    def same(self) -> str:
        """ADD-55, e.g. "same file: lid.stl; same title"."""
        found = []
        if self.files:
            more = len(self.files) - NAMED_FILES
            found.append(f"same file{'' if len(self.files) == 1 else 's'}: {', '.join(self.files[:NAMED_FILES])}"
                         + (f" and {more} more" if more > 0 else ""))
        return "; ".join(found + ["same source link"] * self.link + ["same title"] * self.title)


class KnownModels:
    """The models and groups of a library, to compare new ones with. What they have in common is looked up, since a list
    compares hundreds of folders with the whole library (ADD-60)."""

    def __init__(self, library: Library):
        self.entries = [*library.models, *library.groups]
        self._files: dict[tuple, dict[int, tuple[int, str]]] = {}  # key -> entry -> place among its files, and name
        self._links: dict[tuple, set[int]] = {}
        self._titles: dict[tuple[bool, str], set[int]] = {}  # of groups or of models
        for number, entry in enumerate(self.entries):
            self._titles.setdefault((entry.is_group, _plain(entry.title)), set()).add(number)
            if entry.is_group:
                continue
            for place, file in enumerate(entry.files):
                self._files.setdefault(file_key(file.name, file.size), {})[number] = place, PurePosixPath(file.name).name
            for url in entry.record.source_urls:
                self._links.setdefault(link_key(url), set()).add(number)

    def has_link(self, url: str) -> bool:
        """A model has this source link, even if it only names a website."""
        return link_key(url) in self._links

    def like(self, new: Iterable[New]) -> list[Known]:
        """Those that at least one of the new ones seems to be; those with the same file first, else by title."""
        new = list(new)
        files: dict[int, list[tuple[int, str]]] = {}
        for key in {file_key(*f) for each in new for f in each.files} - {None}:
            for number, file in self._files.get(key, {}).items():
                files.setdefault(number, []).append(file)
        links = _all(self._links, {page_key(url) for each in new for url in each.links} - {None})
        titles = _all(self._titles, {(each.group, _plain(one_line(each.title))) for each in new})
        found = [Known(self.entries[n], [name for _, name in sorted(files.get(n, []))], n in links, n in titles)
                 for n in sorted(files.keys() | links | titles)]
        return sorted(found, key=lambda known: not known.files)


def _all(index: dict[tuple, set[int]], keys: set[tuple]) -> set[int]:
    return set().union(*(index.get(key, ()) for key in keys))


def new_model(title: str, folder: Path, names: Iterable[str], details: Details, links: Iterable[str] = ()) -> New:
    """A model made of these files of a folder, with the links it will have (ADD-06, CLN-17, RDM-10)."""
    names = list(names)
    if isinstance(details.record, ModelRecord):
        links = details.record.source_urls
    else:
        links = [*links, *filter(None, (read_link_file(folder / n) for n in names if "/" not in n and is_link_file(n)))]
        if not links and (link := link_of([*read_all(folder, names), *details.found])):
            links = [link]
    return New(title, [(n, (folder / n).stat().st_size) for n in names if is_model_file(n)], links)


def new_group(title: str, folder: Path, members: Iterable) -> list[New]:
    """ADD-54: the group itself, with its own files, and its members (GroupMember)."""
    own = new_model("", folder, [f.name for f in list_files(folder)], Details())
    own.title, own.group = title, True
    return [own, *(_whole(m.name, m.source, m.details) for m in members)]


def _whole(title: str, folder: Path, details: Details) -> New:
    return new_model(title, folder, [f.name for f in all_model_files(folder)], details)


def what_becomes(row: BulkCandidate, answer: str) -> list[New]:
    """ADD-54: the models and groups that a folder becomes with this answer."""
    plan = row.plans.get(answer)
    if plan is None:
        return []
    if answer == GROUP:
        return new_group(row.title, row.source, plan.members)
    if answer == SEVERAL:
        return [new_model(p.title, p.folder, p.names, p.details, p.links) for p in plan.parts]
    return [_whole(row.title, row.source, plan.details)]


def all_it_can_become(row: BulkCandidate) -> Iterator[New]:
    """ADD-58."""
    for answer in row.answers:
        if answer != IGNORE:
            yield from what_becomes(row, answer)
