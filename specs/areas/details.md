# Details pages and editing

- Status: Implemented (approved by the user 2026-12-26; the corrections of Q-449 to Q-456 are in version 1.4.7)
- Replaces: SPEC-006, SPEC-036, SPEC-044, SPEC-063, and parts of SPEC-002, SPEC-018, SPEC-029, SPEC-031, SPEC-046, SPEC-059
  and SPEC-062; SPEC-082
- Based on: editing in place (`editing-in-place.md`)
- Related: library, records and deleting (MOD-02, MOD-09, TRS-01, TRS-02); file and part names (LIB-14a, PRT-03, PNF-01,
  TDY-01); file types (FIL-04, FIL-05, FIL-09, FIL-10, GCO-02); categories (TRL-01, TRL-05); keywords (KWO-01); groups
  (GRP-13, MEM-05, MEM-08); sorting out folders (SPL-01); previews and thumbnails; dialogs, appearance, guidance

## Purpose

Every model and every group has a page that shows everything 3D Butler knows about it. There the user changes its details,
looks at its files and opens them, e.g. in the slicer. A license is linked to its text, so that the user can check what is
allowed with a model.

## Terms

- **Details page:** the page of a model or of a group. Unless said otherwise, a requirement holds for both.
- **Section:** the files of one type or of one part in the file list of a model, or a member with its files on the page of a
  group.
- **Own creation:** a model that the user has designed.

## Requirements

### The page

| ID | Requirement | Priority |
|----|-------------|----------|
| DET-01 | Every model and every group has a details page. Its address contains the ID, so it stays the same when title, category or group change. | Must |
| INE-21 | At the top are the title with its icons, category and keywords, the fields and the description, and next to them the 3D view. Below are the files, for a group then its members, then the print details (GCO-02), and last "More information". | Must |
| DET-02 | The page of a model shows creator, license and source links. An empty field says "not set". | Must |
| DET-10 | The description is shown as plain text with its line breaks. | Must |
| DET-06 | A source link opens in a new tab of the browser. Only complete `http` and `https` addresses become links; anything else that is in a record is shown as text, and the page works all the same. | Must |
| DET-02a | "More information" holds what is rarely needed: the thumbnail file, or "automatic", the times when the model was added and last changed, the ID and the folder. It is closed whenever the page is opened. All times on the page are local times. | Should |
| DET-17 | However long a title, a name or another text is, it wraps. The page never scrolls sideways. | Must |

### The files

| ID | Requirement | Priority |
|----|-------------|----------|
| DET-04 | The files of a model are in one table with the sections "CAD files", "Printable files", "Images" and "Other files", each with the number of its files. Empty sections are left out. Grouping by part instead: PRT-03. | Must |
| SUB-02 | A file in a sub-folder is in the section of its type like any other. While its part name is still that of the sub-folder (SUB-03), its name is shown without the sub-folder, otherwise with it. The tooltip and the fields for part names (FED-02) show both. | Must |
| INE-23 | On the page of a group, the headings of the table are shown once, above the first member. For screen readers, every table has its own. | Must |
| DET-11 | The heading of the files has the icons for changing them (FED-01, FED-10), and at its right end "Show folder in file manager". The row of a file has "Open". | Must |
| FED-14 | The icons at the end of a row are, from left to right: "Delete", "Unpack", "Tidy name", "Preview", "Open". Each has the same place in every row of the page, also if others are missing; this holds for the files of members and for those in ZIP archives, too. If nothing on the page can be unpacked, there is no place for "Unpack". | Must |
| COL-01 | Every section can be collapsed and expanded with mouse and keyboard. Collapsed, it still shows its name and the number of its files. The title of a member stays a link to its page. | Must |
| COL-05 | At first, all sections are expanded. What the user collapses stays so, for each model, each group and each way of grouping, also after a restart. It is remembered in the browser, not in the library. | Should |
| COL-06 | Without JavaScript, members can be collapsed, too; the sections of a model are then always expanded. | Should |
| DET-18 | Choosing a thumbnail and changing the grouping keep everything else on the page: the grouping and the file in the 3D view. | Should |

### Editing the details

Clicking, keys, saving and refusing are the same as everywhere: area "Editing in place".

