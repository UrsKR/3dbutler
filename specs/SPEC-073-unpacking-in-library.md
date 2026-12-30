# SPEC-073: Unpacking archives in the library

- Status: Draft; roadmap step 27c (user, 2026-12-30)
- Owner: (user)
- Related: areas "Adding and importing" (ADD-31, unpacking when importing); "File types" (ZIP-01, contents of ZIP archives); "What a folder is", "Sorting out folders"

## Purpose

Some archives are in the library already. This spec collects what 3D Butler can do with them. The
requirements are written after 27a and 27b.

## Decided (user, 2026-12-30)

- **Folders that only have ZIP files** (Q-234): they become what they would be if each archive were a folder, e.g. a group. Models and
  members need a folder of their own for their record, and archives are not changed (OTH-04). So the archives have to be unpacked first.
  3D Butler lists such a folder like an unclear one, says what it would become and unpacks only when the user agrees.

## To be considered

- **A button "Unpack"** in the row of a ZIP file on the page of a model or group, if it makes sense then (Q-524).
- The same for a folder with only ZIP files that is chosen in "Add folder / archive".

## Open questions

- What happens to an archive after it was unpacked: does it stay, or is it deleted?
