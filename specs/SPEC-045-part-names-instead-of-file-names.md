# SPEC-045: Part names instead of file names

- Status: Implemented (step 16, 2026-12-23; checked and approved by the user)
- Owner: (user)
- Related: SPEC-027 (part names, PRT-03, PRT-04, PRT-07, PRT-08, PRT-11), SPEC-006 (details page,
  DET-04), SPEC-014 (GRP-13, group page), SPEC-044 (collapsible sections), SPEC-001 (LIB-14, rule 0)

## Purpose

File names are often long and technical, while part names say what a file is ("left bracket"). When
every part has a name, the file list can show the part names and hide the file names.

## Idea as given by the user (2026-12-19)

- File names are hidden when all parts have names.
- For groups: when all members' files have part names.

## Decisions

- For groups, one member is enough: a member whose files all have part names shows part names; the
  other members show file names (user, 2026-12-23).
- Q-207: only CAD and printable files need a part name (as rule 0) (user, 2026-12-23). Once they all have
  one, every file with a part name shows it, other files too (e.g. a PDF); files without a part name show
  their file names (user, 2026-12-23, after checking step 16).
- Q-208: the file name stays reachable as a tooltip and on the edit page (user, 2026-12-23).
- Q-209: automatic, no setting (user, 2026-12-23).
- Q-210: per member section (user, 2026-12-23).
- Q-211: single-part models stay as they are for now (user, 2026-12-23).
- Q-212: the 3D view uses part names as the list does; the overview's search does not (user, 2026-12-23).
- Q-283: the "Part" column is left out where part names replace file names (user, 2026-12-23).
- Q-284: the group's own files are treated like a member (user, 2026-12-23).

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| PNF-01 | On a model's details page, when every CAD and printable file has a part name (the condition of rule 0, PRT-07), the file list shows the part name in place of the file name for every file that has one, other files included. Files without a part name show their file names (Q-207). The switch is automatic (Q-209). Revised by SPEC-059 SUB-05: file names stay when a part name occurs twice for a file type. | Must |
| PNF-02 | On a group's details page, the condition of PNF-01 applies per member section: a member whose CAD and printable files all have part names shows part names; the other members show file names (Q-210). The group's own files are treated like a member (Q-284). | Must |
| PNF-03 | Where a part name replaces a file name, the file name is shown as a tooltip of the part name (Q-208). The edit page keeps showing the file names next to the part name fields, as today (PRT-01). | Must |
| PNF-04 | Where PNF-01 shows part names, the list leaves out its "Part" column, which would repeat them (Q-283). | Must |
| PNF-05 | When the 3D view (or picture view) shows a file whose row shows its part name, the view's texts use the part name too: the label above the view (with the file name as tooltip), the action "Use … as thumbnail", and the view's status texts (Q-212). | Must |

## Acceptance criteria

- **AC-1** (PNF-01, PNF-03): Given model "Shelf" with `bracket_final2.stl` and `bracket.FCStd` (part
  "bracket"), `shelf.stl` (part "shelf") and `README.md`, then the list shows "bracket" twice (format STL
  and FreeCAD), "shelf", and `README.md` by its file name; pointing at the first "bracket" shows
  `bracket_final2.stl`. (Two STL files, so the model is not single-part, PRT-11.)
- **AC-7** (PNF-01, Q-207): Given AC-1 and `manual.pdf` with the part name "manual", then the list shows
  "manual" in place of `manual.pdf`; given AC-2, it shows `manual.pdf` again.
- **AC-2** (PNF-01): Given `hook.stl` without a part name added to "Shelf", then all files show their
  file names again.
- **AC-3** (PNF-02): Given group "Gear Kit" with member "Core" fully part-named and member "Gear Set" not,
  then "Core" shows part names and "Gear Set" shows file names.
- **AC-4** (PNF-04): Given AC-1, then the list has no "Part" column; given AC-2, it has one again.
- **AC-5** (PNF-05): Given AC-1, when the user previews `bracket_final2.stl`, then the label above the
  view reads "bracket" with the tooltip `bracket_final2.stl`, and the action reads "Use bracket as
  thumbnail"; the file's own actions keep the file name ("Open bracket_final2.stl").
- **AC-6** (PNF-02, Q-284): Given group "Gear Kit" whose own files `frame.stl` and `kit.FCStd` have the
  part name "frame" and `lid.stl` the part name "lid", then the group's own files show "frame" twice and
  "lid".

## Considerations

- **Relation to rule 0 (PRT-07, PRT-08):** "every CAD and printable file has a part name" is already the
  condition for rule 0 of LIB-14 and is shown while editing. The same condition is used here, so "all
  parts have names" has one meaning.
- **Several files per part (PRT-04):** a CAD and a printable file may share a part name; the rows then
  differ only by format, which the list already shows.
- **Single-part models (PRT-11):** they have no part names, so the condition is never met for them
  (Q-211: left as they are).
- **Group pages:** the member sections show no part column today (GRP-13); PNF-02 adds part names there
  only for fully part-named members.
- **Tooltip and accessibility:** a tooltip is shown on pointing with the mouse. The file's actions keep
  their labels with the file name ("Open bracket_final2.stl", "Preview …"), so keyboard and screen reader
  users still reach the file name.
- **Grouping by part (PRT-03):** grouped by part, the heading rows already name the parts; the rows below
  then show the part name as well. Accepted for simplicity.

## Out of scope

- The overview's search: it finds neither file names nor part names today, and stays so (Q-212).
- Single-part models (Q-211).
- A setting to switch part names off (Q-209).

## Open questions

- None (Q-207 to Q-212, Q-283 and Q-284 answered; see Decisions).
