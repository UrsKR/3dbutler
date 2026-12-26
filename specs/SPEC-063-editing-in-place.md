# SPEC-063: Editing in place on the details page

- Status: Approved (user, 2026-12-26); roadmap step 25; 25a (INE-01 to INE-07, INE-12 to INE-15) done 2026-12-26, checked by the user; 25b (INE-08, INE-16) done 2026-12-26, checked by the user; 25c (INE-09 to INE-11) done 2026-12-26, checked by the user; INE-16 checked with it; 25d being refined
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
| INE-03 | A field with a label is opened by its label only: a click on the value, on "not set" or on the text of the description does not edit, so that all fields behave alike whether their value is a link or not (user, 2026-12-26; before, values without a link opened the field as well). License and source links open their page (DET-06, DET-15). What has no label is clicked itself: category, keywords and the title (INE-08). | Must |
| INE-04 | What a click will edit is highlighted under the pointer or with the focus, in blue with a gray hairline, as the keywords are (SPEC-062 TRL-09). For a field with a label, only the label is highlighted. A small pen icon appears next to the label while the pointer is anywhere on the row of the field, also over a link, or the label has the focus; nothing moves (user, 2026-12-26). | Must |
| INE-05 | Editing happens in a panel at the field, with "Save" and "Cancel", closed with Esc and saved with Cmd+Enter or Ctrl+Enter; Enter saves in fields of one line. A click outside closes the panel if nothing was changed; otherwise it stays open and says "Save or cancel your changes first.". Leaving the page with a changed text asks first, as on the edit page (DET-13). Only one panel is open at a time (Q-376). | Must |
| INE-06 | The fields offer what the edit page offers today: suggestions for creator (with "own creation") and license, one source link per line, line breaks in the description. The rules are unchanged; a wrong source link is named in the panel and nothing is saved (DET-05b). | Must |
| INE-07 | Only the edited field is saved; then the page shows the new value without being loaded again, so that the 3D view and the scroll position stay, and the focus returns to the label. If the model was changed elsewhere meanwhile, nothing is saved, the panel says so and keeps the typed text (MOD-09). | Must |
| INE-08 | The name of a model or group is edited by clicking the title. If a new name changes the name of the folder or of a file, the preview of old and new names is shown in a dialog before anything is renamed, with warnings and conflicts as today; "Rename and save" carries it out, "Cancel" leads back to the panel with the typed name (LIB-14a, SPEC-001 D-1). An empty name is refused (MOD-02). The accessible name is "Rename <title>". The field is called "Title", as everywhere. A name that changes no folder or file name is saved without a preview. The pen icon of INE-04 appears next to the title while the pointer is over it or it has the focus. | Must |
| INE-16 | The list of files in the preview of a rename can be collapsed; its heading says how many files are renamed and how many stay as they are. It is open at first. A long list scrolls within itself, so that the folder name, warnings and buttons stay in view. This holds wherever the list is shown (renaming, tidying) (user, 2026-12-26). | Must |
| INE-09 | The edit page loses the fields for title, keywords, creator, license, source links and description. It keeps part names, orphaned part names, tidying and deleting files, and for a group its member folders, and is called "Edit files" (Q-377). Saving part names renames no file, as before; renaming has its preview at the title (INE-08) and in "Tidy file names" (SPEC-034). A model with a single part shows its files without a note about renaming (user, 2026-12-26). Where there are no part names to edit, the page has "Close" in place of "Save" and "Cancel". Saving is refused as a whole if the record was changed elsewhere (MOD-09). | Must |
| INE-10 | "Edit files" is opened with a pen icon at the heading "Files", next to "Add files"; the links to the edit page in the text below the files lead there. It is not shown when there is nothing to edit: no files and no orphaned part names. The pen icon at the title is removed (Q-377, Q-379). | Must |
| INE-11 | "Delete model" and "Delete group" are a trash icon, the last one at the title, red under the pointer, with these words as tooltip and accessible name. It opens the question of today as a dialog; "Cancel" leads back to the details page (Q-378). | Must |
| INE-12 | A model or group without a description shows "Add description" on hover or focus (Q-380). | Must |
| INE-13 | Without JavaScript the values are plain text and links; editing them needs JavaScript (Q-381). | Must |
| INE-14 | While the pointer is over a place where a click starts editing in place, it is shown as a pen: the fields and the title here, category and keywords on the details pages and on the overview's cards. Links, icons and buttons keep the hand. Where the pen cannot be shown, the hand appears (Q-382). | Should |
| INE-15 | The settings offer "Force system cursor" on a line of its own below light and dark, off by default. When it is on, the hand of the system is shown in place of the pen everywhere (user, 2026-12-26). | Must |

