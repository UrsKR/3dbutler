# SPEC-005: Model overview

- Status: Implemented (OVR-17 in step 4c, 2026-12-16; the rest 2026-12-15; deferred and withdrawn requirements excluded). OVR-18 (top bar stays visible) added and approved 2026-12-23, implemented in step 17 (checked and approved by the user). Earlier: Approved (2026-12-13, scope of build step 1 per docs/roadmap.md).
  Revised 2026-12-13: OVR-07, OVR-08 and OVR-14 detailed / added at the user's request and approved (build step 1b); OVR-08a withdrawn.
  Revised 2026-12-14: OVR-14 aligned with the implementation (P-01); OVR-04 keeps the search text when filtering (P-02, build step 2).
- Related: SPEC-006, SPEC-007, SPEC-009

## Purpose

The start page of 3D Butler: a browsable overview of all models known to it.

## User story

As a maker, I want to see all my models at a glance with a picture and find a
specific one quickly, so that I don't have to dig through folders.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| OVR-01 | The system shall show all models of the library on one overview page. | Must |
| OVR-02 | The system shall show each model as a card with thumbnail (SPEC-009), title, category / subcategory and keywords. | Must |
| OVR-03 | The system shall open the details page (SPEC-006) when a card is selected. | Must |
| OVR-04 | The system shall provide a text search over title, creator, description and keywords (original title dropped 2026-12-15, Q-104). Search is case-insensitive and updates while typing. Selecting a category, keyword or file type keeps the current search text, also when it was typed without reloading the page (P-02). | Must |
| OVR-05 | The system shall allow filtering by one or more keywords (models must have all selected keywords). | Must |
| OVR-06 | The system shall allow sorting by title, date added and date modified. | Should |
| OVR-07 | The system shall offer a toggle between a grid view (cards, as in OVR-02) and a compact list view (one row per model: small thumbnail, title, category / subcategory, keywords, file types, date modified). The toggle keeps search, filters and sorting. The last chosen view is remembered in the browser (cookie, Q-059). In the list view, the small thumbnail opens the model's page as the title does (user, 2026-12-23); it is not a second stop for the keyboard or screen readers, which use the title link. | Must |
| OVR-08 | (Entries "Image files" and "Other files": `areas/file-types.md`, FIL-02.) The system shall allow filtering by file type: the user selects one or more of the CAD and printable types of FIL-02 (FCStd, 3MF, STL, OBJ in this order; SPEC-020); a model matches if it has a file of at least one selected type (Q-058). The available types and the number of models having each are shown, like the keyword filter. Further file types (other files, OBJ, STEP, ...) are added to this filter by their own specs (SPEC-018, SPEC-020 to SPEC-026). | Must |
| OVR-08a | Negated file type filter "without printable file". | Withdrawn (Q-060) |
| OVR-09 | The system shall show the number of models matching the current search and filters. | Should |
| OVR-10 | The system shall offer the actions "new model", "discover new models" and "bulk import" (SPEC-004) on the overview. | Must |
| OVR-11 | The system shall offer a "rescan library" action (LIB-06). It is an icon with circling arrows in the top bar of every page, next to the settings icon, with "Rescan library" as accessible name and tooltip. It always rescans the whole library and then shows the page it was started from again, e.g. the same details page or the overview with the same filters (user, 2026-12-15; Q-103). | Should |
| OVR-17 | The overview's top bar shows one button "Import" instead of separate buttons for adding models. It opens a menu with "New model" (choose files, SPEC-004 ADD-10) and "Import folder" (one or many folders, SPEC-004 ADD-48). The menu can be used with the keyboard and closes with Escape or a click outside (user, 2026-12-16). (Since 2026-12-25 the button is "Add", its entries "Add model" and "Add folder": SPEC-061 DLG-27.) | Must |
| OVR-18 | The top bar (OVR-11, OVR-15 to OVR-17) stays visible at the top of the window on every page while the page scrolls (user, 2026-12-23). Jumps to a place on the page (e.g. "Print details", SPEC-025 GCO-07) and moving the keyboard focus keep the target visible below the bar, not hidden under it. Menus opened from the bar (OVR-17) and the dialogs stay above the page. Only the bar stays; notices below it scroll with the page. | Must |
| OVR-15 | The settings page is opened with a gear icon in the top bar, with "Settings" as accessible name and tooltip (user, 2026-12-15). The top bar's icons are ordered from left to right by how much they interrupt: "Open in browser" (only in the own window, SPEC-039 WIN-06), "Rescan library" (OVR-11), "Settings", "Quit 3D Butler" (SPEC-016 LCH-08) (user, 2026-12-20). | Must |
| OVR-16 | The top bar of every page shows a text link "Overview" next to the app name, without an arrow; on the overview itself it is marked as the current page. It replaces the "← Overview" links on the details page and the Keywords page (user, 2026-12-15). On the details pages, the category follows it (SPEC-062 TRL-01). | Must |
| OVR-13 | The system shall offer navigation by category and subcategory (list with number of models each); selecting one filters the overview, selecting a category includes its subcategories (SPEC-017, Q-034). The file system tree is not shown. Since step 18a: every level of a category path, as a tree (SPEC-048 DEP-02). | Must |
| OVR-14 | (Since step 18a both entries are named "Uncategorized", at every level: SPEC-048 DEP-03, Q-286.) The category navigation shall contain an entry "Without category" with the number of models directly below the library root; selecting it shows only those models. Within each category that has subcategories and at least one model directly in it, an entry "Without subcategory" shows those models; the entry is not shown when there are none (Q-057, P-01). | Must |
| OVR-19 | The side bar lists, from top to bottom: Categories, Keywords, Creator (SPEC-031 OWN-04, only with own creations), File types (user, 2026-12-26; before: Categories, File types, Creator, Keywords). What the user organizes comes first, what 3D Butler finds by itself last. | Must |
| OVR-20 | A long list of keywords in the side bar is shortened to the most used ones; "All keywords" leads to the rest. | Deferred (2026-12-26): only when a library has so many keywords that Creator and File types move out of view. |
| OVR-12 | The system shall show models without a thumbnail with a neutral placeholder and never block the page while thumbnails are generated. | Must |