| ID | Requirement | Priority |
|----|-------------|----------|
| DET-05 | On the page of a model, title, creator, license, source links and description are edited in place; on that of a group, title and description. Spaces at the start and end are left out; for title and creator, MOD-02 says more. | Must |
| INE-02 | A field is opened by its label only. A click on the value does nothing, or opens the link. A pen icon appears next to the label while the pointer is on the row or the label has the focus. What has no label is clicked itself: title, category and keywords. The labels of creator, license and source links are equally wide, also when they are highlighted. | Must |
| INE-20 | At the title, the pen icon is always shown. | Must |
| INE-06 | While typing, "Own creation" is suggested for the creator, and the licenses below for the license. Any other text is possible. | Should |
| DET-05b | Source links are entered one per line. Empty lines are left out, and a link given twice is kept once. If one is no complete `http` or `https` address, nothing is saved and the message names it. | Must |
| INE-08 | If a new title renames folder or files, the old and new names (LIB-14a) are shown in a dialog. "Rename and save" carries it out; "Cancel" leads back to the panel with the typed title. If it cannot be done, the dialog says why and does not offer "Rename and save". | Must |
| INE-16 | Wherever old and new names are shown, the list of files says how many are renamed and how many are not, and can be collapsed. A long list scrolls in itself, so that folder, warnings and buttons stay visible. | Must |
| DET-13 | If the user leaves the page with changes that are not saved, in a panel or in the fields for part names, the browser asks first. | Should |

### Changing the files

Part names, adding and deleting are in the file table itself. All part names of a model are edited together, since usually all
files have one or none.

| ID | Requirement | Priority |
|----|-------------|----------|
| FED-01 | The heading of the files has the pen icon "Edit part names". It is left out if there are no files or if the model is single-part (PRT-11). The same applies to the own files of a group. | Must |
| FED-02 | It turns the column "Part" into fields, one per file, with the present part names. The focus is in the first one, and Tab leads from field to field. If the column was not shown, it appears. The names are always file names then, with the sub-folder; the order of the files stays. Collapsed sections are expanded meanwhile. | Must |
| FED-03 | Meanwhile, the rows have no icons, and the heading of the files has no icons and no choice of the grouping. | Must |
| FED-04 | Below the table are "Save" and "Cancel", which stay visible while scrolling. Next to them is what PRT-08 says. INE-05 and INE-33 hold: Cmd+Enter or Ctrl+Enter saves, and so does Enter, as in every field of one line; Esc and "Cancel" leave without saving; after a change, a click on something else on the page is refused with "Save or cancel your changes first.". | Must |
| FED-05 | Part names that are not possible (PRT-09) are marked while typing, with the reason below the field. Saving is then refused as a whole. | Must |
| FED-06 | After saving, the table shows the new state by PNF-01 to PNF-04. The rest of the page is not loaded again (INE-07). The pen icon has the focus. | Must |
| FED-07 | The row of a file has the icon "Delete <file>". It is shown while the pointer is on the row or something in the row has the focus, and is red under the pointer. Its room is always kept, so that nothing moves. | Must |
| FED-08 | The question of TRS-01 is a dialog, as for "Tidy name" in the same row (TDY-05), with the focus on "Cancel". Esc cancels. Its button "Delete" is red, as in every question before deleting. | Must |
| FED-09 | After deleting, the table shows the remaining files. If the deleted file was in the 3D view, the view shows the thumbnail file again. | Must |
| FED-10 | Next to the pen icon, the heading of the files has the icons "Add files" and, if they are offered, "Tidy file names" (TDY-01) and, for a group, "Move own model files into member folders" (GRP-32). | Must |
| FED-11 | "Add files" opens the file dialog of the system. The chosen files are added at once and appear in the table. Files that are left out (FIL-05a) are named above the table. | Must |
| FED-12 | Tidying and moving show the old and new names in a dialog. "Cancel" and Esc lead back to the page. | Must |

### Icons at the title

| ID | Requirement | Priority |
|----|-------------|----------|
| TRL-07 | Behind the title of a model are the icons "Add to a group" or "Change group" (MEM-08), "Split into models" (SPL-01) and "Delete model", behind that of a group "Delete group". Each has its name as tooltip and for screen readers. | Must |
| INE-11 | Deleting comes last and is red under the pointer. The question before it (TRS-02) is a dialog; "Cancel" leads back to the page. | Must |

### Licenses

