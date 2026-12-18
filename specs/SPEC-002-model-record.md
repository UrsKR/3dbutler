# SPEC-002: Model record (metadata)

- Status: Implemented (MOD-10 built 2026-12-17; the rest 2026-12-15; deferred and withdrawn requirements excluded). Earlier: Approved (2026-12-13, scope of build step 1 per docs/roadmap.md).
  Revised 2026-12-14: MOD-08 deferred to SPEC-029 (Q-080); MOD-09 added (Q-082); approved 2026-12-14.
- Related: SPEC-001, SPEC-003, SPEC-007, SPEC-008

## Purpose

Defines which information 3D Butler keeps per model and how it is stored.

## Fields

| Field | Type | Required | Source | Notes |
|-------|------|----------|--------|-------|
| id | UUID | yes | generated | Stable, never changes, survives renames and moves. |
| title | text | yes | user | Display name in 3D Butler. |
| description | text (Markdown) | no | user | Free notes, e.g. print settings that worked. |
| keywords | list of text | no | user | See SPEC-007. |
| source_urls | list of URLs | no | user / discovered | Links to foundry pages (original, remixes). The first one is the main link. See ADD-06 (the metadata fetch of SPEC-008 was withdrawn 2026-12-17). |
| ~~original_title~~ | text | no | - | Withdrawn 2026-12-15 (Q-104): no longer shown, edited, fetched or searched. A value already in a sidecar is kept untouched like any unknown field (MOD-07). The user's library was cleaned of it once by hand (user, 2026-12-17). |
| creator_name | text | no | fetched / user | Creator on the foundry. |
| license | text | no | fetched / user | License as stated on the foundry (e.g. "CC BY 4.0"). |
| ~~metadata_fetched_at~~ | timestamp | no | - | Withdrawn 2026-12-17 with SPEC-008 (Q-137): removed from the code (MOD-10); the user's library was cleaned once by hand (2026-12-17). Afterwards the field is unknown to 3D Butler like any other (MOD-07). |
| files | list | derived | system | See SPEC-003. |
| preview_file | file reference | no | user | File used for the thumbnail (SPEC-009). |
| file_info | map file name -> {part_name} | no | user | Per-file information, currently the part name (SPEC-027). Kept in step when files are renamed. |
| created_at, updated_at | timestamp | yes | system | |

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| MOD-01 | The system shall store the fields above for every model in the model's sidecar file (LIB-04). | Must |
| MOD-02 | The system shall require a non-empty title for every model. | Must |
| MOD-03 | The system shall assign every model a UUID at creation time that never changes. | Must |
| MOD-04 | The system shall allow the user to edit all user-editable fields, including creator and license. Changing the title renames the model directory (LIB-14). | Must |
| MOD-05 | The system shall write the sidecar file atomically (write to a temporary file, then rename), so that a crash cannot leave a corrupt file. | Must |
| MOD-06 | The sidecar file shall contain a schema version number, so that future format changes can be migrated. | Must |
| MOD-07 | The system shall ignore unknown fields in a sidecar file and preserve them when writing. | Should |
| MOD-10 | The field `metadata_fetched_at` is removed from the code: new and saved sidecars do not contain it, and a sidecar that still has it is treated like any unknown field (MOD-07). The user's library was cleaned once by hand on 2026-12-17; the app contains no cleanup (user, 2026-12-17: "a thing that only my local library requires"). | Must |
| MOD-08 | The system shall allow deleting a model. The user chooses whether the files are moved to the system trash or only the metadata is removed. | Moved to SPEC-029 TRS-02 (Draft, step 3++, Q-118) |
| MOD-09 | When the user saves changes to a model, the system shall check whether the sidecar has changed since the edit form was opened (e.g. in a second browser tab or by hand). If so, nothing is saved and the user is asked to reload the model (Q-082). The check compares the complete content of the sidecar file at opening and at saving, so that hand edits are detected even when they do not change `updated_at` (decision 2026-12-14). | Must |

## Acceptance criteria

- **AC-1** (MOD-02): Given the edit form, when the title is empty, then saving is refused with a message.
- **AC-2** (MOD-04): Given a model with a fetched license, when the user changes the license and saves, then the sidecar contains the user's value.
- **AC-3** (MOD-05): Given a write that fails midway, when the model is loaded again, then the previous sidecar content is intact.
- **AC-4** (MOD-07): Given a sidecar with an extra field `"foo": 1`, when the model is edited and saved, then `"foo": 1` is still present.
- **AC-5** (MOD-09): Given the edit form of a model is open and the model is then saved from a second tab, when the user saves the first form, then the sidecar keeps the second tab's values and the user is told to reload.
- **AC-6** (MOD-10): Given a new model is created or a model is saved, then its sidecar contains no `metadata_fetched_at`; given a sidecar with `"metadata_fetched_at": "2026-03-01T10:00:00+00:00"`, when the model is edited and saved, then the value is kept like any unknown field (MOD-07).
- **AC-7** (MOD-10): Given a new model is created, then its sidecar contains no `metadata_fetched_at`.

## Open questions

- Q-008: answered: no further fields for now; notes go into the description.
- Q-009: answered: no extra protection; covered by SRC-05.
