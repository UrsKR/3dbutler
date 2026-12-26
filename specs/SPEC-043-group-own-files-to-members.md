# SPEC-043: Moving a group's own model files into member folders

- Status: Implemented in version 0.9.2 (sub-step 9c), built 2026-12-19 (OWN-01 to OWN-08, AC-1 to AC-7
  covered by `tests/test_step_9c.py` and `tests/ui/test_ui_9c.py`); reviewed and approved by the user 2026-12-19. Approved by the user 2026-12-19
  (Q-200 to Q-203 answered 2026-12-19)
- Owner: (user)
- Related: SPEC-014 (GRP-09, GRP-13, GRP-14, GRP-16, GRP-24, GRP-26, GRP-27), SPEC-035 (members),
  SPEC-041 (FIX-01, FIX-04, FIX-05, grouping rule reused), SPEC-004 (ADD-06, link files), SPEC-027 (part names)

## Purpose

A group may hold model files of its own, directly in the group folder (case G-3 of SPEC-014). Often these
are a model in their own right that the user would rather see as a member. This spec adds a clean-up that
moves the group's own model files into newly created member folders.

Background (user, 2026-12-19): an imported group (GRP-27) held a SCAD file and a `.webloc` file of its
own beside two members. Groups get no source links of their
own (GRP-09 stays); instead, this clean-up makes the own files a member, which can have links (GRP-20).

## User story

As a collector, I want to turn the loose model files of a group into members with one action, so that every
model in the group has its own page, links, creator and licence.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| OWN-01 | The edit page of a group (GRP-16) offers "Move own model files into member folders" when the group has at least one own model file (a CAD or printable file of FIL-02). | Must |
| OWN-02 | The own model files are grouped as in FIX-01: by name without extension, ignoring case. Each set becomes a new member folder in the group folder, named after that name by LIB-05; on a collision with any existing folder: ` (2)`, ` (3)`, ... Own files that are not model files and have the same name without extension move along. Existing member folders are never changed or merged into. | Must |
| OWN-03 | Link files (`.webloc`, `.url`, `.desktop`, ADD-06) among the group's own files: when exactly one member folder is created, they move into it and are read as its source links; otherwise they stay with the group. Other own files stay with the group. | Must |
| OWN-04 | Each new member gets a sidecar (SPEC-002) with the folder name as title, no keywords, and the part names of its files taken over from the group record (`file_info`, SPEC-027); those entries are removed from the group record. | Must |
| OWN-05 | When the group's chosen thumbnail (GRP-14) is one of the moved files, the group record follows the new path (as GRP-24). | Must |
| OWN-06 | Before anything changes, a confirmation names the members to be created with their files and the files that stay with the group (as FIX-04). Cancelling changes nothing. Since step 25d the confirmation is a preview in the dialog "Edit files" (SPEC-063 INE-17). | Must |
| OWN-07 | If a file cannot be moved, the action stops; the message names what was done and what not, and the group page shows the state on disk (as FIX-05). | Must |
| OWN-08 | A group left with members only and no own files stays a group (GRP-26 removes only groups without members and own files). | Must |

## Acceptance criteria

- **AC-1** (OWN-02, OWN-04): Given the group "Samples" with the own file `FilamentTester.scad` and the
  members "Box" and "Sample Tiles", when the user runs the action and confirms, then
  `Samples/FilamentTester/FilamentTester.scad` exists with a sidecar titled "FilamentTester", and the
  group page lists three members and no own model file.
- **AC-2** (OWN-03): Given the same group with `Filament Samples.webloc` as own file, then the `.webloc` is
  in `Samples/FilamentTester/` and its URL is a source link of the member "FilamentTester".
- **AC-3** (OWN-02): Given the own files `droid7.3mf`, `droid7.stl`, `droid7.txt`, `base.stl` and
  `notes.txt`, then the members `droid7` (with the 3MF, STL and TXT) and `base` are created, and
  `notes.txt` stays with the group.
- **AC-4** (OWN-02): Given an existing member folder `base/`, then the new member folder is `base (2)/` and
  `base/` is unchanged.
- **AC-5** (OWN-05): Given the group's chosen thumbnail `droid7.3mf`, then afterwards it is
  `droid7/droid7.3mf`.
- **AC-6** (OWN-06): Given the confirmation, when the user cancels, then nothing on disk has changed.
- **AC-7** (OWN-01): Given a group without own model files, then the action is not offered.

## Considerations

- **Effect on the user's collection:** none until the user runs the action. The folder that led to this
  spec lies at the second level in the library and so is no group (GRP-11); the action applies to the
  imported copy.

## Out of scope

- Offering the action in "Import folder" (GRP-27) or in the problems list.
- Merging own files into an existing member.
- The reverse: turning a member back into own files.
- Source links on groups (GRP-09 unchanged).

## Open questions

- Q-200: answered: one member per name without extension, as FIX-01 (user, 2026-12-19).
- Q-201: answered: yes (user, 2026-12-19).
- Q-202: answered: yes, no keyword (user, 2026-12-19).
- Q-203: answered: group edit page only (user, 2026-12-19).
