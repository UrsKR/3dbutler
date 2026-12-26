# SPEC-031: Own creations

- Status: Implemented (step 7, version 0.7.0; reviewed and approved by the user 2026-12-17; the icon stands on the
  text baseline, user 2026-12-17). Spec approved by the user 2026-12-17 (refined
  2026-12-17: the mark is a reserved creator value, Q-084; published / unpublished withdrawn in favour of keywords, Q-151)
- Related: SPEC-002 (record, `creator_name`), SPEC-005 (overview filters, OVR-04 search, OVR-07 list view),
  SPEC-006 (details and edit page), SPEC-007 (keywords), SPEC-014 GRP-04 (groups in filters), SPEC-036 (same
  matching rule as LCS-05)

## Purpose

The user also designs models. Such a model carries the reserved creator value "Own creation"
instead of a creator name; 3D Butler recognises it, marks such models in the overview and can show
only them. Whether a creation is published is expressed with keywords (user, 2026-12-17, Q-151).

## User story

As an author, I want to mark a model as my own creation, so that I can tell my designs apart from
downloaded ones and list only my own designs.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| OWN-01 | A model is an own creation when its creator (`creator_name`, SPEC-002) is the reserved value "Own creation". The value matches ignoring case, spaces and hyphens, as license values do (SPEC-036 LCS-05); "own creation" and "OwnCreation" match, "Own creations" does not. No other field is added to the sidecar; the mark stays readable without 3D Butler (NFR-05). (Q-084) | Must |
| OWN-02 | The creator field on the edit page suggests "Own creation" while typing, as the license field suggests licenses (SPEC-036 LCS-06); any other text can still be entered. Marking a model means entering the value, which replaces a previous creator name; removing the mark means replacing or clearing the value (Q-085, Q-086). Since step 25a the creator field is on the details page (SPEC-063). | Must |
| OWN-03 | The details page shows the creator of an own creation as "Own creation", in this spelling whatever the stored spelling, preceded by the own-creation icon (OWN-05). (Q-088) | Must |
| OWN-04 | The overview offers a filter "Own creations" in the side bar, between keywords and file types (SPEC-005 OVR-19), with the number of matching cards. It shows only own creations and combines with search, category, file type and keyword filters. A group matches when at least one member is an own creation (GRP-04). (Q-150) | Must |
| OWN-05 | Cards in the grid view and rows in the list view of an own creation show a small own-creation icon (a hammer, drawn in the style of the existing line icons) with "Own creation" as accessible name and tooltip. A group card shows it when at least one member is an own creation. (Q-089, Q-150) | Should |
| OWN-06 | There is no filter by other creators' names. | Must |
| OWN-07 | The text search (OVR-04) treats the reserved value like any creator name: searching "own creation" finds own creations. No exception is made. (Q-152) | Must |
| OWN-08 | The mark is set in the creator field of the model only; imports do not offer it (Q-153). | Must |
| OWN-09 | Groups have no creator; the mark is set on their member models (Q-150). | Must |

Withdrawn 2026-12-17 (user, Q-151): published / unpublished as states of an own creation (former
OWN-06 to OWN-08). Both may have a license and source links (Q-100, Q-101); the user expresses the
state with keywords, e.g. "published".

## Acceptance criteria

- **AC-1** (OWN-01, OWN-02, OWN-03): Given model "Desk Tray" with creator "Maker Max", when the user enters "own creation" as creator on the edit page and saves, then the sidecar contains `"creator_name": "own creation"`, and the details page shows "Own creation" with the own-creation icon and no other creator name.
- **AC-2** (OWN-01): Given the creators "Own Creation", "own-creation" and "OwnCreation", then each model is an own creation; given "Own creations" or "Own creation by Max", it is not.
- **AC-3** (OWN-02): Given the edit page, when the user types "Own" in the creator field, then "Own creation" is suggested; any other text can still be saved.
- **AC-4** (OWN-04): Given two own creations and three other models, when the filter "Own creations" is selected, then only the two own creations are shown and the count says 2.
- **AC-5** (OWN-04, OWN-05, OWN-09): Given a group with one member that is an own creation and one that is not, then the group card shows the own-creation icon and is shown by the filter "Own creations".
- **AC-6** (OWN-04): Given the filter "Own creations" and the keyword "published" are selected, then only own creations with that keyword are shown.
- **AC-7** (OWN-05): Given an own creation, then its card in the grid view and its row in the list view show the own-creation icon with the accessible name "Own creation"; other models show no icon.
- **AC-8** (OWN-07): Given an own creation, when the user searches for "own creation", then it is found.
- **AC-9** (OWN-02): Given an own creation, when the user replaces the creator with "Maker Max" and saves, then the model is no longer an own creation and shows no icon.

## Out of scope

- Published / unpublished as a field (withdrawn, Q-151; keywords instead).
- Filtering or grouping by other creators' names (OWN-06).
- Publishing own creations to foundry sites.
- A configurable own name instead of "Own creation" (Q-088).

## Open questions

- Q-084: answered: a reserved creator value, "Own creation" (user, 2026-12-17). Wording checked: "Me" or
  "Myself" read more naturally but are plausible user names on foundry sites; kept "Own creation".
- Q-085: answered: removing the mark leaves the creator empty; with the reserved value, the user
  replaces or clears it (user, 2026-12-17).
- Q-086: answered: marking replaces the creator name; with the reserved value, entering it does that.
  The notice proposed earlier is not needed (user, 2026-12-17).
- Q-087: moot since SPEC-008 was withdrawn (2026-12-17).
- Q-088: answered: "Own creation", not configurable (user, 2026-12-17).
- Q-089: answered: a small marker, a tool-like icon; a hammer (user, 2026-12-17).
- Q-099: moot (Q-151): no published / unpublished state.
- Q-100: answered: a published own creation needs all fields, including license and source links;
  nothing is hidden (user, 2026-12-17).
- Q-101: answered: unpublished own creations may have a license and source links, e.g. remodels of
  other people's work (user, 2026-12-17); nothing is hidden or removed.
- Q-102: answered: no (user, 2026-12-17); moot after Q-151.
- Q-150: answered: the mark is set on members; a group card shows the icon and matches the filter
  when at least one member is an own creation (user, 2026-12-17).
- Q-151: answered: published / unpublished is not modelled; keywords suffice (user, 2026-12-17).
- Q-152: answered: no exception; the search finds own creations by "own creation" (OWN-07)
  (user, 2026-12-17; first answered "no" before the reserved value of Q-084 was chosen).
- Q-153: answered: no mark during import (user, 2026-12-17).