| ID | Requirement | Priority |
|----|-------------|----------|
| LCS-01 | The license is any text and is shown as entered. If it is one of the licenses below, it is a link to its text. The link is not stored. Recognizing a license needs no internet access. | Must |
| LCS-05 | A license is recognized by its short or its long name, ignoring case, spaces and hyphens. | Must |
| LCS-07 | If a Creative Commons license has no version, the link leads to the current one, with the note "Version not stated; the link shows the current version.". | Must |
| LCS-08 | The Standard Digital File License is different at every foundry. Instead of a link, it has the note "Terms set by the foundry; see the model's source page.". | Must |
| LCS-10 | A recognized license has a button, which is a link like its name: the official one of Creative Commons, for the Standard Digital File License one of 3D Butler in the same style, or the logo of the MakerWorld Exclusive License (LCS-15). | Should |
| LCS-12 | The button of the Standard Digital File License shows the initial of the foundry: the first letter or digit in the host of the first source link, without "www.". The circle is empty if there is no source link or if this is none of A to Z and 0 to 9. | Should |
| LCS-14 | The button is to the right of creator and license, behind the longer of the two, and makes no row higher. A note is below it. For screen readers and keyboard, only the name is a link. | Should |
| LCS-15 | The MakerWorld Exclusive License has its logo as button, redrawn for 3D Butler. Instead of a link, it has the note "Terms set by MakerWorld; see the model's source page.". | Should |

| Suggested | Also recognized | Link |
|-----------|-----------------|------|
| CC BY 4.0 | Creative Commons - Attribution | `https://creativecommons.org/licenses/by/4.0/` |
| CC BY-SA 4.0 | Creative Commons - Attribution - Share Alike | the same with `by-sa` |
| CC BY-NC 4.0 | Creative Commons - Attribution - Non-Commercial | the same with `by-nc` |
| CC BY-NC-SA 4.0 | Creative Commons - Attribution - Non-Commercial - Share Alike | the same with `by-nc-sa` |
| CC BY-ND 4.0 | Creative Commons - Attribution - No Derivatives | the same with `by-nd` |
| CC BY-NC-ND 4.0 | Creative Commons - Attribution - Non-Commercial - No Derivatives | the same with `by-nc-nd` |
| CC0 1.0 | CC0 | `https://creativecommons.org/publicdomain/zero/1.0/` |
| Public Domain | | none |
| Standard Digital File License | SDFL | none |
| MakerWorld Exclusive License | | none |

The six licenses at the top are recognized with the versions 2.0, 2.5, 3.0 and 4.0, and without version.

### Own creations

