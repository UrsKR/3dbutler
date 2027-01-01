# SPEC-082: Editing files in the file table

- Status: Approved (user, 2027-01-01), built in 1.6.1, to be checked by the user; roadmap step 34
- Owner: (user)
- Related to: area "Editing in place" (INE-05, INE-07, INE-33, INE-34)
- Related: areas "Details pages and editing" (DET-11, DET-13, INE-09, INE-17 to INE-19, INE-26, INE-27), "File and part names" (PRT-01,
  PRT-08, PRT-09, PRT-11, PNF-01 to PNF-04, TDY-01 to TDY-05), "Groups" (GRP-16, GRP-32), "Library, records and deleting" (TRS-01)

## Purpose

Title, creator, category and keywords are changed where they are shown. Only the files still have a dialog of their own, "Edit files", which lists the
same files a second time. Part names, adding and deleting move into the table of the details page, and the dialog is no longer needed.

## User story

As a maker, I want to name, add and delete the files of a model right where I see them, so that I don't have to find a file again in a dialog.

## Requirements

### Part names

All part names of a model are edited together, since usually all files have one or none (user, 2027-01-01). The table itself becomes the form. Keys, saving and
refusing are the same as in the panels of the area "Editing in place".

| ID | Requirement | Priority |
|----|-------------|----------|
| FED-01 | The heading of the files has the pen icon "Edit part names". It is left out if there are no files or if the model is single-part (PRT-11). The same applies to the own files of a group. | Must |
| FED-02 | It turns the column "Part" into fields, one per file, with the present part names. The focus is in the first one, and Tab leads from field to field. If the column was not shown, it appears. The names are always file names then, with the sub-folder; the order of the files stays. Collapsed sections are expanded meanwhile. | Must |
| FED-03 | Meanwhile, the rows have no icons, and the heading of the files has no icons and no choice of the grouping. | Must |
| FED-04 | Below the table are "Save" and "Cancel", which stay visible while scrolling. Next to them is what PRT-08 says. INE-05 and INE-33 hold: Cmd+Enter or Ctrl+Enter saves, and so does Enter, as in every field of one line; Esc and "Cancel" leave without saving; after a change, a click on something else on the page is refused with "Save or cancel your changes first.". | Must |
| FED-05 | Part names that are not possible (PRT-09) are marked while typing, with the reason below the field. Saving is then refused as a whole. | Must |
| FED-06 | After saving, the table shows the new state by PNF-01 to PNF-04. The rest of the page is not loaded again (INE-07). The pen icon has the focus. | Must |

### Deleting

| ID | Requirement | Priority |
|----|-------------|----------|
| FED-07 | The row of a file has the icon "Delete <file>". It is shown while the pointer is on the row or something in the row has the focus, and is red under the pointer. Its room is always kept, so that nothing moves. | Must |
| FED-08 | The question of TRS-01 is a dialog, as for "Tidy name" in the same row (TDY-05), with the focus on "Cancel". Esc cancels. Its button "Delete" is red, as in every question before deleting. (user, 2027-01-01) | Must |
| FED-09 | After deleting, the table shows the remaining files. If the deleted file was in the 3D view, the view shows the thumbnail file again. | Must |

### The icons in a row

| ID | Requirement | Priority |
|----|-------------|----------|
| FED-14 | The icons at the end of a row are, from left to right: "Delete", "Unpack", "Tidy name", "Preview", "Open". Each has the same place in every row of the page, also if others are missing; this holds for the files of members and for those in ZIP archives, too. If nothing on the page can be unpacked, there is no place for "Unpack". (user, 2027-01-01) | Must |
| FED-15 | The file of the thumbnail has no sign of its own any more. Instead, its "Preview" has the icon of the thumbnail, and its name says so: "Preview <file> (current thumbnail)", for a group "(group thumbnail)". Otherwise it is like every other "Preview", also blue while the file is in the view. Every file that is the thumbnail has it, also a CAD file with a stored picture. (user, 2027-01-01) | Must |

### The heading of the files

| ID | Requirement | Priority |
|----|-------------|----------|
| FED-10 | The heading of the files has the icons "Add files" and, if they are offered as today, "Tidy file names" (TDY-01) and, for a group, "Move own model files into member folders" (GRP-32). They are next to the pen icon. | Must |
| FED-11 | "Add files" opens the file dialog of the system. The chosen files are added at once and appear in the table. Files that are left out (FIL-05a) are named above the table. | Must |
| FED-12 | Tidying and moving show the old and new names in a dialog, as today. "Cancel" and Esc lead back to the page. | Must |
| FED-13 | The dialog "Edit files" no longer exists. | Must |

What stays the same: which part names are possible, how files are named, what deleting does to part name and thumbnail, and that a single-part model
neither shows nor asks for part names.

## Acceptance criteria

