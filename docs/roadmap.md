# Roadmap

Every step goes the same way: spec approved, tests written, built until all tests pass, checked by the user. Claude asks before
starting a step.

## Now: maintenance

Finished 2026-12-28. The next step is 26a.

| Part | Content | Status |
|------|---------|--------|
| M1 Specs | One spec per area that says how 3D Butler works today, in place of one per step; the errors found on the way corrected | Done, versions 1.4.0 to 1.4.11 |
| M2 Code | Split `web/app.py` by area, remove duplication, drop the old addresses (Q-397). Tests and behaviour stay as they are, except for the old addresses | Done, version 1.4.12 |
| M3 Tests | Sort the tests by area instead of by step, with shared helpers | Done, without a version of its own |

For M3, every refactoring of a test follows this order (user, 2026-12-26):

1. Make a small change to the production code so that the test must fail.
2. See it fail.
3. Refactor the test, without touching the production code.
4. See it fail again.
5. Revert the change of point 1.
6. See it pass.

If it does not fail in 4 or does not pass in 6, the refactoring has broken the test and is reverted. Tests with the same name
that check different things get different names.

This applies to every test, including those that are only moved or renamed, except where only comments or docstrings change
(Q-497). The changes of point 1 are made in a copy outside the repository, and a test has to fail at the same check in 2 and 4.

| Step of M3 | Content | Status |
|------------|---------|--------|
| 1 | Shared helpers for the browser tests | Done |
| 2 | Shared helpers for the other tests | Done |
| 3 | Library, file types, file names, folder kinds | Done |
| 4 | Categories, keywords, groups | Done |
| 5 | Adding and importing, sorting out folders | Done |
| 6 | Overview, details, editing in place, previews | Done |
| 7 | Settings, guidance, distribution, vision | Done |
| 8 | Acceptance criteria without a test: the list first, then the missing tests | Done |
| 9 | Clean-up: code that only tests use, the name `rule_zero`, the table of old IDs | Done |

File names and deleted duplicates: Q-498, Q-499.

## Next

The order can still change.

| Step | Content | Spec |
|------|---------|------|
| 26a | Adding a model from the library on the page of a group | SPEC-067 |
| 27 | ZIP archives: 27a showing what is in them, 27b unpacking them when importing | SPEC-047, SPEC-065 |
| 28 | Descriptions with formatting (Markdown) | SPEC-030 |
| 29 | Showing README and LICENSE files, recognizing the license | SPEC-019 |
| 30 | Editing files directly in the file table of the details page | to be written (Q-377) |
| 31 | A finer icon: small sizes, margins on macOS | SPEC-037 |

Deferred features are listed in `specs/README.md`, smaller ideas in `specs/deferred.md`.

## Done

| Step | What it brought | Version |
|------|-----------------|---------|
| 1 | The first usable 3D Butler: overview with categories, search and filters, settings, importing a folder | |
| 2 | Details page: editing, keywords, files, part names, renaming and moving models; light and dark appearance | 0.2.0 |
| 3 | 3D view and thumbnails for STL and 3MF, pictures from FreeCAD files; tidying file names, deleting | 0.3.0 to 0.3.5 |
| 4 | Finding new model folders with a rescan, importing many folders at once | 0.4.0, 0.4.1 |
| 5 | Groups: recognizing, importing, showing and editing them, managing their members | 0.5.0 to 0.5.5 |
| 6 | Automated tests on Windows, Linux and macOS; links to licenses | 0.6.0 |
| 7 | Own creations: marked with an icon, with a filter of their own | 0.7.0 |
| 8 | Starting without a terminal; downloads for macOS, Windows and Linux; fixing folder problems with a click | 0.8.0 to 0.8.5 |
| 9 | OBJ, OpenSCAD and Fusion files; sorting a group's own files into members | 0.9.0 to 0.9.2 |
| 10 | A window of its own instead of a browser tab; the first proper release | 0.10.0 to 1.0.0 |
| 11 | Photos and screenshots as thumbnails | 1.1.0 |
| 12 | Installing with Homebrew on macOS | |
| 13 | "What's new" after an update | 1.1.0 |
| 14 | STEP and G-code files, with print details | 1.1.0 |
| 15 | Sections that can be collapsed | 1.1.0 |
| 16 | Part names in place of file names | 1.1.0 |
| 17 | The top bar stays visible while scrolling | 1.1.0 |
| 18 | Categories of any depth, changed where they are shown | 1.1.0 |
| 19 | Not built: models inside models; step 20 took its place | |
| 20 | "What is this folder?": sorting out untidy libraries, splitting and combining models | 1.2.0 |
| 21 | Changing keywords on the overview | 1.1.0 |
| 22 | Help for new users: explanations of the pages and a sample model | 1.3.0 |
| 23 | Dialogs instead of pages, and keys for them | 1.2.0 |
| 24 | The category as a trail in the top bar | 1.3.0 |
| 25 | Editing the details where they are shown | 1.3.0 |
| 26 | Warning when a model that is added seems to be in the library already; many folders at once in less time | 1.4.16 |

The details of the steps, with their sub-steps such as 8c or 20a, are in this file as of the tag `v1.3.0`.
