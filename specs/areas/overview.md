# Overview

- Status: Draft
- Replaces: SPEC-005 and the overview's part of SPEC-018, SPEC-031 and SPEC-059 (see `id-map.md`)
- Based on: editing in place (`editing-in-place.md`)
- Related: categories (DEP-02, DEP-03, DEP-05); keywords; groups (GRP-04); file types (FIL-02); adding and importing (ADD-09);
  sorting out folders (ADD-07, CLN-01, CLN-13); previews and thumbnails

## Purpose

The overview is the start page. It shows all models with a picture, so that the user sees at a glance what there is and finds
a model quickly, without digging through folders. The top bar, which is on every page, is described here, too.

## Terms

- **Entry:** a model that is no member of a group, or a group.
- **Filter:** what is selected in the side bar: a category, keywords, "Own creations" or file types.

## Requirements

### Models and groups

| ID | Requirement | Priority |
|----|-------------|----------|
| OVR-01 | The overview shows all entries of the library on one page. | Must |
| OVR-02 | In the view "Grid", every entry is a card with thumbnail, title, category and keywords. Thumbnail and title lead to its page. | Must |
| OVR-07 | In the view "List", every entry is a row, which also shows its supported file types and the day of the last change of its details. The view is remembered; it is "Grid" at first. | Must |
| OWN-05 | A model whose creator is "Own creation" has a small hammer behind its title, with this text as tooltip. A group has it if one of its members does. | Should |
| OVR-12 | An entry without a thumbnail has a neutral picture. While thumbnails are made, the page is shown already and can be used. | Must |

### Finding

| ID | Requirement | Priority |
|----|-------------|----------|
| OVR-04 | The search finds text in title, creator, description, keywords and category path, also in the middle of a word and ignoring case. Several words are searched for as typed, not one by one. The result changes while typing. | Must |
| OVR-19 | The side bar offers the filters in this order: categories (DEP-02), keywords, creator, file types. Behind each is the number of its entries in the whole library, whatever is selected. | Must |
| OVR-05 | Several keywords can be selected; an entry must have all of them. | Must |
| OVR-08 | Several file types can be selected; an entry must have a file of at least one of them, also in a sub-folder. Offered are the types of FIL-02 that occur in the library. | Must |
| OWN-04 | "Creator" offers only "Own creations", and only if there are any. | Must |
| OVR-21 | Search and all filters work together: an entry must match each of them. Selecting one keeps the others and the search text. A second click on a keyword, a file type or "Own creations" takes it back; "All models" takes back the category. | Must |
| OVR-06 | The entries are sorted by title, by the date added or by the date of the last change of their details, the latest first. At first, it is the title. | Should |
| OVR-09 | Above the entries, the page says how many there are, and in which category, e.g. "12 models and 1 group in Home / Kitchen". If none matches, it says "No models match.". | Should |
| OVR-22 | Search, filters, sorting and view are in the address of the page, so that a bookmark or "Back" shows the same again. | Should |

### The top bar