- **AC-1** (FED-01, FED-02, FED-06): Given "Pen Tray" with `left.stl` and `right.stl` without part names, when the pen icon is clicked and the user types "left", Tab, "right",
  Enter, then both are saved, and the table shows "left" and "right" in place of the file names. When the pen icon is clicked again, then the table shows `left.stl` and
  `right.stl` with their part names in fields.
- **AC-2** (FED-01): Given a model with `clip.stl` and `clip.3mf`, then there is no pen icon at the files.
- **AC-3** (FED-02, FED-03): Given "Other files" is collapsed, when the part names are edited, then its files have fields, too, and no row has an icon. After "Cancel", it is
  collapsed again, and the icons are back.
- **AC-4** (FED-04, FED-05): Given `left.stl` with the part name "left", when "Left" is typed for `old.stl`, then both fields are marked with the reason, and saving changes
  nothing. Given "left" and "right", when the two are swapped, then they are saved.
- **AC-5** (FED-04, FED-06): Given `b.stl` is in the 3D view, when a part name is saved, then `b.stl` is still in the view. Given a changed part name, when "Add to a
  group" at the title is clicked, then nothing else happens than the message. After Esc, nothing is changed.
- **AC-6** (FED-07, FED-08): Given two files, when the trash icon of one is chosen, then a dialog asks and names the file. "Cancel" and Esc change nothing; after "Delete", the
  table shows the other file.
- **AC-7** (FED-09): Given `b.stl` is in the 3D view, when it is deleted, then the view shows the thumbnail file. Given it was the only file, then the page says "No files."
- **AC-8** (FED-10, FED-11): Given a model without files, when `lid.stl` and `.DS_Store` are added at the heading, then the table shows `lid.stl`, and `.DS_Store` is named as left out.
- **AC-9** (FED-10, FED-12): Given a model whose names can be tidied, when "Tidy file names" is chosen at the heading and cancelled, then the page is as before.
- **AC-10** (FED-02, FED-10): Given a group with the own files `frame.stl` and `lid.stl`, then part names, deleting and adding work as for a model. The files of its members have
  neither fields nor a trash icon.
- **AC-11** (FED-01, FED-07): Given JavaScript is off, then the table shows files and part names, and "Open" works.
- **AC-12** (FED-14): Given files with and without "Tidy name" and "Preview", then each icon is exactly below the same icon of the other rows, in the order of FED-14. Given no file can be unpacked, then "Delete" is directly left of the place of "Tidy name".
- **AC-13** (FED-15): Given `a.stl` is the thumbnail and `b.stl` is in the view, then only the icon of `a.stl` is that of the thumbnail, and only that of `b.stl` is blue. After a click on
  the icon of `a.stl`, it is blue, and the view shows `a.stl`. Given only `lid.FCStd` with a stored picture, then it has the icon, too.

## Decisions

- **Fields in the table, not a panel per file** (Q-559, user, 2027-01-01). A panel holds one value; part names are usually given to all files at once. It would also cover the names of
  the files that come next, and two part names could not be swapped.
- **This replaces the decision "Files are changed in 'Edit files'"** of the area "Details pages and editing". Its reason was that nothing should be deleted by accident while
  looking at a model. That is still ensured by the question, and the icon only appears in the row under the pointer (Q-558).
- **Without JavaScript, files can no longer be added or deleted.** "Edit files" allows that today; all other editing in place needs JavaScript already.
- **Deleting asks in a dialog** (user, 2027-01-01), like tidying; the first version asked in the row. That came from "Edit files", which was a dialog itself and
  could have no second one on top (INE-17).
- **Rare icons first, regular ones last** (user, 2027-01-01): "Preview" and "Open" stay at the right edge, and what is missing in a row leaves no gap there.
- **The thumbnail is shown by the icon of "Preview"** (user, 2027-01-01), not by a sign in a column of its own, which was empty in all rows but one.

## Technical notes

- What changes in the areas when this is built: INE-09, INE-17, INE-18, INE-19, INE-26, INE-27, DET-11, DET-13 and SUB-02 (details); PRT-01, PRT-08, PNF-03, PNF-04 and TDY-01
  (names); PRV-11 and PRV-15 (previews); GRP-16 and GRP-32 (groups); DLG-01, DLG-05 and the texts of "How this page works" (guidance); AC-ADD-61 (adding).
- Icons of Lucide: `file-plus` for "Add files", `folder-input` for "Move own model files into member folders". "Tidy file names" has the `broom` of "Tidy name".

## Out of scope

- Dropping files on the page or the window (ADD-30, deferred).
- Part names from file names by a pattern (deferred).
- Deleting several files at once.
- Editing the files of members on the page of their group (Q-561).
- Giving a file a freely typed name (Q-562): it follows from title and part name, and tidying would replace any other.

## Open questions

None. Q-557 to Q-559, Q-561 and Q-562 were answered by the user (2027-01-01), Q-560 was withdrawn; see `specs/open-questions.md`.
