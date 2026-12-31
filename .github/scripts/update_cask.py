"""Enters a release in the Homebrew cask (specs/areas/distribution.md, BRA-01, BRA-04).

    python update_cask.py tap/Casks/3dbutler.rb v1.5.0 dist/3D-Butler-1.5.0.dmg

Changes only the version and the checksum, and only towards a newer version. Exit code 1 if that is not possible; the cask
is unchanged then. Uses only the standard library.
"""

import hashlib
import re
import sys
from pathlib import Path


class Refused(Exception):
    pass


def numbers(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def value(cask: str, name: str, form: str) -> re.Match:
    """The only line of the cask with this name; group 1 is its value."""
    found = re.findall(rf"^\s*{name}\b", cask, re.MULTILINE)
    match = re.search(rf'^  {name} "({form})"$', cask, re.MULTILINE)
    if len(found) != 1 or not match:
        raise Refused(f'The cask needs exactly one line "{name}" of the usual form.')
    return match


def update(file: Path, tag: str, image: Path) -> str:
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise Refused(f"The tag {tag!r} does not have the form v1.5.0.")
    version = tag.removeprefix("v")
    cask = file.read_bytes().decode("utf-8")
    present = value(cask, "version", r"\d+\.\d+\.\d+")[1]
    value(cask, "sha256", "[0-9a-f]{64}")
    if numbers(version) < numbers(present):
        return f"The cask stays at version {present}, since {version} is older."
    checksum = hashlib.sha256(image.read_bytes()).hexdigest()
    for name, form, new in (("version", r"\d+\.\d+\.\d+", version), ("sha256", "[0-9a-f]{64}", checksum)):
        start, end = value(cask, name, form).span(1)
        cask = cask[:start] + new + cask[end:]
    file.write_bytes(cask.encode("utf-8"))
    return f"The cask has version {version} with the checksum {checksum}."


def main() -> int:
    file, tag, image = sys.argv[1:]
    try:
        print(update(Path(file), tag, Path(image)))
    except (Refused, OSError, UnicodeDecodeError) as error:
        print(f"::error::The Homebrew cask was not updated. {error}")  # GitHub shows it in the summary of the run
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
