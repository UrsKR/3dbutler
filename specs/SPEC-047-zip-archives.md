# SPEC-047: ZIP archives in model folders

- Status: Draft; roadmap step 27a (user, 2026-12-26); to be refined, Q-234 to Q-238 open. Earlier: Deferred (user, 2026-12-21)
- Owner: (user)
- Related: SPEC-018 (OTH-04), SPEC-065 (ADD-31), SPEC-009, SPEC-003, SPEC-001 (LIB-09)

## Purpose

Feedback from a user (2026-12-21): many models arrive as ZIP archives, some of several GB (e.g. the
rewards of crowdfunding campaigns, with many models in one archive). Today a ZIP is an "other file":
listed, never extracted or changed (OTH-04). This spec makes the contents of a ZIP visible and usable
without extracting it into the library (user, 2026-12-21).

## Facts (to verify where marked)

- A ZIP archive ends with a central directory that lists every entry with name, sizes and position;
  listing the entries needs only that directory, not the whole file. Python's `zipfile` reads it,
  including ZIP64 archives above 4 GB (Python documentation; to verify with a multi-GB archive).
- Reading one entry decompresses only that entry; for a preview it can be read into memory or the cache
  (LIB-09), never into the library.
- Encrypted entries cannot be read without the password.

## User story

As a maker with large archives of models, I want to see what is inside a ZIP and preview its models
without unpacking it, so that my library stays as it is and I still find my models.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| ZIP-01 | The details page lists the entries of each ZIP of a model: path inside the archive, size, file type; folders inside the archive shown as such. Nothing is extracted or written into the library. | Must |
| ZIP-02 | A model file (3MF, STL, OBJ; FCStd with its picture) inside a ZIP can be shown in the 3D view, read from the archive into memory or the cache; size limit: Q-236. | Should |
| ZIP-03 | Search and the file type filter consider entries inside ZIPs: Q-235. | Could |
| ZIP-04 | A folder whose model files are only inside ZIPs is recognised as a model candidate: Q-234. | Could |
| ZIP-05 | A damaged, encrypted or unreadable archive is listed as such, with the reason; the page still works. | Must |
| ZIP-06 | Listing reads the central directory only, so that a multi-GB archive is listed without reading it whole (to verify). | Must |

## Acceptance criteria (draft)

- **AC-1** (ZIP-01, ZIP-06): Given a model with `rewards.zip` containing `Knight/knight.stl` and
  `Knight/README.txt`, when the details page is shown, then both entries are listed with their sizes and
  the model folder is unchanged.
- **AC-2** (ZIP-05): Given an encrypted ZIP, then it is listed as "encrypted, contents not shown".

## Out of scope

- Extracting archives into the library (SPEC-065, roadmap step 27b; OTH-04 stays).
- Other archive formats (7z, RAR): Q-237.
- Writing into archives.

## Open questions

- Q-234: is a folder with only ZIPs of model files a model (ZIP-04), or does it stay "other files only"?
- Q-235: should the overview's search and file type filter see entries inside ZIPs (ZIP-03)? Reading many
  large archives at each rescan costs time (to measure).
- Q-236: a size limit for previews from ZIPs (ZIP-02), e.g. the limit for large files of the 3D view
  today?
- Q-237: 7z and RAR as well? Python reads neither without extra libraries (to verify).
- Q-238: one archive with many models (crowdfunding rewards): show it as one model with a long list, or
  offer later to split it into models (would need extraction, so not in this spec)?
