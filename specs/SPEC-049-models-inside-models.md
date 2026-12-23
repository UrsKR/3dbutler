# SPEC-049: Model folders inside model folders

- Status: Draft (roadmap step 19; user, 2026-12-21)
- Owner: (user)
- Related: SPEC-001 (LIB-13), SPEC-014 (GRP-11, GRP-12, GRP-19), SPEC-004 (ADD-02, ADD-07), SPEC-048,
  SPEC-050

## Purpose

A model folder may not contain another folder with model files (LIB-13); such folders are reported as
"nested" and not adopted. Groups (SPEC-014) cover one case: a folder at the third level with model
sub-folders. Feedback from a user (2026-12-21): a model folder inside a model folder is frequent.

## Typical cases (to confirm with the user's and users' libraries)

1. Sub-folders that are parts of one model: `Knight/STL/`, `Knight/Supported/`, `Knight/Unsupported/`.
2. Variants: `Shelf/` with `shelf.stl` and `Shelf/Wide/` with `shelf wide.stl`.
3. Collections that are groups, but not at the third level (GRP-19, deferred). Since step 18a the rescan
   adopts no groups at all (GRP-11 withdrawn, SPEC-048 Q-291); a folder with own model files and model
   sub-folders (e.g. a figure with base and add-ons) is the case left for this spec (Q-245).
4. Folders without model files (`Images/`, `Docs/`): not nested today, but not part of the model either.

## User story

As a maker whose model folders contain sub-folders with model files, I want 3D Butler to accept them, so
that I need not flatten every model folder first.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| NST-01 | Sub-folders of a model folder can belong to the model: their files are listed (under the sub-folder's name) and can be previewed, opened and chosen as thumbnail. Which sub-folders: Q-244. | Must |
| NST-02 | A folder with model files and model sub-folders can be a group at any level (GRP-19): Q-245. | Should |
| NST-03 | Folders that remain nested after NST-01 and NST-02 are reported as today, with a fix offered by the guided clean-up (SPEC-050). | Must |
| NST-04 | Renaming a model (LIB-14) renames files in its sub-folders as well, or leaves them: Q-246. | Must |

## Acceptance criteria (draft)

- **AC-1** (NST-01): Given `Knight/` with `knight.3mf` and `Knight/Supported/knight supported.stl`, when
  the library is rescanned, then "Knight" is adopted and its page lists both files.

## Out of scope

- Moving files between folders automatically.

## Open questions

- Q-244: which sub-folders belong to the model: all, only those without own sub-folders, or only those
  with typical names (STL, Supported, Unsupported, Parts, Files)? Or should the user decide per folder?
- Q-245: should a folder with own model files and model sub-folders become a group automatically at any
  level, or be marked as group by the user (GRP-19)?
- Q-246: does renaming a model rename the files in its sub-folders (rules of LIB-14)?
- Q-247: do sub-folders without model files (`Images/`, `Docs/`) belong to the model too (their images
  for SPEC-046, their files in the file list)?
