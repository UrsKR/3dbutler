# SPEC-027: Parts (part names for files)

- Status: Implemented (2026-12-15; deferred and withdrawn requirements excluded). Earlier: Approved (2026-12-14, scope of build step 2 per docs/roadmap.md). (derived from the user's remark on Q-042, 2026-12-13)
- Related: SPEC-001 (LIB-14), SPEC-002, SPEC-003, SPEC-006

## Purpose

A model often consists of several parts (e.g. "Pen Tray": left bracket,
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
| PRT-10 | When a rename gives a file a name that no longer contains its old name, the old name (without extension) is kept as part name, unless the file already has one (LIB-14; Q-053, Q-055). Not for CAD and printable files of single-part models (PRT-11, Q-096). | Must |
| PRT-02 | The system shall store part names in the sidecar and keep them assigned to the right file when files are renamed by 3D Butler (LIB-14). | Must |
| PRT-03 | The system shall show the part name in the file list of the details page and allow sorting/grouping the file list by part. | Must |
| PRT-04 | The system shall allow the same part name on several files (e.g. CAD and printable file of the same part). | Must |
| PRT-05 | When a file is renamed or removed outside 3D Butler, the system shall show its part name as orphaned after a rescan and let the user re-assign or drop it, instead of silently losing it. | Should |
| PRT-06 | (Generalised by SPEC-058, deferred: part names from file names by a regular expression.) The system shall propose a part name derived from the file name (e.g. `pen-tray-right-rear-bracket.stl` -> "right rear bracket") when the model is adopted or imported. | Could, after the first version (Q-052) |
| PRT-07 | When every CAD and printable file of a model has a part name, renaming the model renames them to `<title> - <part name>.<extension>` (LIB-14, rule 0; Q-051). | Must |
| PRT-08 | The system shall show, while part names are edited, whether all CAD and printable files have one, i.e. whether rule 0 applies at the next rename. | Should |
| PRT-09 | Part name plus extension shall be unique within a model; a duplicate is reported when it is entered. Files in sub-folders may share a part name (SPEC-059 SUB-04). | Must |
| PRT-11 | A model in which no CAD format and no printable format (extension, case ignored) occurs more than once is **single-part**: it is assumed to have no sub-parts (Q-094, Q-098). Part names are not offered or shown for it (D-6, Q-095), and renaming names its files `<title>.<extension>` right away (LIB-14, Q-096). For files in sub-folders see SPEC-059 SUB-06. | Must |

## Acceptance criteria

- **AC-1** (PRT-01, PRT-02): Given file `bracket.stl` with part name "bracket" in model "Pen Tray", when the model is renamed, then the file (wherever its name ends up) still carries the part name "bracket".
- **AC-2** (PRT-04): Given `left.FCStd` and `left.stl`, when both get the part name "left", then the file list shows both under the part "left".
- **AC-3** (PRT-05): Given `bracket.stl` with part name "bracket" is deleted in Finder, when the library is rescanned, then the details page shows the part name "bracket" as orphaned.

- **AC-4** (PRT-01, PRT-02): Given model "Pen Tray" with `left.FCStd` and `left.stl`, when the user enters "left" for both on the edit page and saves, then the sidecar's `file_info` holds `{"part_name": "left"}` for both files and the details page shows "left" in the Part column.
- **AC-5** (PRT-09): Given `left.stl` with part name "left", when the user enters "Left" for `old.stl` and saves, then nothing is saved and the page names the duplicate; the same duplicate is marked while typing.
- **AC-6** (PRT-08): Given `a.FCStd` with a part name and `a.stl` without, then the edit page says that 1 of 2 CAD and printable files has a part name; when the user types a part name for `a.stl`, the note changes to say that all have one, without reloading.
- **AC-7** (PRT-05): Given orphaned part name "bracket" (from `bracket.stl`), when the user assigns it to `bracket_v2.stl` on the edit page and saves, then `bracket_v2.stl` has the part name "bracket" and no orphaned part name remains; when instead the user chooses "Drop", the entry is removed.
- **AC-9** (PRT-11): Given models with (a) `clip.stl` only, (b) `clip.stl` and `clip.3MF`, (c) `clip.FCStd`, `clip.stl`, `info.pdf`, (d) only `clip.FCStd`, then each is single-part; given (e) `a.stl` and `b.STL`, (f) only `a.FCStd` and `b.FCStd`, or (g) `a.FCStd`, `b.FCStd` and `tray.stl`, then it is not.
- **AC-10** (PRT-11, D-6): Given single-part model "Clip" with `clip.stl` and `clip.3mf`, then the edit page has no part-name fields (the note about renaming was dropped with step 25c); the details page has no Part column, no grouping choice and no orphaned part names, even if the sidecar holds part names; saving the edit page leaves `file_info` untouched.
- **AC-8** (PRT-03): Given part names on several files, when the user switches the file list to "Group by part", then there is one group row per part name, in alphabetical order, and a last group "Without part name".

## Decisions for build step 2g (confirmed by the user 2026-12-14, "fine for now")

- **D-1, where part names are edited (PRT-01):** on the existing edit page, in a section "Part names" listing every file of the model (CAD, printable, other, in the order of the details page) with an optional text field. The same protection against changes made elsewhere applies (MOD-09). Part names are trimmed and inner whitespace is collapsed; an empty field removes the part name. Other entries in `file_info` are kept.
- **D-2, grouping (PRT-03):** the details page offers "Group by: Type | Part" above the file list, shown only when at least one file has a part name. "Type" (the default) is the grouping of DET-04. "Part" shows one group row per part name in alphabetical order; part names that differ only in case form one group, headed by the spelling of its first file; a last group "Without part name" follows; within a group, files are listed CAD, printable, other, then by name. The choice is part of the address (`?group=part`) and not stored.
- **D-3, uniqueness (PRT-09):** two part names count as the same when they would give the same file name under rule 0, i.e. after the naming rule of LIB-05 and ignoring case; extensions are compared ignoring case. A part name that gives no usable file name (e.g. only dots) is refused. The check runs on saving (nothing is saved, the fields are marked) and, as a help, while typing. Orphaned part names do not take part in the check.
- **D-4, rule-0 note (PRT-08):** shown in the "Part names" section and updated while typing, e.g. "2 of 3 CAD and printable files have a part name. Renaming the model names them by part only when all have one." or "All 3 CAD and printable files have a part name, so renaming the model will name them `<title> - <part name>`." Models without CAD and printable files show no note.
- **D-5, orphaned part names (PRT-05):** a `file_info` entry whose file name does not match a file in the model directory (exact spelling) is orphaned. The details page lists them below the file list ("Orphaned part names: bracket (was bracket.stl)") with a pointer to the edit page. The edit page offers per orphaned name: "Keep" (default), "Drop", or "Assign to <file>". Assigning to a file whose part-name field is not empty is refused with a message; assigning moves only the part name, and the orphaned entry is removed.

- **D-6, single-part models (PRT-11; user decision 2026-12-14, Q-095):** Since step 25c the note described next is gone, because the title is no longer edited on that page (user, 2026-12-26). Before: the edit page shows, instead of the "Part names" section, the note "This model has a single part, so renaming the model names its CAD and printable files “<title>.<extension>”." (no note if the model has no CAD or printable file). The details page shows no Part column, no "Group by" choice and no orphaned part names. Part names already in the sidecar are kept unchanged and become visible again when the model gets a second file of a CAD or printable format.

## Open questions

- Q-051: answered: if all files have part names, rename all to `<title> - <part>.<ext>` (PRT-07).
- Q-052: answered: Could, after the first version.
- Q-054: answered: no, only a name.
- Q-053: answered: yes (PRT-10).
- Q-056: answered: yes (PRT-01).