## Acceptance criteria

- **AC-1** (INE-02, INE-05, INE-07): Given model "Hook" without a creator, when the user clicks "Creator", types "Maker Max"
  and presses Enter, then the page shows "Maker Max" and nothing else in the record but the time of the change differs.
- **AC-2** (INE-03): Given "Hook" with the license "CC BY 4.0", a click on "CC BY 4.0" opens the license text, a click on
  "License" opens the field. Given a creator, a click on its name does nothing.
- **AC-3** (INE-06): Given the source links panel, when `ftp://example.org/x` is saved, then nothing is saved and the panel
  names the entry.
- **AC-4** (INE-07): Given an open panel and a record changed by hand meanwhile, saving changes nothing, says so and keeps
  the typed text.
- **AC-5** (INE-08): Given "Hook" with `Hook.stl`, when the title is changed to "Wall hook", then a dialog shows the old and
  new names; "Cancel" changes nothing, "Rename and save" renames folder and file, and the page keeps its address.
- **AC-6** (INE-08): Given a conflict of file names, the dialog names it and offers no "Rename and save".
- **AC-14** (INE-16): Given a model with 300 files, the preview shows "300 files to rename" and its buttons without scrolling
  the dialog; the list can be scrolled and collapsed, and the rename is carried out.
- **AC-7** (INE-01, INE-08): Name and description of a group are edited in the same way; its members keep their names.
- **AC-8** (INE-09, INE-10): The page "Edit files" has part names and files, but none of the other fields; the pen icon at
  "Files" opens it.
- **AC-9** (INE-05, Q-376): Given typed text in the description panel, a click outside does not close it.
- **AC-10** (INE-11): The trash icon at the title asks before deleting; "Cancel" leads back to the details page.

- **AC-11** (INE-05): Given an open panel with unchanged text, a click outside closes it; a second label opens its own panel
  in its place.
- **AC-12** (INE-14): Given a license that is a link, the pointer is a pen over "License" and a hand over the link; over both, a pen icon is shown
  next to "License".
- **AC-13** (INE-15): Given new settings, "Force system cursor" is off; when it is switched on and saved, the pointer over
  "License" is a hand, also after a restart.

## Build steps

- **25a:** creator, license, source links, description (INE-01 to INE-07, INE-12 to INE-15).
- **25b:** the name with its preview dialog (INE-08) and its collapsible list of files (INE-16).
- **25c:** the rest of the edit page, the pen icon at "Files", deleting (INE-09 to INE-11), the pen icon at the title (INE-04).
- **25d:** review and refinement of the user interface of the whole step, together with the user (user, 2026-12-26).
  To decide there: "Edit files" as a dialog (Q-386).

## Out of scope

- Editing these fields on the overview's cards.
- Part names, renaming and deleting files directly in the file table (Q-377).

## Decisions

- Q-376 to Q-382: as proposed, Q-382 with the setting of INE-15 (user, 2026-12-26); see `specs/open-questions.md`.
- The pointer as a pen (Q-382): browsers have no ready-made one, so it is a small picture of our own, bundled locally, with
  the hand as fallback; dark with a light outline, so that it is visible in both appearances. To verify when building: that
  it is sharp and correctly placed in the own window on macOS, Windows and Linux, and what happens if the user has set a
  larger pointer in the system.

## Open questions

- **Q-386 (for 25d): "Edit files" as a dialog** over the details page, like the other short pages (SPEC-061). To watch
  (user, 2026-12-26: the flow must be clean, above all for "Move own model files into member folders"):
  - "Move own model files into member folders" asks in a small dialog of its own, which would lie on top of the dialog.
    To compare: the question on top, or shown in the same dialog in place of the files, as "Tidy file names" would be.
    "Cancel" leads back to the files; after moving, both are closed and the group's page shows the new members.
  - Deleting a file asks in the same small dialog; the same solution for both. After deleting, "Edit files" stays open.
  - Typed part names: a dialog closes with Esc without asking (DLG-05), while the page warns (DET-13). Tidying, moving and
    deleting must still ask to save first (SPEC-029 D-1, SPEC-034 D-2).
  - The checks while typing part names (edit.js, SPEC-027 D-3, D-4) have to work in the dialog as well.
  - Many files: the list scrolls within the dialog and the buttons stay in view, as in INE-16.

Q-376 to Q-382 are answered (user, 2026-12-26); see `specs/open-questions.md`.
