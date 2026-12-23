# SPEC-045: Part names instead of file names

- Status: Draft (noted at the user's request 2026-12-19; to be refined; scheduled at the end of the roadmap)
- Owner: (user)
- Related: SPEC-027 (part names, PRT-03, PRT-04, PRT-07, PRT-08, PRT-11), SPEC-006 (details page,
  DET-04), SPEC-014 (GRP-13, group page), SPEC-044 (collapsible sections), SPEC-001 (LIB-14, rule 0)

## Purpose

File names are often long and technical, while part names say what a file is ("left bracket"). When
every part has a name, the file list can show the part names and hide the file names.

## Idea as given by the user (2026-12-19)

- File names are hidden when all parts have names.
- For groups: when all members' files have part names.

## Requirements (first draft, to be refined)

| ID | Requirement | Priority |
|----|-------------|----------|
| PNF-01 | On a model's details page, when every file in question (Q-207) has a part name, the file list shows the part names in place of the file names. | Must |
| PNF-02 | On a group's details page, when every file in question of the group's own files and of all its members has a part name, all file lists of the page show part names in place of file names (Q-210). | Must |
| PNF-03 | The file name stays reachable (Q-208). | Must |

## Considerations

- **Relation to rule 0 (PRT-07, PRT-08):** "every CAD and printable file has a part name" is already the
  condition for rule 0 of LIB-14 and is shown while editing. Using the same condition here would keep
  one meaning of "all parts have names".
- **Several files per part (PRT-04):** a CAD and a printable file may share a part name; the rows then
  differ only by format, which the list already shows.
- **Single-part models (PRT-11):** they have no part names, so the condition is never met for them.
- **Group pages:** the member sections show no part column today (GRP-13); PNF-02 would add part
  names there.

## Open questions

- Q-207: Which files must have a part name: all files, or only CAD and printable files (as rule 0)?
  And how are the other files (README, LICENSE, pictures) shown then: with file name, or also only with
  a part name if they have one?
- Q-208: Where is the file name still shown: as tooltip, on the edit page only, behind a switch "Show
  file names", or in a column that can be shown?
- Q-209: Is hiding automatic, or a setting (per model, per group, or global)?
- Q-210: Groups: one condition for the whole page (all members), or per member section?
- Q-211: Single-part models: show the model's title (or nothing) in place of the file names?
- Q-212: Should the overview's search or the 3D view's file label also use part names?