| ID | Requirement | Priority |
|----|-------------|----------|
| OWN-01 | A model is an own creation if its creator is "Own creation", ignoring case, spaces and hyphens. There is no other mark, also not in the record, and it is set only in the field for the creator. | Must |
| OWN-03 | The page shows the creator as "Own creation", however it is written in the record, with the hammer of the overview (OWN-05) in front of it. | Must |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-DET-01 | DET-01 | Given the address of the page of "Hook" is stored as a bookmark, when "Hook" is renamed and moved to another category, then the bookmark still opens it. |
| AC-DET-02 | DET-02, DET-02a | Given a model without creator and chosen thumbnail, then its page says "not set" for the creator. "Added", "Changed", "ID" and "Folder" are only visible once "More information" is opened; the thumbnail file is "automatic", as for a group. |
| AC-DET-03 | DET-02a, INE-07 | Given "More information" is open, when creator or keywords are edited, then "Changed" shows the new time without loading the page again. |
| AC-DET-04 | DET-10 | Given the description `Line 1`, `Line 2 <b>x</b>` on two lines, then it is shown on two lines, with `<b>` as text. |
| AC-DET-05 | DET-06, DET-05b | Given the source links `javascript:alert(1)` and `http://[x` in a record, then the page shows both as text. When `http://[x` is entered in the panel, it is refused by name. |
| AC-DET-06 | DET-17 | Given a short title, then it is on one line with its pen icon. Given a title, a description and a keyword of 200 characters without spaces, then the page does not scroll sideways, and all icons at the title are visible. |
| AC-DET-07 | INE-21, INE-23 | Given a group with two members and print details, then the headings of the table are shown once, above the first member, and "More information" is the last thing on the page. |
| AC-DET-08 | DET-04 | Given `lid.FCStd`, `lid.stl`, `lid.3mf`, `photo.jpg` and `info.pdf`, then one table has the sections "CAD files · 1", "Printable files · 2", "Images · 1" and "Other files · 1" in this order. |
| AC-DET-09 | SUB-02 | Given `Base/base.stl` with the part name "Base", then the list shows `base.stl` with the tooltip `Base/base.stl`. When the part name is changed to "foot", while other files have none, it shows `Base/base.stl`. |
| AC-DET-10 | DET-11, FED-10 | Given a model without files, then the heading of the files has "Add files" and "Show folder in file manager". |
| AC-DET-11 | COL-01 | Given a group with "Core" (3 files) and "Gear Set", when "Core" is collapsed, then its files are hidden, "Core" and "3 files" are still shown, and "Gear Set" is unchanged. A click on the title "Core" opens its page. |
| AC-DET-12 | COL-05 | Given "Other files" is collapsed on the page of "Gear Box", when the user opens another page and comes back, then it still is, while all sections of a model opened for the first time are expanded. Grouped by part, the sections of "Gear Box" are expanded. |
| AC-DET-13 | COL-06 | Given JavaScript is off, then all sections of a model are expanded, and the members of a group can be collapsed. |
| AC-DET-14 | DET-18 | Given the files are grouped by part and `b.stl` is in the 3D view, when it is chosen as thumbnail, then the files are still grouped by part. When the grouping is changed to type, then `b.stl` is still in the view. |
| AC-DET-15 | DET-05, INE-02, INE-07 | Given "Hook" without creator, when the user clicks "Creator", types "Maker Max" and presses Enter, then the page shows it, and in the record only creator and time of the change are different. A click on "Maker Max" does nothing. |
| AC-DET-16 | DET-05, MOD-02 | When ` Maker   Max ` is entered as creator, then it is saved as "Maker Max"; the same goes for the title, also that of a new group and of the models when splitting. |
| AC-DET-17 | INE-06 | When "Own" is typed as creator or "CC BY" as license, then "Own creation" or the licenses with these letters are suggested. |
| AC-DET-18 | INE-08 | Given "Hook" with `Hook.stl`, when its title is changed to "Wall hook", then a dialog shows the old and new names. "Cancel" leads back to the panel with "Wall hook"; "Rename and save" renames folder and file. |
| AC-DET-19 | INE-08 | Given the new names are in conflict, then the dialog names the reason and has no "Rename and save". |
| AC-DET-20 | INE-16 | Given a model with 300 files, then the dialog says "300 files to rename", and folder and buttons are visible without scrolling. |
| AC-DET-21 | DET-13 | Given a changed description or part name, when a link of the page is followed or the page is loaded again, then the browser asks first. |
| AC-DET-28 | TRL-07, INE-11, INE-20 | Given a model that is no member, then behind its title are the pen icon and the icons "Add to a group" and "Delete model", with "Split into models" between them if it is offered. "Cancel" in the question for deleting leads back to the page. |
| AC-DET-29 | LCS-01, LCS-05 | Given the license "cc by-nc 3.0", "CC-BY-NC 3.0" or "Creative Commons - Attribution - Non-Commercial 3.0", then it is shown as entered and leads to `https://creativecommons.org/licenses/by-nc/3.0/`. "My own terms" is only text, without button. The record holds only the text. |
| AC-DET-30 | LCS-07, LCS-08 | Given "CC BY-ND", then the link leads to `https://creativecommons.org/licenses/by-nd/`, with the note. Given "SDFL", then there is no link, but its note. "Public Domain" has neither link nor note. |
| AC-DET-31 | LCS-10, LCS-12 | Given "CC BY-SA 4.0", then its Creative Commons button leads to the text of the license; that of "Public Domain" has no link. Given "SDFL" and the first source link `https://www.printables.com/model/1`, then the button has a "P"; with `https://ärzte.example/x` or without source link, its circle is empty. |
| AC-DET-32 | LCS-14 | Given a license with a button, then the row of the license is as high as that of the creator, and a note is below the button. |
| AC-DET-33 | OWN-01, OWN-03 | Given the creators "own creation", "OwnCreation", "Own creations" and "Own creation by Max", then the first two are own creations, and their pages show the hammer and "Own creation". When the creator is replaced by "Maker Max", the hammer is gone. |
| AC-DET-34 | LCS-15 | Given "MakerWorld Exclusive License" or "makerworld exclusive license", then the logo is shown as button without link, with the note. |
| AC-DET-35 | FED-01, FED-02, FED-06 | Given "Pen Tray" with `left.stl` and `right.stl` without part names, when the pen icon is clicked and the user types "left", Tab, "right", Enter, then both are saved, and the table shows "left" and "right" in place of the file names. When the pen icon is clicked again, then the table shows `left.stl` and `right.stl` with their part names in fields. |
| AC-DET-36 | FED-01 | Given a model with `clip.stl` and `clip.3mf`, then there is no pen icon at the files. |
| AC-DET-37 | FED-02, FED-03 | Given "Other files" is collapsed, when the part names are edited, then its files have fields, too, and no row has an icon. After "Cancel", it is collapsed again, and the icons are back. |
| AC-DET-38 | FED-04, FED-05 | Given the part name "left" for `left.stl`, when "Left" is typed for `right.stl`, then both fields are marked with the reason, and saving changes nothing. Given "left" and "right", when the two are swapped, then they are saved. |
| AC-DET-39 | FED-04, FED-06 | Given `b.stl` is in the 3D view, when a part name is saved, then `b.stl` is still in the view. Given a changed part name, when "Add to a group" at the title is clicked, then nothing else happens than the message. After Esc, nothing is changed. |
| AC-DET-40 | FED-07, FED-08 | Given two files, when the trash icon of one is chosen, then a dialog asks and names the file. "Cancel" and Esc change nothing; after "Delete", the table shows the other file. |
| AC-DET-41 | FED-09 | Given `b.stl` is in the 3D view, when it is deleted, then the view shows the thumbnail file. Given it was the only file, then the page says "No files." |
| AC-DET-42 | FED-10, FED-11 | Given a model without files, when `lid.stl` and `.DS_Store` are added at the heading, then the table shows `lid.stl`, and `.DS_Store` is named as left out. |
| AC-DET-43 | FED-10, FED-12 | Given a model whose names can be tidied, when "Tidy file names" is chosen at the heading and cancelled, then the page is as before. |
| AC-DET-44 | FED-02, FED-10, GRP-16 | Given a group with the own files `frame.stl` and `lid.stl`, then part names, deleting and adding work as for a model. The files of its members have neither fields nor a trash icon. |
| AC-DET-45 | FED-01, FED-07 | Given JavaScript is off, then the table shows files and part names, and "Open" works; the icons for part names, adding and deleting are not shown. |
| AC-DET-46 | FED-14 | Given files with and without "Tidy name" and "Preview", then each icon is exactly below the same icon of the other rows, in the order of FED-14. Given no file can be unpacked, then "Delete" is directly left of the place of "Tidy name". |

