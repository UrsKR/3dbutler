# SPEC-006: Model details page

- Status: Partly implemented (steps 2 and 3; DET-08 withdrawn 2026-12-17 with SPEC-008; DET-15 kept, now SPEC-036, step 6b, Q-136). Earlier: Approved (2026-12-14, scope of build step 2 per docs/roadmap.md). Revised 2026-12-14: split into build steps 2a to 2j (Q-078); DET-03, DET-09 moved to step 3, DET-07 to step 5, DET-08, DET-15 to step 6 (Q-079); DET-06, DET-10, DET-11 reworded (Q-080, Q-081, Q-083).
- Related: SPEC-002, SPEC-003, SPEC-007, SPEC-008, SPEC-009, SPEC-010

## Purpose

One page per model that shows everything 3D Butler knows about it and offers
all actions on it.

## User story

As a maker, I want one page per model where I can see its preview, files,
origin and license, edit its data and open its files, e.g. in the slicer.

## Layout (proposal)

```
+--------------------------------------------------------------+
| < Overview        Cable Clip                     [Edit]      |
+-------------------------------+------------------------------+
|                               | Creator                      |
|   3D preview (SPEC-009)       | License                      |
|   file selector below         | Source link (opens browser)  |
|                               | [Fetch metadata]             |
|                               | Keywords: [desk] [cable] [+] |
+-------------------------------+------------------------------+
| Description (Markdown)                                       |
+--------------------------------------------------------------+
| Files                                                        |
|  CAD        cable-clip.FCStd   120 KB   [Open in FreeCAD]    |
|  Printable  cable-clip.3mf     340 KB   [Preview] [Open]     |
|  Printable  cable-clip.stl     1.2 MB   [Preview] [Open]     |
|  [Add files]  [Show in file manager]                         |
+--------------------------------------------------------------+
```

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| DET-01 | The system shall provide a details page for every model, reachable from the overview and via a stable address based on the model's UUID. | Must |
| DET-02 | The system shall show all fields of the model record (SPEC-002); empty fields are shown as "not set". Timestamps, including file modification dates, are shown in the computer's local time (confirmed by the user 2026-12-14). | Must |
| DET-02a | Fields of little general interest (thumbnail file, added, changed, ID; ID added per Q-105; "metadata fetched" removed 2026-12-17, Q-137) are collapsed under "More information" and shown on demand. The section is closed each time the page opens; its state is not remembered (user, 2026-12-15). | Should |
| DET-03 | The system shall show the preview of a selected file (SPEC-009); initially the model's preview file, otherwise the first 3MF, otherwise the first STL, otherwise the first OBJ, as in PRV-05 (Q-109, user 2026-12-15; OBJ: SPEC-020). Another STL, 3MF or OBJ file is chosen with its "preview" icon in the file list (PRV-11). | Must (step 3, Q-079) |
| DET-04 | The system shall list all files in one table, grouped by category (CAD, printable, other) with a slim group row per category that names it and its number of files; empty groups are left out. Each file shows the information from FIL-04. (Decided by the user 2026-12-14: one list instead of one table per category.) | Must |
| DET-05 | The system shall allow editing title, description, keywords, source link, creator and license (original title dropped 2026-12-15, Q-104), and saving or discarding the changes. Editing happens on a separate edit page, opened with "Edit" on the details page, with "Save" and "Cancel" (decision 2026-12-14). "Edit" is a pen icon directly after the title, with "Edit" as accessible name and tooltip (user, 2026-12-15). Since step 25 (SPEC-063) these fields are edited in place on the details page; the edit page is called "Edit files", has only the files and part names, and is opened with a pen icon at the heading "Files". | Must |
| DET-05b | Source links shall be `http` or `https` addresses, one per line. If any entry is not, nothing is saved and the message names the entries (decision 2026-12-14). | Must |
| DET-06 | The system shall show the source link as a link that opens in a new browser tab (Q-083). Only `http` and `https` addresses become links; any other entry (e.g. a hand-edited `javascript:` address in the sidecar) is shown as plain text (confirmed by the user 2026-12-14). | Must |
| DET-05a | Saving a changed title renames the model directory and files (LIB-14); the user sees a preview of the old and new file names before saving (LIB-14a). | Must |
| DET-07 | ~~The system shall offer "send to slicer" for each printable file and for the model as a whole (SPEC-010).~~ | Withdrawn 2026-12-14 with SPEC-010 |
| DET-08 | ~~The system shall offer "fetch metadata" when a source link is present (SPEC-008).~~ | Withdrawn (2026-12-17, with SPEC-008) |
| DET-09 | The system shall allow choosing which file is used for the model's thumbnail, with "Use as thumbnail" in the 3D view; the choice is saved at once. The file list marks the current thumbnail and offers going back to the automatic choice in its header line (SPEC-009 D-7). The edit page does not offer it (Q-110, Q-111, user 2026-12-15; replaces the edit-page selection of Q-108). | Should (step 3, Q-079) |
| DET-10 | The system shall show the description as plain text with its line breaks (Q-081). Rendering it as Markdown is deferred (SPEC-030). | Must |
| DET-11 | The system shall offer "add files" (FIL-05) and "show in file manager" for the model directory (FIL-09) together in the header line of the file list (decided by the user 2026-12-14). "Add files" is a single icon button (a page with a plus sign, "Add files" as accessible name and tooltip); it opens the system's file dialog, and the chosen files are added as soon as the dialog is confirmed, without a further button. Cancelling the dialog adds nothing. The icon sits directly after the "Files" heading (user, 2026-12-15). "Show in file manager" is an icon button too (an open folder, "Show folder in file manager" as accessible name and tooltip) at the right end of the header line, drawn slightly more prominent than the other icons (user, 2026-12-15). "Open" in each file row is an icon button (a square with an arrow pointing out, "Open <file name>" as accessible name and tooltip) (user, 2026-12-15). and "open" for each file with the system's default application (FIL-10, OTH-02, except FIL-11). For printable files the default application is usually the slicer; this replaces SPEC-010 (decided by the user 2026-12-14). Since step 25d "Add files" is in the dialog "Edit files" (SPEC-063 INE-26). | Should |
| DET-12 | Other models of the same group. | Deferred (SPEC-014) |
| DET-13 | The system shall warn before leaving the page with unsaved changes. | Should |
| DET-14 | The system shall show the model's category and subcategory and allow changing them (CAT-04). | Must |
| DET-15 | The system shall show a link to the license text for recognised licenses (SPEC-036, formerly SRC-12; summaries dropped 2026-12-17). Until then the license is an editable text field (DET-05). | Must (step 6b, Q-079, Q-136) |
| DET-16 | The system shall list other files as their own group in the file list (DET-04, SPEC-018). Images form a group of their own before them (SPEC-046 IMG-07). | Must |

