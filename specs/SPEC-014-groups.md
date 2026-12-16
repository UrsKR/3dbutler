# SPEC-014: Groups of models

- Status: Draft (resumed 2026-12-16 for build step 5, before step 6; earlier: Deferred 2026-12-13, start with single models only)
- Related: SPEC-001, SPEC-004, SPEC-005, SPEC-006, SPEC-007

## Purpose

Some models belong together (parts of one project, a set of variants) and are
better stored and shown as a group.

## Options (from the original SPEC-001 draft, former Q-004)

- **A:** A group directory contains one sub-directory per model, plus a group
  metadata file (`3dbutler-group.json`).
  ```
  <root>/desk-organizer/
    3dbutler-group.json
    pen-holder/   3dbutler.json, pen-holder.stl
    drawer/       3dbutler.json, drawer.3mf
  ```
- **B:** One directory holds the files of several models; the sidecar assigns
  files to models.
- Open: may groups be nested?

## Cases from the user's collection (2026-12-16)

The user confirmed that these folders are groups (2026-12-16). Paths are relative
to the library root; they are the cases that step 4a reports as "not adopted".

- **G-1 Variants without own files:** `Home/Skadis/Shelf/` contains no model files
  itself, only model folders: `4dot8mm Hooks Clearance/`, `5dot0mm Hooks Clearance/`,
  `Cloud/`. The group sits where a model would sit (category/subcategory/group), so
  its members are one level deeper than CAT-08 allows.
- **G-2 Base model and add-on:** `Toys & Gaming/Board Games/Etherfields/` contains
  `Etherfields Token Organizer - 4671040/` and `AddOn Remix/`. It has the same structure as G-1.
- **G-3 Group with its own files:** `Toys & Gaming/Miniatures/Dummy13/` contains
  model folders `Core/`, `Feminine Torso/`, `Gym Equipment/` and, directly in the
  group folder, a 3MF that combines parts from the member folders into one print
  project (user, 2026-12-16). Option A as drafted above has no place for such files.

## Requirements (draft, moved from other specs)

| ID | Requirement | Priority | Origin |
|----|-------------|----------|--------|
| GRP-01 | Support groups of related models. | Deferred | LIB-03 |
| GRP-02 | Move models into, out of and between groups. | Deferred | LIB-08 |
| GRP-03 | Choose group when creating a model. | Deferred | ADD-06 (old) |
| GRP-04 | Show group membership on overview cards; filter by group. | Deferred | OVR-02, OVR-08 |
| GRP-05 | Show other models of the same group on the details page. | Deferred | DET-12 |
| GRP-06 | Keywords on groups. | Deferred | KEY-08 |
| GRP-07 | Overview: one card per group or flat list with group label. | Deferred | Q-014 |
| GRP-08 | A group directory may sit where a model directory may sit (`<root>/<category>/<subcategory>/<group>/`, or higher). Its model directories are members of the group; the group level does not count as a category level (CAT-01, CAT-08), so members keep the group's category and subcategory. | Draft | G-1, G-2 |
| GRP-09 | A group directory may contain files of its own besides its model directories, e.g. a 3MF that combines parts of several members into one print project. These files belong to the group, not to any member, and are shown with the group. | Draft | G-3 |
| GRP-10 | A group directory is not a model directory: LIB-13 (no model inside a model) stays in force for models; a model directory inside a group directory is not a conflict. | Draft | G-1 to G-3 |
| GRP-11 | A rescan (SPEC-004 ADD-01) shall recognise existing group folders such as G-1 to G-3; how (automatically, or by the user marking a folder as group) is open (Q-113). | Draft | G-1 to G-3 |

## Open questions

- Q-004: how groups work. Option A (one folder per member, group file in the group folder) fits G-1 to G-3, extended by GRP-09; option B does not fit them. To be confirmed.
- Q-113: how are existing group folders recognised on a rescan: automatically (a folder without a sidecar whose sub-folders hold model files is adopted as a group), or only after the user marks it as group?
- Q-114: group files (GRP-09): which metadata does a group carry (title, description, source links, keywords as GRP-06), and are its own files shown like a model's file list, with preview and thumbnail?
- Q-115: may groups be nested (a group inside a group)? None of G-1 to G-3 needs it.

## Note

Until this spec is resumed, a model may still lie at any depth below the
library root (LIB-02), so an existing collection organised in sub-directories
remains usable; the intermediate directories simply have no meaning for
3DButler yet.
