# SPEC-065: Unpacking ZIP archives when importing

- Status: Draft; roadmap step 27b (user, 2026-12-26), after SPEC-047 (27a); to be refined, Q-490 to Q-492 open
- Related: SPEC-047 (contents of ZIP archives); areas "Adding and importing", "What a folder is", "File types" (OTH-04)

## Purpose

Many models are downloaded as ZIP archives. They can be imported without unpacking them by hand first.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-31 | A ZIP archive can be imported; it is unpacked into the folder of the new model. | Must |

## Open questions

- Q-490: Is the archive itself kept in the library, next to the unpacked files, or left out?
- Q-491: An archive can hold several models or a group. Is it treated like a folder with the same content, i.e. with the
  question "What is this folder?"?
- Q-492: Where is an archive chosen: in "Add folder", in "Add model", or in both?