## Acceptance criteria

- **AC-1** (OVR-01, OVR-02): Given a library with 3 models, when the overview opens, then 3 cards with title and thumbnail or placeholder are shown.
- **AC-2** (OVR-04): Given models "Cable Clip" and "Pen Holder", when "clip" is typed, then only "Cable Clip" is shown.
- **AC-3** (OVR-05): Given model A with keywords {desk, organizer} and model B with {desk}, when filtering by "desk" and "organizer", then only A is shown.
- **AC-5** (OVR-07): Given the overview filtered by "clip" in grid view, when the user switches to list view, then the same models are shown as rows and the filter is still active; after reloading the page, the list view is still selected.
- **AC-6** (OVR-08): Given model A with `a.FCStd` and `a.stl`, model B with `b.3mf`, model C with `c.FCStd`, when filtering by FCStd, then A and C are shown; when filtering by STL and 3MF, then A and B.
- **AC-2a** (OVR-04, P-02): Given "clip" was typed into the search without reloading, when the user selects the category "Home", then the overview shows the models in "Home" matching "clip", and the search field still contains "clip".
- **AC-9** (OVR-17): Given the overview, when the user clicks "Import", then a menu with "New model" and "Import folder" opens; choosing an entry opens that page; Escape closes the menu.
- **AC-8** (OVR-14): Given "Node Panel" directly below the root and "Battery stand" in `Home`, when "Without category" is selected, then only "Node Panel" is shown; when "Home / Without subcategory" is selected, then only "Battery stand".
- **AC-4** (OVR-12): Given 200 models without cached thumbnails, when the overview opens, then the cards are shown immediately with placeholders that are replaced as thumbnails become available.
- **AC-10** (OVR-18): Given a model page longer than the window, when the user scrolls to the end, then the top bar with "Overview" is still visible at the top and its links work; when the user follows the "Print details" link of a G-code file, then the heading "Print details: …" is visible below the bar.

- **AC-OVR-11** (OVR-11): Given the details page of a model, when the user clicks the rescan icon, then the whole library is rescanned and the same details page is shown again with the current files; given the overview filtered to "Home", the overview is shown again filtered to "Home".

## Open questions

- Q-057: answered: both "Without category" and "Without subcategory".
- Q-058: answered: a model matches if it has one of the selected types.
- Q-059: answered: cookie.
- Q-060: answered: no; OVR-08a withdrawn.