## Decisions

- **A field is opened by its label,** so that all fields behave alike, whether their value is a link or not.
- **Editing in place needs JavaScript,** also adding and deleting files; without it, the pages can still be read.
- **Files are changed in the file table,** not in a dialog that lists them a second time (Q-557). The question before deleting and
  the icon that only appears in the row under the pointer (Q-558) keep anything from being deleted by accident.
- **Part names are fields in the table, not a panel per file** (Q-559): usually all files get one at once. A panel would cover the
  names of the next files, and two part names could not be swapped.
- **Rare icons first, regular ones last** (user, 2027-01-01): "Preview" and "Open" stay at the right edge, and what is missing in a
  row leaves no gap there.
- **One table for all files of a model,** so that the columns stay in line across the sections.
- **Collapsed sections are remembered in the browser.** The window of 3D Butler and the browser each remember their own.
- **Only common licenses are recognized,** and their terms are not summarized.
- **"Own creation" is a value of the creator,** not a field of its own, so that it can be read without 3D Butler. Whether an
  own creation is published is said with keywords. Importing does not offer the mark.
- **The Creative Commons buttons are part of 3D Butler,** taken from the website of Creative Commons and used only to
  describe the license of a model, as its trademark policy demands. "Public Domain" uses the button of the Public Domain Mark.

## Out of scope

- "Collapse all" and "Expand all" (SPEC-056), and collapsing the own files of a group.
- A description with formatting (SPEC-030).
- Creator, source link, license and description from the files of a download: area "Adding and importing", RDM-01 to RDM-14.
- Editing the files of members on the page of their group (Q-561), and giving a file a freely typed name (Q-562).
- Deleting several files at once.
- The 3D view, choosing the thumbnail and its markers in the file list: area "Previews and thumbnails".
- What all dialogs have in common, and "How this page works": area "Dialogs, appearance, guidance".

## Open questions

None. Q-449 to Q-456 were answered by the user (2026-12-26); see `specs/open-questions.md`.
