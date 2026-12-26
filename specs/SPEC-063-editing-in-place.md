# SPEC-063: Editing in place on the details page

- Status: Approved (user, 2026-12-26); roadmap step 25; 25a (INE-01 to INE-07, INE-12 to INE-15) done 2026-12-26, checked by the user; 25b (INE-08, INE-16) done 2026-12-26, checked by the user; 25c (INE-09 to INE-11) done 2026-12-26, checked by the user; INE-16 checked with it; 25d (INE-17 to INE-30) built 2026-12-26, check by the user open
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
| INE-10 | "Edit files" is opened with a pen icon at the heading "Files"; the links to the edit page in the text below the files lead there. It is always shown, since files are added there too (INE-26; before, only with files or orphaned part names). The pen icon at the title is removed (Q-377, Q-379). | Must |
| INE-11 | "Delete model" and "Delete group" are a trash icon, the last one at the title, red under the pointer, with these words as tooltip and accessible name. It opens the question of today as a dialog; "Cancel" leads back to the details page (Q-378). | Must |
| INE-12 | A model or group without a description shows "Add description" on hover or focus (Q-380). | Must |
| INE-13 | Without JavaScript the values are plain text and links; editing them needs JavaScript (Q-381). | Must |
| INE-17 | "Edit files" opens as a dialog over the details page (SPEC-061). "Tidy file names" and "Move own model files into member folders" show their preview in the same dialog in place of the files; there "Cancel" and Esc lead back to the files, the main button carries it out and closes the dialog. No second dialog appears on top (Q-386). | Must |
| INE-18 | Deleting a file asks in the row of the file: "Delete <file> for good? It cannot be restored.", with "Cancel" (focused, also Esc) and "Delete". Afterwards "Edit files" stays open and shows the remaining files (Q-386). | Must |
| INE-19 | With changed part names, the first Esc in the dialog only says "Part names were changed. Press Esc again to discard them." at the buttons; "Cancel" discards at once. Tidying, moving and deleting say "Save or cancel your changes first." in the same place (Q-387; exception to DLG-05). A refused saving keeps the typed names and counts as changed. | Must |
| INE-20 | The pen icon at the title is always shown, in the color and size of the icons next to it, and blue with the title (Q-388; replaces the hover of INE-04 for the title). | Must |
| INE-21 | The description of a model stands where that of a group does: on the left next to the 3D view, below the fields (Q-389). | Must |
| INE-22 | The directory is the last entry of "More information". The sentences about adding and deleting files below the file list are dropped. Folder names have the size of the text around them there, in the dialogs for deleting and grouping and on the split page (Q-390). | Must |
| INE-23 | On the page of a group, the headings of the members' file tables are shown once, above the first member; for screen readers every table keeps its own (Q-394). | Must |
| INE-24 | On the overview's cards, "Group · 3 members" is a chip as wide as its text (Q-391). The dialog for grouping and the Keywords page have the usual distances (Q-392). | Must |
| INE-25 | On the Keywords page a click on a keyword opens a panel "Rename", with the keys and rules of INE-05; it says that the name of another keyword merges the two. The column with the fields is gone. The number of models is the link to the overview filtered by the keyword (Q-393; SPEC-007 KEY-05 to KEY-07). | Must |
| INE-26 | Files are added in "Edit files", with the button "Add files" next to "Tidy file names"; the icon at the heading "Files" is gone, for models and groups. The pen icon there has the size and color of the one at the title (user, 2026-12-26). The chosen files are added at once and the dialog stays open with the new list; a refusal is shown in it. With changed part names, "Add files" says "Save or cancel your changes first." (user, 2026-12-26; FIL-05, DET-11, GRP-16). | Must |
| INE-27 | However long a file name or part name is, it wraps in "Edit files" and in its previews: every button and field stays inside the dialog, which never scrolls sideways (user, 2026-12-26). | Must |
| INE-28 | "More information" is the last thing on a details page: below the files, for a group below its members (user, 2026-12-26; replaces its place in INE-21). Its text is a little smaller than that of the files above it (user, 2026-12-26). | Must |
| INE-29 | The icon "Add folder to this group" is removed from the page of a group. "Add model to this group" stays; its link "Add folder" still imports a folder into the group (user, 2026-12-26; MEM-05, DLG-37). | Must |
| INE-30 | On the Keywords page, a pen icon appears behind the keyword while the pointer is on its row or it has the focus, as at the labels (INE-04). The table is only as wide as its content needs, with less space between the rows (user, 2026-12-26). | Must |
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

- **AC-15** (INE-17): Given a group with own model files, "Edit files" and then "Move own model files into member folders"
  show one dialog all the time; "Cancel" leads back to the files, "Move files" closes it and the page shows the new members.
- **AC-16** (INE-18): Given "Edit files" of a model with two files, the trash icon asks in the row; "Cancel" changes nothing,
  "Delete" removes the file and the dialog shows the other one.
- **AC-17** (INE-19): Given a typed part name, the first Esc keeps the dialog and says so, the second closes it; nothing is saved.
- **AC-18** (INE-25): Given the keyword "gift", when the user clicks it, types "present" and presses Enter, then all models
  with "gift" have "present".
- **AC-19** (INE-26): Given "Edit files" of a model, when the user adds `lid.stl`, then the dialog stays open and lists it; after
  closing it the page lists it, too. This also works for a model without files.
- **AC-20** (INE-27): Given a file name of 200 characters without spaces, the dialog has no horizontal scroll bar and its trash
  icon, the field for the part name and the buttons of the question for deleting are inside it.
- **AC-21** (INE-28): "More information" stands below the files of a model and below the members of a group; after editing the
  creator in place it shows the new time of the change.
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
  INE-17 to INE-25, from the review of all pages (Q-386 to Q-394, approved by the user 2026-12-26);
  INE-26 to INE-30 from the check by the user (2026-12-26).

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

None. Q-386 to Q-394 are answered (user, 2026-12-26): INE-17 to INE-25.
Q-376 to Q-382 are answered (user, 2026-12-26); see `specs/open-questions.md`.
