# SPEC-059: Files in a model's sub-folders

- Status: Draft, for the user's review (2026-12-25; step 20b; replaces SPEC-049)
- Owner: (user)
- Related: SPEC-003 (FIL-03), SPEC-027 (part names), SPEC-045, SPEC-001 (LIB-13, LIB-14), SPEC-009 (PRV-05),
  SPEC-004 (ADD-43), SPEC-050 (the answer "One model")

## Purpose

A model's files can lie in sub-folders (`Dragon/STL/`, `Dragon/Supported/`, `Lamp/images/`). Today 3D Butler
shows only the files directly in the model folder and does not import the others. They become ordinary
files of the model, with the sub-folder's name as part name.

## User story

As a maker whose models have sub-folders, I want to see and use all their files on the model's page, so that I
need not flatten the folders.

## Decisions

- A file in a sub-folder belongs to the part named after the sub-folder until the user enters another part name.
  The name is set once, when the folder becomes a model, and is an ordinary part name from then on: no second
  kind of part name (user, 2026-12-25).
- Part names hide file names only when each occurs once per file type (user, 2026-12-25).
- Q-330: deeper sub-folders give the whole path, "Supported / Large" (user, 2026-12-25).
- No models inside models: a sub-folder is either part of the model or, in a group, a member (SPEC-049
  withdrawn, user, 2026-12-25).
- Kept from SPEC-049: every sub-folder at any depth belongs to the model (Q-244, Q-247), and renaming the model
  leaves sub-folders and their files as they are (Q-246).

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| SUB-01 | The files in all sub-folders of a model folder, at any depth, are files of the model (revises FIL-03). Hidden files and folders are left out, and so are sub-folders with their own model or group record (still reported, LIB-13) and everything below them. | Must |
| SUB-02 | The details page lists these files with the model's other files and shows the sub-folder with the name. Preview, open, slicer and thumbnail choice work as for other files. | Must |
| SUB-03 | When a folder becomes a model, by adoption, by an answer of SPEC-050 or by import, each file in a sub-folder gets the sub-folder's name as part name, with the whole path for deeper sub-folders ("Supported / Large", Q-330). It is stored in the record as any part name and can be changed or cleared like one. | Must |
| SUB-04 | Files in sub-folders may share a part name: PRT-09 (unique per file type) applies only to files directly in the model folder, the only ones that a rename names by part. | Must |
| SUB-05 | Part names replace file names (SPEC-045 PNF-01, PNF-02) only when, in addition to the present condition, no part name occurs more than once for the same file type in that list. Otherwise the file names are shown, with the Part column. | Must |
| SUB-06 | Renaming a model and "Tidy file names" change only the files directly in the model folder, and only those decide whether it is single-part for renaming (PRT-11). On the pages, all files count. | Must |
| SUB-07 | The overview's file type filter and the automatic thumbnail (PRV-05) include these files; for the thumbnail, files directly in the model folder come first. | Must |
| SUB-08 | Importing a model copies its sub-folders with their files, except hidden ones (revises ADD-43). This holds for a single model, the list, and members of a group. | Must |
| SUB-09 | The edit page offers "Use sub-folder names as part names" when files in sub-folders have no part name. It fills only their empty fields and is stored on saving. This serves files added to a sub-folder later and models that already had a record. | Should |

## Acceptance criteria

- **AC-1** (SUB-01 to SUB-03, SUB-05): Given `Dragon/` with `STL/dragon.stl` and `Supported/dragon.stl`, when it
  becomes one model, then its record holds the part names "STL" and "Supported", and its page shows them in
  place of the file names.
- **AC-2** (SUB-03): Given AC-1, when the user enters "Print this" for the second file, then its part is "Print
  this"; when the field is cleared, the file has no part name, also after a rescan.
- **AC-3** (SUB-04, SUB-05): Given two STL files in `Supported/`, both with the part "Supported", then the edit page saves without a duplicate
  message and the details page shows both file names.
- **AC-4** (SUB-06): Given "Knight" with `knight.stl` and `Supported/knight.stl`, when it is renamed to
  "Paladin", then the files are `Paladin.stl` and `Supported/knight.stl`.
- **AC-5** (SUB-07): Given "Dragon" with its only 3MF file in a sub-folder, then the filter 3MF shows it.
- **AC-6** (SUB-08): Given a source folder `Lamp/` with `lamp.stl` and `images/photo.jpg`, when it is imported
  alone or from the list, then the library holds both files in the same structure.

- **AC-7** (SUB-09): Given a file added to `Supported/` after the adoption, when the user chooses "Use sub-folder
  names as part names" and saves, then it has the part "Supported" and the other part names are unchanged.

## Out of scope

- Moving files between sub-folders; renaming files in sub-folders.

## Open questions

- None (Q-330 answered; see Decisions).
