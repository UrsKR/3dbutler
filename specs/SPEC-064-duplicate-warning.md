# SPEC-064: Warning about models that are already in the library

- Status: Draft; roadmap step 26 (user, 2026-12-26); to be refined, Q-487 to Q-489 open
- Related: areas "Adding and importing" (ADD-06, ADD-21, ADD-40), "What a folder is"

## Purpose

When adding or importing, the user learns that a model seems to be in the library already, and so avoids having it twice.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-26 | When a model is added or imported that seems to be in the library already (same file names and sizes), 3D Butler warns before anything is copied. | Must |

## Open questions

- Q-487: When does a model count as already there: all its files have the same name and size as those of one model in the
  library, or are some of them enough? A renamed model has other file names; comparing the contents would find it as well, but
  takes longer.
- Q-488: What can the user do after the warning: only add it anyway or cancel, or also open the model that is there?
- Q-489: Where does it apply: "Add model", "Add folder" with one model, the list with many folders, and new folders found by a
  rescan?
