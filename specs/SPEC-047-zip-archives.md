# SPEC-047: ZIP archives in model folders

- Status: In Review; roadmap step 27b, after 27a (user, 2026-12-30). All questions are answered; the approval is open
- Owner: (user)
- Related: area "Adding and importing" (ADD-31, unpacking when importing); SPEC-073 (unpacking in the library); areas "File types" (OTH-04, OTH-05, FIL-11), "Details pages and editing" (DET-04),
  "Previews and thumbnails" (PRV-07, PRV-11), "Library, records and deleting" (LIB-09)

## Purpose

Some models come with ZIP archives, a few of them with several GB, e.g. the rewards of crowdfunding campaigns (feedback from a user,
2026-12-21). Today, 3D Butler only shows that there is an archive. This spec shows what is in it, without unpacking it.

## User story

As a maker with archives in my library, I want to see what is in them and look at the models, so that I need not unpack them to find
out.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| ZIP-01 | In the file list of a model or group, the row of a ZIP file has a button with the number of files in it. It opens and closes a list of these files with path, format and size, sorted by path. At first, it is closed. | Must |
| ZIP-02 | 3D files and images in the list have "Preview", which shows them in the view as if they were in the folder. The limit of 300 MB (PRV-07) holds for the size of the unpacked file. There are no other actions for files in an archive. | Must |
| ZIP-05 | If an archive is damaged or cannot be read, its row says so instead of the number, and the page works all the same. If files in it have a password, they are listed without "Preview", and the list says why. The same goes for files that are packed in a way 3D Butler cannot read. | Must |
| ZIP-06 | However large an archive is, its list appears without reading the whole file. | Must |
| ZIP-07 | Hidden files, system files (LIB-18) and the folder `__MACOSX`, in which macOS keeps its own data, are neither listed nor counted. | Should |
| ZIP-09 | The filter of the overview offers "Archives" after "Image files", for models and groups with a file of the type ZIP, 7z or RAR. These no longer count as "Other files" there (FIL-02). | Must |
| ZIP-08 | Nothing is written into the library, and the archive is not changed (OTH-04). | Must |

## Acceptance criteria

- **AC-1** (ZIP-01, ZIP-08): Given a model with `rewards.zip`, in which there are `Knight/knight.stl` and `Knight/README.txt`, then its
  row says "2 files". When this is chosen, then both are listed with their sizes. The folder of the model is unchanged.
- **AC-2** (ZIP-02): When "Preview" of `Knight/knight.stl` is chosen, then the view shows it with its name and dimensions.
  `Knight/README.txt` has no "Preview".
- **AC-3** (ZIP-02): Given an STL file of 400 MB in the archive, then it is loaded only with "Show preview".
- **AC-4** (ZIP-05): Given an archive that breaks off in the middle, then its row says that it cannot be read. Given one with a
  password, then its files are listed without "Preview", and the list says that they have a password.
- **AC-5** (ZIP-06): Given an archive of more than 4 GB with 3,000 files, then its list is there within a second on a usual computer.
- **AC-6** (ZIP-07): Given an archive with `a.stl`, `.DS_Store` and `__MACOSX/._a.stl`, then its row says "1 file".
- **AC-7** (ZIP-09): Given models with `rewards.zip`, `parts.rar` and `notes.pdf` next to their STL files, when the overview is filtered by
  "Archives", then it shows the first two; by "Other files", the last one.

## Technical notes

- A ZIP archive ends with a list of its files. Checked with Python's `zipfile` and an archive of 5.4 GB with 3,002 files: reading the list
  took 0.01 seconds and 0.2 MB; reading one small file took 52 bytes.
- A file is unpacked while it is sent to the view. Nothing is stored, also not in the cache.
- `zipfile` never gives more than the size stated in the archive, and reports an error if the content does not fit.

## Decisions

- **A folder that only has ZIP files** (Q-234, user, 2026-12-30) is no model yet (OTH-05). SPEC-073 will offer to unpack them there.
- **An archive with many models stays one model with a list** (Q-238, user, 2026-12-30). Whoever wants single models imports it (ADD-31).
- **Search and filters do not look into archives** (Q-235, user, 2026-12-30). Whoever filters by "STL" wants files that can be opened. The search does not
  find the names of ordinary files either.
- **Files in archives never become the thumbnail by themselves.**

## Out of scope

- Unpacking archives: ADD-31 (when importing) and SPEC-073 (in the library). Changing archives, and opening single files in them with other programs.
- Other formats, e.g. 7z and RAR (Q-237): Python cannot read them without further libraries.
- Archives inside archives; pictures stored in CAD and G-code files inside an archive.

## Open questions

None. Q-234 to Q-238 and Q-522 were answered by the user (2026-12-30); see `specs/open-questions.md`.
