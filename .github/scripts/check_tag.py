"""Whether the tag of a release fits the version in the source code (specs/areas/distribution.md, APP-10).

    python check_tag.py v1.5.0

Exit code 0 if it does. Uses only the standard library.
"""

import sys
import tomllib
from pathlib import Path


def main() -> int:
    tag = sys.argv[1]
    project = tomllib.loads((Path(__file__).parents[2] / "pyproject.toml").read_text(encoding="utf-8"))
    expected = f"v{project['project']['version']}"
    if tag == expected:
        print(f"The release {tag} fits the version in the source code.")
        return 0
    print(f'FAILED: the release has the tag "{tag}", but the source code needs the tag "{expected}". Nothing is built.')
    return 1


if __name__ == "__main__":
    sys.exit(main())
