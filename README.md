# 3DButler

A locally run manager for 3D printing models.

3DButler keeps a library of models in a configurable directory, records
metadata (title, keywords, source, license, creator), shows previews of
printable files and opens them in their default programs, e.g. the slicer.

The project is developed spec-driven. Start with [specs/README.md](specs/README.md);
the build order is in [docs/roadmap.md](docs/roadmap.md).

## Status

Build steps 1 to 1d: start from the terminal, settings with path picker (creates a
missing library directory), reading the library, categories, import dialog, import of a
whole folder from anywhere on the disk, overview (grid/list) with search and filters by
category, keyword and file type.

## Running

Requires [uv](https://docs.astral.sh/uv/) (it provides the right Python version).

```sh
uv sync                    # once: install dependencies
uv run 3dbutler            # start and open the browser
uv run 3dbutler --help     # options: --port, --no-browser, --library
```

To try 3DButler on a copy of a library without changing the saved settings:

```sh
uv run 3dbutler --library /path/to/copy
```

## Tests

```sh
uv run pytest              # all tests, including browser tests
uv run pytest -m "not ui"  # without browser tests
uv run playwright install chromium   # once, for the browser tests
```
