"""Which models of the library a new one seems to be (ADD-26, ADD-51 to ADD-54): one file, source link or title in
common is enough. Only reads."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from unicodedata import normalize
from urllib.parse import urlsplit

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
    """The models and groups of a library, to compare new ones with."""

    def __init__(self, library: Library):
        self.models = [(m, {file_key(f.name, f.size): PurePosixPath(f.name).name for f in m.files},
                        {link_key(url) for url in m.record.source_urls}, _plain(m.title)) for m in library.models]
        self.groups = [(g, _plain(g.title)) for g in library.groups]

    def like(self, new: Iterable[New]) -> list[Known]:
        """Those that at least one of the new ones seems to be; those with the same file first, else by title."""
        new = list(new)
        files = {file_key(*f) for each in new for f in each.files} - {None}
        links = {link_key(url) for each in new for url in each.links} - {None}
        titles, group_titles = ({_plain(one_line(each.title)) for each in new if each.group is group} - {""}
                                for group in (False, True))
        found = [Known(model, [name for key, name in own.items() if key in files], bool(urls & links), title in titles)
                 for model, own, urls, title in self.models]
        found += [Known(group, [], False, title in group_titles) for group, title in self.groups]
        return sorted((k for k in found if k.files or k.link or k.title), key=lambda k: not k.files)


def new_model(title: str, folder: Path, names: Iterable[str], details: Details, links: Iterable[str] = ()) -> New:
    """A model made of these files of a folder, with the links it will have (ADD-06, CLN-17)."""
    names = list(names)
    if isinstance(details.record, ModelRecord):
        links = details.record.source_urls
    else:
        links = [*links, *filter(None, (read_link_file(folder / n) for n in names if "/" not in n and is_link_file(n)))]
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