## Acceptance criteria

- **AC-1** (DET-01): Given a model, when its details address is bookmarked and the model is renamed, then the bookmark still opens the model.
- **AC-2** (DET-05): Given the edit mode, when the user changes the title and saves, then the overview and the sidecar show the new title.
- **AC-3** (DET-06): Given a source link, when the user clicks it, then it opens in a new browser tab.
- **AC-4** (DET-03, step 3): Given a model with only a CAD file, when the page opens, then a placeholder is shown.
- **AC-6** (DET-06): Given the sidecar contains the source link `javascript:alert(1)`, when the page opens, then it is shown as text and is not a link.
- **AC-7** (DET-05, DET-05b): Given the edit page, when the user enters the creator "Maker Max" and the source link `ftp://example.org/x` and saves, then nothing is saved and the message names `ftp://example.org/x`; when the link is corrected to `https://example.org/x` and saved, then the details page shows both values.
- **AC-8** (DET-13): Given unsaved changes on the edit page, when the user clicks "Cancel" or leaves the page, then the browser asks for confirmation.
- **AC-9** (DET-04, DET-16, DET-11): Given a model with `lid.FCStd`, `lid.stl`, `lid.3mf` and `info.pdf`, when the details page opens, then one file table shows the group rows "CAD files · 1", "Printable files · 2" and "Other files · 1" in this order, and "Edit files" (with "Add files", SPEC-063 INE-26) and "Show folder in file manager" are in the header line above the table.
- **AC-10** (DET-02a): Given a model, when the details page opens, then creator, license and source links are visible and "Thumbnail file", "Added", "Changed" and "ID" are not; when the user opens "More information", then they are visible.
- **AC-5** (DET-10): Given the description "Line 1\nLine 2 <b>x</b>", when the page opens, then both lines are shown on separate lines and `<b>` appears as text.

## Open questions

- none beyond those in the referenced specs
