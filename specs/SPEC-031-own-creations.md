# SPEC-031: Own creations

- Status: Deferred (requested by the user 2026-12-14; to be refined before it is scheduled)
- Related: SPEC-002 (record), SPEC-005 (overview filters), SPEC-006 (details and edit page), SPEC-007 (keywords), SPEC-008 (metadata fetch)

## Purpose

The user also designs models. Such a model is marked as an own creation
instead of carrying a creator name, and the overview can show only own creations.

## User story

As an author, I want to mark a model as my own creation, so that I can tell my
designs apart from downloaded ones and list only my own designs.

## Requirements (draft, all Deferred)

| ID | Requirement | Priority |
|----|-------------|----------|
| OWN-01 | The system shall allow marking a model as an own creation, and removing the mark, on the model's edit page (DET-05, with the MOD-09 check). | Deferred |
| OWN-02 | An own creation has no free-text creator: while the mark is set, the creator field is not offered, and the details page shows "Own creation" in place of the creator (Q-086, Q-088). | Deferred |
| OWN-03 | The overview shall offer a filter "Own creations" that shows only models marked as own creations. It combines with the other filters. | Deferred |
| OWN-04 | There shall be no filter by other creators' names. | Deferred |
| OWN-05 | The mark shall be stored in the model's sidecar, so that it stays usable without 3DButler (NFR-05); storage form: Q-084. | Deferred |
| OWN-06 | An own creation is either **unpublished** or **published** (user, 2026-12-15). The state is chosen on the edit page and stored in the sidecar with the mark (Q-099). | Deferred |
| OWN-07 | An unpublished own creation has no license and no source links: the edit page does not offer these fields and the details page does not show them (user, 2026-12-15). Further fields that an unpublished creation does not need are to be determined (Q-100). What happens to values already entered when a creation is set to unpublished: Q-101. | Deferred |
| OWN-08 | A published own creation offers license and source links like any other model; the creator stays "Own creation" (OWN-02). | Deferred |

## Acceptance criteria (draft)

- **AC-1** (OWN-01, OWN-02): Given model "Desk Tray" with creator "Maker Max", when the user marks it as an own creation and saves, then the details page shows "Own creation" and no creator name.
- **AC-3** (OWN-06, OWN-07): Given an own creation marked as unpublished, when the edit page is opened, then it offers no license and no source links fields, and the details page shows neither.
- **AC-4** (OWN-08): Given an own creation marked as published, when the user enters a license and a source link and saves, then the details page shows both and "Own creation" as creator.
- **AC-2** (OWN-03): Given two own creations and three other models, when the filter "Own creations" is selected, then only the two own creations are shown.

## Out of scope

- Filtering or grouping by creator name (OWN-04).
- Publishing own creations to foundry sites.

## Open questions

- Q-084: Dedicated field or a keyword ("label")? Proposal: a dedicated field in the sidecar (e.g. `own_creation: true`), not a keyword.
- Q-085: When the mark is removed again: creator field empty, or the creator from before restored? Proposal: empty.
- Q-086: Marking a model that has a creator: remove the creator on saving (with a notice), or refuse until the field is emptied? Proposal: remove on saving, with a notice on the edit page.
- Q-087 (moot since SPEC-008 was withdrawn 2026-12-17): Metadata fetch (SPEC-008) for own creations published on a foundry: should the fetch leave the mark alone and not set a creator? Proposal: yes.
- Q-088: Display: the fixed text "Own creation", or a configurable own name (new setting)? Proposal: "Own creation".
- Q-089: Should own creations be marked on overview cards and in the list view? Proposal: a small marker.
- Q-099: Default state when a model is marked as own creation: unpublished or published? Proposal: unpublished. Storage form follows Q-084 (e.g. `own_creation: "unpublished"` or `"published"`).
- Q-100: Which other fields does an unpublished own creation not need? Candidates: metadata fetch (SPEC-008); the original title was dropped for all models (Q-104). To be decided later (user, 2026-12-15).
- Q-101: Setting a creation with license or source links to unpublished: remove the values on saving (with a notice, as in Q-086), or keep them hidden so they come back when it is published? Proposal: keep them hidden.
- Q-102: Should the overview filter (OWN-03) also distinguish published and unpublished creations? Proposal: no, not in the first version.
