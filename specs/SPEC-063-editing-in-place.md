# SPEC-063: Editing in place on the details page

- Status: Draft
- Owner: (user)
- Related: SPEC-006 (DET-02, DET-05, DET-05a, DET-05b, DET-13), SPEC-001 (LIB-14, LIB-14a, D-1), SPEC-002 (MOD-02, MOD-09),
  SPEC-014 (GRP-13, GRP-16), SPEC-027 (part names), SPEC-029 (D-2, deleting), SPEC-031 (own creations),
  SPEC-036 (licenses), SPEC-048 (DEP-14 to DEP-16), SPEC-051 (KWO-08), SPEC-061 (dialogs and keys), SPEC-062

## Purpose

Category and keywords are changed with a click where they are shown; for every other field the user opens a page with all
fields. The remaining fields become editable in place as well, so that the edit page only deals with files and part names
(user, 2026-12-26).

## User story

As a user, I want to correct a single detail where I see it, so that I do not have to open a form for it.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| INE-01 | On the details page of a model, creator, license, source links and description are edited in place; on that of a group, the description. | Must |
| INE-02 | The label in front of a field ("Creator", "License", "Source links", the heading "Description") is a button that opens the field for editing, with the accessible name "Edit <field> of <title>" (user, 2026-12-26). | Must |
| INE-03 | A click on the value does the same, unless it is a link: license and source links still open their page (DET-06, DET-15). "not set" opens the field. | Must |
| INE-04 | What a click will edit is highlighted under the pointer or with the focus, in blue as the keywords are. | Must |
| INE-05 | Editing happens in a panel at the field, with "Save" and "Cancel", closed with Esc and saved with Cmd+Enter or Ctrl+Enter; Enter saves in fields of one line (Q-376). | Must |
| INE-06 | The fields offer what the edit page offers today: suggestions for creator (with "own creation") and license, one source link per line, line breaks in the description. The rules are unchanged; a wrong source link is named in the panel and nothing is saved (DET-05b). | Must |
| INE-07 | Only the edited field is saved. If the model was changed elsewhere meanwhile, nothing is saved, the panel says so and keeps the typed text (MOD-09). | Must |
| INE-08 | The name of a model or group is edited by clicking the title. If a new name changes the name of the folder or of a file, the preview of old and new names is shown in a dialog before anything is renamed, with warnings and conflicts as today; "Rename and save" carries it out, "Cancel" leads back to the typed name (LIB-14a, SPEC-001 D-1). An empty name is refused (MOD-02). | Must |
| INE-09 | The edit page loses the fields for title, keywords, creator, license, source links and description. It keeps part names, orphaned part names, tidying and deleting files, and for a group its member folders, and is called "Edit files" (Q-377). | Must |
| INE-10 | "Edit files" is opened with a pen icon at the heading "Files", next to "Add files"; the links to the edit page in the text below the files lead there. The pen icon at the title is removed (Q-377, Q-379). | Must |
| INE-11 | "Delete model" and "Delete group" are reached from the title, with the question of today (Q-378). | Must |
| INE-12 | A model or group without a description shows "Add description" on hover or focus (Q-380). | Must |

## Acceptance criteria

- **AC-1** (INE-02, INE-05, INE-07): Given model "Hook" without a creator, when the user clicks "Creator", types "Maker Max"
  and presses Enter, then the page shows "Maker Max" and nothing else in the record but the time of the change differs.
- **AC-2** (INE-03): Given "Hook" with the license "CC BY 4.0", a click on "CC BY 4.0" opens the license text, a click on
  "License" opens the field.
- **AC-3** (INE-06): Given the source links panel, when `ftp://example.org/x` is saved, then nothing is saved and the panel
  names the entry.
- **AC-4** (INE-07): Given an open panel and a record changed by hand meanwhile, saving changes nothing, says so and keeps
  the typed text.
- **AC-5** (INE-08): Given "Hook" with `Hook.stl`, when the title is changed to "Wall hook", then a dialog shows the old and
  new names; "Cancel" changes nothing, "Rename and save" renames folder and file, and the page keeps its address.
- **AC-6** (INE-08): Given a conflict of file names, the dialog names it and offers no "Rename and save".
- **AC-7** (INE-01, INE-08): Name and description of a group are edited in the same way; its members keep their names.
- **AC-8** (INE-09, INE-10): The page "Edit files" has part names and files, but none of the other fields; the pen icon at
  "Files" opens it.
- **AC-9** (INE-05, Q-376): Given typed text in the description panel, a click outside does not close it.
- **AC-10** (INE-11): The trash icon at the title asks before deleting; "Cancel" leads back to the details page.

## Build steps (proposed)

- **25a:** creator, license, source links, description (INE-01 to INE-07, INE-12).
- **25b:** the name with its preview dialog (INE-08).
- **25c:** the rest of the edit page, the pen icon at "Files", deleting (INE-09 to INE-11). Until then the edit page stays
  complete.

## Out of scope

- Editing these fields on the overview's cards.
- Part names, renaming and deleting files directly in the file table (Q-377).

## Open questions

- Q-376: Saving: a small panel with "Save" and "Cancel" as for the category, or saving as soon as the field is left? Proposal: The panel: the same keys and buttons everywhere, and nothing is saved by accident. A click outside closes it only if nothing was changed, so that no typed text is lost.
- Q-377: The rest of the edit page: a page of its own, or everything in the file table of the details page? Proposal: A page "Edit files" for now, opened with a pen icon at the heading "Files", next to "Add files". It keeps what works; doing it in the table can follow later.
- Q-378: Where does "Delete model" / "Delete group" go? It concerns the whole model, not its files. Proposal: A trash icon as the last one at the title, red under the pointer; the existing question comes before anything is deleted.
- Q-379: The pen icon at the title? Proposal: It goes; the title itself is clicked, like every other field. "Add to a group", "Split into models" and the trash icon stay there.
- Q-380: The description of a model without one? Proposal: "Add description" on hover, as for category and keywords, at the place where the description will be. The heading "Description" is clickable, like the labels.
- Q-381: Without JavaScript, these fields could no longer be edited, since the edit page loses them. Accept that? Proposal: Yes: the 3D view, the dialogs and adding files need it as well. Values and links stay readable.
