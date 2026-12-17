# SPEC-013: Import from foundry sites

- Status: Withdrawn (user, 2026-12-17). Reason: the SPEC-008 spike (Q-019, 2026-12-17) found anonymous automated access blocked by bot protection at printables.com, makerworld.com and thingiverse.com; the app has no network feature (CLAUDE.md, NFR-01). Earlier: Deferred (decision 2026-12-13: possible feature of a later version).
- Related: SPEC-004, SPEC-008

## Purpose

Create a complete model from a foundry link alone: metadata and model files
are fetched from the foundry and stored in a new model directory.

## User story

As a maker, I want to paste the link of a model on printables.com or
makerworld.com and get a finished model in my library, including its files,
license and creator, without downloading and importing by hand.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| FIM-01 | The system shall offer an "import from link" action that accepts a link to a supported foundry (SRC-02). | Deferred |
| FIM-02 | The system shall fetch the metadata (SPEC-008) and the available model files (STL, 3MF, and CAD files where offered) and let the user choose which files to download. | Deferred |
| FIM-03 | The system shall create a new model directory with the downloaded files and the sidecar, with the source link and fetched metadata filled in. | Deferred |
| FIM-04 | The system shall show the license before downloading. | Deferred |
| FIM-05 | The system shall handle foundries that require a login for downloads by explaining that the import is not possible and offering the manual way (SPEC-004). | Deferred |
| FIM-06 | Each foundry shall be implemented in the same adapter as its metadata fetch (SRC-07). | Deferred |

## Constraints and risks

- Requires internet access; must not affect offline use (NFR-01).
- Whether files can be downloaded automatically, and whether the foundries'
  terms of use allow it, is unknown and must be clarified in a technical spike
  before this spec is resumed. Some foundries may require a login.

## Open questions

- Which foundries? (see Q-018)
- Is a login to foundry accounts acceptable, or anonymous downloads only?
