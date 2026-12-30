# Specifications

- **`areas/`** describes how 3D Butler works today, one spec per area.
- **`SPEC-NNN-short-name.md`** describes a feature that is planned or deferred. When it is built, it is merged into its area and
  deleted here.
- [deferred.md](deferred.md) lists smaller ideas without a spec, [open-questions.md](open-questions.md) all questions and answers.
- Architecture decisions: [../docs/adr/](../docs/adr/). Build order: [../docs/roadmap.md](../docs/roadmap.md).

## How specs are written

- Requirements are plain sentences about what 3D Butler does, for readers who do not know its code. Each has a stable ID (a
  prefix and a number, e.g. `LIB-01`). IDs are never reused.
- Priority per requirement: **Must**, **Should** (less important), **Could** (nice to have).
- Acceptance criteria use Given / When / Then and name the requirements they belong to. In the areas, their IDs carry the area,
  e.g. `AC-LIB-01`.
- Implementation details that are worth knowing are in "Technical notes", reasons in "Decisions".
- Open questions live in the spec (section "Open questions") and are mirrored in `open-questions.md` with the same ID (`Q-NNN`).
- What holds for two or more areas is written once (user, 2026-12-26). If it belongs to one of them, the others name its ID,
  e.g. LIB-05 for names of folders. If it belongs to none and is more than a rule or two, it gets a spec of its own on
  which the others are based, e.g. `areas/folder-kinds.md` or `areas/editing-in-place.md`. Rules that only look alike stay apart, and the specs say why.
  Every new or revised spec is compared with the area specs already revised before the user reviews it (user, 2026-12-26).
- A new feature starts with `_template.md`, with the next free number.

## Areas

| Area | About |
|------|-------|
| [Vision and constraints](areas/vision.md) | What 3D Butler is for, what holds everywhere, glossary |
| [Library, records and deleting](areas/library.md) | The library folder, model folders, records, deleting |
| [What a folder is](areas/folder-kinds.md) | Which folders are models, groups or unclear |
| [Categories](areas/categories.md) | Category paths, moving, renaming levels |
| [Groups](areas/groups.md) | Groups and their members |
| [Keywords](areas/keywords.md) | Keywords of models, the Keywords page |
| [File types](areas/file-types.md) | Which files are recognized, and what can be done with them |
| [File and part names](areas/file-names.md) | Names of files, part names, tidying |
| [Adding and importing](areas/adding.md) | "Add model", "Add folder / archive", import of many folders, rescan |
| [Sorting out folders](areas/sorting.md) | Folder problems, unclear folders, splitting and combining |
| [Overview](areas/overview.md) | Cards, list, search, filters |
| [Details pages and editing](areas/details.md) | Pages of models and groups, licenses, own creations |
| [Editing in place](areas/editing-in-place.md) | The panels for changing something where it is shown |
| [Previews and thumbnails](areas/previews.md) | 3D view, pictures, thumbnails |
| [Dialogs, appearance, guidance](areas/guidance.md) | Dialogs, keys, appearance, explanations, "What's new" |
| [Settings, start, window](areas/settings.md) | Settings, starting, stopping, window, launchers |
| [Distribution and test systems](areas/distribution.md) | Downloads, Homebrew, releases, automated tests |

## Planned features

| Spec | Title | Roadmap |
|------|-------|---------|
| [SPEC-074](SPEC-074-adoption-hint.md) | A lasting hint about models that are not adopted yet | Step 27d |
| [SPEC-030](SPEC-030-markdown-description.md) | Description as Markdown | Step 28 |
| [SPEC-019](SPEC-019-license-readme-files.md) | Showing README and LICENSE file contents | Step 29 |
| [SPEC-037](SPEC-037-icon-refinements.md) | Icon refinements | Step 31 |

Step 30, editing files in the file table of the details page, has no spec yet (Q-377).

## Deferred features

| Spec | Title | Status |
|------|-------|--------|
| [SPEC-024](SPEC-024-filetype-lychee.md) | Lychee slicer project files | Deferred |
| [SPEC-033](SPEC-033-fast-3mf-reader.md) | Faster reading of large 3MF files | Deferred |
| [SPEC-042](SPEC-042-languages.md) | Languages of the user interface | Deferred |
| [SPEC-053](SPEC-053-homebrew-cask-automation.md) | Automatic update of the Homebrew cask | Deferred |
| [SPEC-054](SPEC-054-flatpak-updates.md) | Updates for the Flatpak (Linux) | Deferred indefinitely |
| [SPEC-056](SPEC-056-collapse-all.md) | "Collapse all" and "Expand all" on the group page | Deferred |
| [SPEC-057](SPEC-057-bulk-keywords.md) | Keywords for several models at once | Deferred |
| [SPEC-058](SPEC-058-part-names-by-pattern.md) | Part names from file names by a regular expression | Deferred |

## Earlier specs

Until 2026-12-27, there was one spec per build step or feature. Decision records, the open questions and the roadmap still name
their numbers. The files are in the tag `v1.3.0`, those of SPEC-047, SPEC-064, SPEC-065 and SPEC-067 to SPEC-073 only in the history of the repository.

