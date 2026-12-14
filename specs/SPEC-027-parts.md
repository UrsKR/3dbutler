# SPEC-027: Parts (part names for files)

- Status: Approved (2026-12-14, scope of build step 2 per docs/roadmap.md). (derived from the user's remark on Q-042, 2026-12-13)
- Related: SPEC-001 (LIB-14), SPEC-002, SPEC-003, SPEC-006

## Purpose

A model often consists of several parts (e.g. "Paper Tray": left bracket,
right bracket, tray, dowel). Each file therefore needs to be able to carry a
**part name**, independent of its file name, so that the parts stay
recognisable when files are renamed and so that file names can be derived
from model title and part name (LIB-14, rule 0).

## Concept

- A part name is optional information per file, stored in the sidecar
  (`file_info`, SPEC-002).
- Several files can carry the same part name, e.g. `left.FCStd` and `left.stl`
  are the CAD source and the printable file of the part "left".
- Files without a part name are treated as "the whole model".

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| PRT-01 | The system shall allow assigning an optional part name to every file of a model: CAD, printable and other files (Q-056). Whether rule 0 of LIB-14 applies depends only on the CAD and printable files. | Must |
| PRT-10 | When a rename gives a file a name that no longer contains its old name, the old name (without extension) is kept as part name, unless the file already has one (LIB-14; Q-053, Q-055). | Must |
| PRT-02 | The system shall store part names in the sidecar and keep them assigned to the right file when files are renamed by 3DButler (LIB-14). | Must |
| PRT-03 | The system shall show the part name in the file list of the details page and allow sorting/grouping the file list by part. | Must |
| PRT-04 | The system shall allow the same part name on several files (e.g. CAD and printable file of the same part). | Must |
| PRT-05 | When a file is renamed or removed outside 3DButler, the system shall show its part name as orphaned after a rescan and let the user re-assign or drop it, instead of silently losing it. | Should |
| PRT-06 | The system shall propose a part name derived from the file name (e.g. `madebya2-paper-tray-right-rear-bracket.stl` -> "right rear bracket") when the model is adopted or imported. | Could, after the first version (Q-052) |
| PRT-07 | When every CAD and printable file of a model has a part name, renaming the model renames them to `<title> - <part name>.<extension>` (LIB-14, rule 0; Q-051). | Must |
| PRT-08 | The system shall show, while part names are edited, whether all CAD and printable files have one, i.e. whether rule 0 applies at the next rename. | Should |
| PRT-09 | Part name plus extension shall be unique within a model; a duplicate is reported when it is entered. | Must |

## Acceptance criteria

- **AC-1** (PRT-01, PRT-02): Given file `bracket.stl` with part name "bracket" in model "Paper Tray", when the model is renamed, then the file (wherever its name ends up) still carries the part name "bracket".
- **AC-2** (PRT-04): Given `left.FCStd` and `left.stl`, when both get the part name "left", then the file list shows both under the part "left".
- **AC-3** (PRT-05): Given `bracket.stl` with part name "bracket" is deleted in Finder, when the library is rescanned, then the details page shows the part name "bracket" as orphaned.

## Open questions

- Q-051: answered: if all files have part names, rename all to `<title> - <part>.<ext>` (PRT-07).
- Q-052: answered: Could, after the first version.
- Q-054: answered: no, only a name.
- Q-053: answered: yes (PRT-10).
- Q-056: answered: yes (PRT-01).
