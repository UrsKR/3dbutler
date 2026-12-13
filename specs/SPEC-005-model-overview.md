# SPEC-005: Model overview

- Status: Approved (2026-12-13, scope of build step 1 per docs/roadmap.md)
- Related: SPEC-006, SPEC-007, SPEC-009

## Purpose

The start page of 3DButler: a browsable overview of all models known to it.

## User story

As a maker, I want to see all my models at a glance with a picture and find a
specific one quickly, so that I don't have to dig through folders.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| OVR-01 | The system shall show all models of the library on one overview page. | Must |
| OVR-02 | The system shall show each model as a card with thumbnail (SPEC-009), title, category / subcategory and keywords. | Must |
| OVR-03 | The system shall open the details page (SPEC-006) when a card is selected. | Must |
| OVR-04 | The system shall provide a text search over title, original title, creator, description and keywords. Search is case-insensitive and updates while typing. | Must |
| OVR-05 | The system shall allow filtering by one or more keywords (models must have all selected keywords). | Must |
| OVR-06 | The system shall allow sorting by title, date added and date modified. | Should |
| OVR-07 | The system shall offer a grid view (cards) and a compact list view. | Could |
| OVR-08 | The system shall allow filtering by available file type (e.g. "has CAD file"). | Could |
| OVR-09 | The system shall show the number of models matching the current search and filters. | Should |
| OVR-10 | The system shall offer the actions "new model", "discover new models" and "bulk import" (SPEC-004) on the overview. | Must |
| OVR-11 | The system shall offer a "rescan library" action (LIB-06). | Should |
| OVR-13 | The system shall offer navigation by category and subcategory (list with number of models each); selecting one filters the overview, selecting a category includes its subcategories (SPEC-017, Q-034). The file system tree is not shown. | Must |
| OVR-12 | The system shall show models without a thumbnail with a neutral placeholder and never block the page while thumbnails are generated. | Must |

## Acceptance criteria

- **AC-1** (OVR-01, OVR-02): Given a library with 3 models, when the overview opens, then 3 cards with title and thumbnail or placeholder are shown.
- **AC-2** (OVR-04): Given models "Cable Clip" and "Pen Holder", when "clip" is typed, then only "Cable Clip" is shown.
- **AC-3** (OVR-05): Given model A with keywords {desk, organizer} and model B with {desk}, when filtering by "desk" and "organizer", then only A is shown.
- **AC-4** (OVR-12): Given 200 models without cached thumbnails, when the overview opens, then the cards are shown immediately with placeholders that are replaced as thumbnails become available.

## Open questions

- none (group display moved to SPEC-014)