| Earlier spec | Now in |
|------|-------|
| SPEC-000 | [Vision and constraints](areas/vision.md) |
| SPEC-001 | [Library, records and deleting](areas/library.md); [File and part names](areas/file-names.md) |
| SPEC-002 | [Library, records and deleting](areas/library.md) |
| SPEC-003 | [File types](areas/file-types.md) |
| SPEC-004 | [Adding and importing](areas/adding.md); [What a folder is](areas/folder-kinds.md); [Sorting out folders](areas/sorting.md) |
| SPEC-005 | [Overview](areas/overview.md) |
| SPEC-006 | [Details pages and editing](areas/details.md) |
| SPEC-007 | [Keywords](areas/keywords.md) |
| SPEC-009 | [Previews and thumbnails](areas/previews.md) |
| SPEC-011 | [Settings, start, window](areas/settings.md) |
| SPEC-012 | [File types](areas/file-types.md); [Previews and thumbnails](areas/previews.md) |
| SPEC-014 | [Groups](areas/groups.md); [Adding and importing](areas/adding.md) |
| SPEC-015 | [Settings, start, window](areas/settings.md) |
| SPEC-016 | [Settings, start, window](areas/settings.md) |
| SPEC-017 | [Categories](areas/categories.md) |
| SPEC-018 | [File types](areas/file-types.md); [Overview](areas/overview.md) |
| SPEC-020 | [File types](areas/file-types.md); [Previews and thumbnails](areas/previews.md) |
| SPEC-021 | [File types](areas/file-types.md); [Previews and thumbnails](areas/previews.md) |
| SPEC-022 | [File types](areas/file-types.md); [Previews and thumbnails](areas/previews.md) |
| SPEC-023 | [File types](areas/file-types.md); [Previews and thumbnails](areas/previews.md) |
| SPEC-025 | [File types](areas/file-types.md); [Previews and thumbnails](areas/previews.md) |
| SPEC-027 | [File and part names](areas/file-names.md) |
| SPEC-028 | [Distribution and test systems](areas/distribution.md) |
| SPEC-029 | [Library, records and deleting](areas/library.md) |
| SPEC-031 | [Details pages and editing](areas/details.md); [Overview](areas/overview.md) |
| SPEC-032 | [Dialogs, appearance, guidance](areas/guidance.md) |
| SPEC-034 | [File and part names](areas/file-names.md) |
| SPEC-035 | [Groups](areas/groups.md); [Adding and importing](areas/adding.md) |
| SPEC-036 | [Details pages and editing](areas/details.md) |
| SPEC-038 | [Distribution and test systems](areas/distribution.md) |
| SPEC-039 | [Settings, start, window](areas/settings.md) |
| SPEC-040 | [Distribution and test systems](areas/distribution.md) |
| SPEC-041 | [Sorting out folders](areas/sorting.md) |
| SPEC-043 | [Groups](areas/groups.md) |
| SPEC-044 | [Details pages and editing](areas/details.md) |
| SPEC-045 | [File and part names](areas/file-names.md) |
| SPEC-046 | [Previews and thumbnails](areas/previews.md) |
| SPEC-047 | [File types](areas/file-types.md) |
| SPEC-048 | [Categories](areas/categories.md); [Adding and importing](areas/adding.md); [Groups](areas/groups.md) |
| SPEC-050 | [What a folder is](areas/folder-kinds.md); [Sorting out folders](areas/sorting.md); [Adding and importing](areas/adding.md) |
| SPEC-051 | [Keywords](areas/keywords.md); [Editing in place](areas/editing-in-place.md) |
| SPEC-052 | [Dialogs, appearance, guidance](areas/guidance.md) |
| SPEC-055 | [Dialogs, appearance, guidance](areas/guidance.md) |
| SPEC-059 | [Library, records and deleting](areas/library.md); [File and part names](areas/file-names.md) |
| SPEC-060 | [Sorting out folders](areas/sorting.md); [What a folder is](areas/folder-kinds.md) |
| SPEC-061 | [Dialogs, appearance, guidance](areas/guidance.md); [Adding and importing](areas/adding.md) |
| SPEC-062 | [Categories](areas/categories.md); [Editing in place](areas/editing-in-place.md) |
| SPEC-063 | [Editing in place](areas/editing-in-place.md); [Details pages and editing](areas/details.md) |
| SPEC-064 | [Adding and importing](areas/adding.md) |
| SPEC-065 | [Adding and importing](areas/adding.md) |
| SPEC-067 | [Groups](areas/groups.md) |
| SPEC-068 | [Overview](areas/overview.md) |
| SPEC-069 | [Settings, start, window](areas/settings.md) |
| SPEC-070 | [Overview](areas/overview.md) |
| SPEC-071 | [Categories](areas/categories.md); [Keywords](areas/keywords.md); [Overview](areas/overview.md) |
| SPEC-072 | [Settings, start, window](areas/settings.md) |
| SPEC-073 | [Sorting out folders](areas/sorting.md) |

Withdrawn, never built or removed again:

| Earlier spec | Title | Reason |
|------|-------|--------|
| SPEC-008 | Source links and loading metadata from websites | user, 2026-12-17: entering it by hand is good enough |
| SPEC-010 | Handing files over to a slicer | 2026-12-14: "Open" already opens them in the slicer |
| SPEC-013 | Importing from websites | 2026-12-17: the websites block automated access, and 3D Butler does not use the internet |
| SPEC-026 | File type: FreeCAD backup | user, 2026-12-23 |
| SPEC-049 | Model folders inside model folders | user, 2026-12-25: too close to groups; files in sub-folders and "What is this folder?" took its place |

Single requirements withdrawn by the user (2026-12-26): marking a folder as a group by hand (GRP-19), moving instead of copying
when importing (ADD-32), starting at login (LCH-05).