| ID | Requirement | Priority |
|----|-------------|----------|
| OVR-18 | The top bar is on every page and stays visible while the page scrolls. What is jumped to or gets the focus is not hidden below it. | Must |
| OVR-16 | On its left are "3D Butler" and "Overview", which lead to the overview without search and filters. On the overview, "Overview" is marked as the present page. | Must |
| OVR-15 | On its right are icons, ordered by how much they interrupt: "Open in browser", only in the window of 3D Butler, "Rescan library", "Settings" and "Quit 3D Butler". Each has its name as tooltip and for screen readers. | Must |
| OVR-17 | On the overview, "Add" is in front of them. It opens a menu with "Add model" and "Add folder". The menu works with the keyboard and closes with Esc or a click outside. | Must |
| OVR-11 | "Rescan library" reads the whole library again (ADD-01) and then shows the same page, on the overview with the same search and filters. | Should |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-OVR-01 | OVR-01, OVR-02 | Given a library with 3 models, then the overview shows 3 cards with title, category and keywords. A click on a picture or title opens the page of the model. |
| AC-OVR-02 | OVR-07 | Given the overview filtered by "clip", when "List" is chosen, then the same models are shown as rows, with file types and date. After the next start, it is still the list. |
| AC-OVR-03 | OWN-04, OWN-05 | Given two own creations, a group with one as a member, and three other models, then the first three have the hammer, "Own creations" says 3, and selecting it shows these three. Without any, the side bar has no "Creator". |
| AC-OVR-04 | OVR-12 | Given 200 models without thumbnails, when the overview is opened, then all cards are there at once with the neutral picture, and the thumbnails follow. |
| AC-OVR-05 | OVR-04 | Given "Cable Clip" by "Ann Example" and "Pen Holder", when "clip", "CABLE CLIP" or "ann" is typed, then only "Cable Clip" is shown. With "clip cable", nothing is found. |
| AC-OVR-06 | OVR-05 | Given model A with "desk" and "organizer" and model B with "desk", when both keywords are selected, then only A is shown. |
| AC-OVR-07 | OVR-08 | Given model A with `a.FCStd` and `Parts/a.stl`, B with `b.3mf` and C with `c.FCStd`, then FCStd shows A and C, and STL together with 3MF shows A and B. OBJ is not offered. |
| AC-OVR-08 | OVR-21, OVR-19 | Given "clip" is typed, when the category "Home" is selected, then only entries in Home that match "clip" are shown, "clip" is still in the search field, and the numbers in the side bar have not changed. |
| AC-OVR-09 | OVR-06 | Given "Hook", added first and changed last, and "Pot", then sorting by title or by the last change shows "Hook" first, by the date added "Pot". |
| AC-OVR-10 | OVR-09 | Given a model and a group in Home, then the overview filtered by Home says "1 model and 1 group in Home". With the search "zzz", it says "No models match.". |
| AC-OVR-11 | OVR-11 | Given the page of a model, when "Rescan library" is chosen, then the same page is shown with the present files. Given the overview filtered by Home, it is still filtered by Home. |
| AC-OVR-12 | OVR-18 | Given a page longer than the window, when it is scrolled to the end, then the top bar is visible and works. When the link "Print details" is followed, the heading is visible below the bar. |
| AC-OVR-13 | OVR-17 | When "Add" is chosen, then the menu offers "Add model" and "Add folder". Esc and a click outside close it. |
| AC-OVR-14 | OVR-15, OVR-16 | Given the page of a model, then the top bar has "Overview" and the icons in the order of OVR-15, each with its name; "Add" is not there. |
| AC-OVR-15 | OVR-22 | Given the overview filtered by Home as a list, when its address is opened again, then the same is shown. |

## Decisions

- **What the user organizes comes first in the side bar,** what 3D Butler finds by itself comes last.
- **All keywords, but one of the file types:** keywords narrow the search down; a model rarely has all types of files.
- **The numbers in the side bar are those of the whole library,** so that they do not change with every click.
- **No filter by other creators:** the search finds them.

## Out of scope

- A shorter list of keywords in the side bar (OVR-20): only when a library has so many that the filters below move out of view.
- Finding several words in any order.

## Open questions

| ID | Found | Proposal |
|----|-------|----------|
| Q-443 | If the user types a search or changes the sorting, opens a model and goes "Back" in the browser, only the bare list of results appears: no top bar, no search field, no layout. Loading the page again helps. | "Back" shows the overview as it was left (OVR-22). |
| Q-444 | The side bar and "Rescan library" only know the page as it was loaded. After changing the sorting, selecting a filter sorts by title again. After typing a search or changing the sorting, "Rescan library" loses both. | Both use what is chosen at the moment (OVR-21, OVR-11). |
| Q-445 | If the last model loses a keyword while the overview is filtered by it, the next page still filters by it, but the side bar no longer shows it. "No models match." appears, even with "All models", and only "Overview" helps. The same can happen with file types and "Own creations". | What is selected stays in the side bar, with the number 0, until it is taken back. |
| Q-446 | After a rescan, "Show them" shows only the new models (ADD-09). When the user then searches, sorts or changes the view, all models are shown again; after searching or sorting, the page still says that it shows only the new ones. | The selection stays until "Show all models" is chosen. |
| Q-447 | The list shows the day of the last change in world time (UTC), the page of the model in local time. In Germany, a model changed at 00:30 has the day before in the list. | Local time in both. |
| Q-448 | An empty library says "0 models" and "No models match.", with empty headings in the side bar. | It says "There are no models yet." and names "Add"; headings without entries are left out. |
