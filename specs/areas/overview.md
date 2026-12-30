# Overview

- Status: Implemented (approved by the user 2026-12-26; the corrections of Q-443 to Q-448 are in version 1.4.6; the way
  back to the results in 1.4.18, the selection in the top bar in 1.4.20, the pens in the side bar in 1.4.21,
  the yellow categories there in 1.5.1)
- Replaces: SPEC-005, SPEC-068, SPEC-070, the pens in the side bar of SPEC-071 and the overview's part of SPEC-018, SPEC-031 and SPEC-059
- Based on: editing in place (`editing-in-place.md`)
- Related: categories (DEP-02, DEP-03, DEP-05, TRL-01 to TRL-10); keywords; groups (GRP-04); file types (FIL-02); adding and importing (ADD-09);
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
| OVR-07 | In the view "List", every entry is a row, which also shows its supported file types and the day of the last change of its details, in local time as on its page. The view is remembered; it is "Grid" at first. | Must |
| OWN-05 | A model whose creator is "Own creation" has a small hammer behind its title, with this text as tooltip. A group has it if one of its members does. | Should |
| OVR-12 | An entry without a thumbnail has a neutral picture. While thumbnails are made, the page is shown already and can be used. | Must |

### Finding

| ID | Requirement | Priority |
|----|-------------|----------|
| OVR-04 | The search finds text in title, creator, description, keywords and category (DEP-05), also in the middle of a word and ignoring case. Several words are searched for as typed, not one by one. The result changes while typing. | Must |
| OVR-19 | The side bar offers the filters in this order: categories (DEP-02), keywords, creator, file types. Behind each is the number of its entries in the whole library, whatever is selected. | Must |
| OVR-40 | In the side bar, a pen icon behind the heading "Categories" leads to the Categories page (DEP-23) and one behind "Keywords" to the Keywords page (KEY-05), with the tooltips "Manage categories" and "Manage keywords". Each is only there if there is something to manage. | Must |
| OVR-41 | A category in the side bar turns yellow under the pointer, as a category does elsewhere (INE-04). The selected one stays blue, as everything that is selected. | Must |
| OVR-05 | Several keywords can be selected; an entry must have all of them. | Must |
| OVR-08 | Several file types can be selected; an entry must have a file of at least one of them, also in a sub-folder. Offered are the types of FIL-02 that occur in the library. | Must |
| OWN-04 | "Creator" offers only "Own creations", and only if there are any. | Must |
| OVR-21 | Search and all filters work together: an entry must match each of them. Selecting one keeps the others, the search text and the sorting. A second click on a keyword, a file type or "Own creations" takes it back; "All models" takes back the category. | Must |
| OVR-23 | A selected keyword, file type or "Own creations" stays in the side bar until it is taken back, also if no entry has it any more; its number is then 0. | Must |
| OVR-24 | "Show them" in the message after a rescan (ADD-09) shows only the new models. This stays while the user searches, filters, sorts or changes the view, until "Show all models" is chosen. | Must |
| OVR-06 | The entries are sorted by title, by the date added or by the date of the last change of their details, the latest first. At first, it is the title. | Should |
| OVR-09 | Above the entries, the page says how many there are, e.g. "12 models and 1 group". If none matches, it says "No models match.". | Should |
| OVR-25 | If the library has no models, the page says "There are no models yet." and names "Add", or offers to adopt the models that are there (SET-40; for a library with models, see SET-47). The side bar has no headings for keywords and file types that do not exist. | Should |
| OVR-22 | Search, filters, sorting and view are in the address of the page, so that a bookmark or "Back" shows the same again. | Should |

### The top bar

| ID | Requirement | Priority |
|----|-------------|----------|
| OVR-18 | The top bar is on every page and stays visible while the page scrolls. What is jumped to or gets the focus is not hidden below it. | Must |
| OVR-16 | On its left are "3D Butler" and "Overview", which lead to the overview without search and filters. On the overview, "Overview" is marked as the present page as long as nothing is selected (OVR-36). | Must |
| OVR-15 | On its right are icons, ordered by how much they interrupt: "Open in browser", only in the window of 3D Butler, "Rescan library", "Settings" and "Quit 3D Butler". Each has its name as tooltip and for screen readers. | Must |
| OVR-17 | On the overview, "Add" is in front of them. It opens a menu with "Add model" and "Add folder / archive". The menu works with the keyboard and closes with Esc or a click outside. | Must |
| OVR-11 | "Rescan library" reads the whole library again (ADD-01) and then shows the same page, on the overview with the same search, filters and sorting. | Should |

### What is selected, in the top bar

| ID | Requirement | Priority |
|----|-------------|----------|
| OVR-34 | If the overview is shown with a search or filter, its top bar continues "Overview" with the same entry as on a details page opened from there: "Overview / Own creations", with the same icons, chips and tags, "+ 2 more" and the tooltip (OVR-27, OVR-28, OVR-33). | Must |
| OVR-35 | If only a category is selected, the top bar shows its path: "Overview / Home / Kitchen", or "Overview / Uncategorized" (TRL-01). If nothing is selected, it shows only "Overview". | Must |
| OVR-36 | The last entry is what is shown now. It is therefore no link, and screen readers are told that it is the present page. The other levels of a category and "Overview" are links; "Overview" leads to all models. | Must |
| OVR-37 | While the user types a search, the top bar follows along with the results. | Must |
| OVR-38 | The rules of the trail apply here, too: one line, shortened entries, usable icons (TRL-03). If there is too little room for the levels of a category, only the last one is shown; the side bar has them all. | Must |

### Back to the results

A **pure category path** is a trail with nothing but levels of the category and, for a member, its group: "Overview / Home / Kitchen".

| ID | Requirement | Priority |
|----|-------------|----------|
| OVR-27 | If a details page was opened from an overview with a search or filter, the trail in the top bar (TRL-01) names it in place of the category: "Overview / Own creations". The entry leads to the overview with the same search, filters, sorting and view. For a member, its group stays the last entry (TRL-02): "Overview / Own creations / Shelf". | Must |
| OVR-28 | Whatever is not part of a pure category path shows what kind of thing it is, as elsewhere in 3D Butler: a keyword is a blue chip, a file type a small outlined tag as in the view "List", "Own creations" has the hammer in front, a search the looking glass, and the new models of a rescan, "New models", the icon of "Rescan library". Screen readers get the kind as a word, e.g. "Search: hook". | Must |
| OVR-33 | If several are selected, the trail shows the first in the order search, keywords, creator, file types, and how many more there are: "hook + 2 more", with the looking glass in front. The tooltip names them all with their kind, and the category if one was selected. | Must |
| OVR-29 | If only a category was selected, or nothing, the trail is the pure category path (TRL-01). | Must |
| OVR-30 | The entry stays while the user goes on from one details page to another, e.g. from a group to a member, and also after editing. After the overview was opened without search and filters, the trail is the pure category path again. Every window and every tab of the browser has its own. | Must |
| OVR-31 | After following the entry, the model or group that was open last is in view, if it is still among the results. | Should |
| OVR-32 | The entry follows the rules of the trail: it is shortened if there is not enough room (TRL-03) and marked under the pointer (TRL-10). Without JavaScript, the trail shows the category. | Must |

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
| AC-OVR-08 | OVR-21, OVR-19 | Given "clip" is typed and the entries are sorted by date added, when the category "Home" is selected, then only entries in Home that match "clip" are shown, search text and sorting are the same, and the numbers in the side bar have not changed. |
| AC-OVR-09 | OVR-06 | Given "Hook", added first and changed last, and "Pot", then sorting by title or by the last change shows "Hook" first, by the date added "Pot". |
| AC-OVR-10 | OVR-09 | Given a model and a group in Home, then the overview filtered by Home says "1 model and 1 group". With the search "zzz", it says "No models match.". |
| AC-OVR-11 | OVR-11 | Given the page of a model, when "Rescan library" is chosen, then the same page is shown with the present files. Given the overview is filtered by Home, "hook" is typed and the entries are sorted by date added, then all three are the same afterwards. |
| AC-OVR-12 | OVR-18 | Given a page longer than the window, when it is scrolled to the end, then the top bar is visible and works. When the link "Print details" is followed, the heading is visible below the bar. |
| AC-OVR-13 | OVR-17 | When "Add" is chosen, then the menu offers "Add model" and "Add folder / archive". Esc and a click outside close it. |
| AC-OVR-14 | OVR-15, OVR-16 | Given the page of a model, then the top bar has "Overview" and the icons in the order of OVR-15, each with its name; "Add" is not there. |
| AC-OVR-15 | OVR-22 | Given the overview filtered by Home as a list, when its address is opened again, then the same is shown. Given "hook" was typed and a model opened, when the user goes back in the browser, then the whole overview is shown, with "hook" in the search field and its result. |
| AC-OVR-16 | OVR-21 | Given the overview is filtered by "Straße", then it is marked in the side bar, and a click on it removes the filter. |
| AC-OVR-17 | OVR-23 | Given the overview is filtered by "gift", when the last model loses this keyword and a category is selected, then the side bar still has "gift 0", and a click on it removes the filter. |
| AC-OVR-18 | OVR-24 | Given a rescan has adopted "New hook" and "New pot", when "Show them" is chosen and "hook" is typed, then only "New hook" is shown. "Show all models" shows all. |
| AC-OVR-19 | OVR-07 | Given a model that was changed at 00:30 in Germany, then the list and its page show the same day. |
| AC-OVR-20 | OVR-25 | Given an empty library, then the overview says "There are no models yet.", and not "No models match.". |
| AC-OVR-21 | OVR-27 | Given the overview filtered by "Own creations", sorted by date added, when "Hook" is opened, then the top bar reads "Overview / Own creations", and the category is still shown in front of the keywords. "Own creations" leads to the overview with the same filter and sorting. |
| AC-OVR-22 | OVR-28, OVR-33 | Given "hook" is typed, and "wall" and "Own creations" are selected, when "Hook" is opened, then the trail reads "Overview / hook + 2 more" with the looking glass in front of "hook", and the tooltip names all three with their kind. |
| AC-OVR-23 | OVR-29 | Given the overview filtered by Home only, or not at all, when "Hook" is opened, then the trail reads "Overview / Home / Kitchen". |
| AC-OVR-24 | OVR-27, OVR-30 | Given the overview filtered by "Own creations", when "Shelf" and then "Peg" are opened and the title of "Peg" is changed, then the trail reads "Overview / Own creations / Shelf". When "Overview" and then "Peg" are opened, it reads "Overview / Home / Shelf". |
| AC-OVR-25 | OVR-30 | Given a tab filtered by "Own creations" and one that is not filtered, when "Hook" is opened in both, then only the first has "Own creations" in the trail. |
| AC-OVR-26 | OVR-31 | Given 200 results, when the last one is opened and the entry is followed, then its card is visible. |
| AC-OVR-27 | OVR-32 | Given a keyword of 80 characters and a narrow window, then the top bar stays on one line, and its icons can be used. |
| AC-OVR-28 | OVR-28 | When "Hook" is opened from the overview filtered by "wall", by STL, by "Own creations" or by the search "hook", then the trail shows a blue chip "wall", an outlined tag "STL", "Own creations" with the hammer, or "hook" with the looking glass. Given a category "wall", then its entry in a pure category path has neither chip nor icon. |
| AC-OVR-29 | OVR-34 | Given the overview filtered by "Own creations", then the top bar reads "Overview / Own creations" with the hammer. When "Hook" is opened, then the top bar reads the same. |
| AC-OVR-30 | OVR-34, OVR-37 | Given the keyword "wall" is selected, when "hook" is typed, then the top bar changes from the blue chip "wall" to "hook + 1 more" with the looking glass. When the text is deleted, then it shows "wall" again. |
| AC-OVR-31 | OVR-35, OVR-36 | Given the overview filtered by Home / Kitchen, then the top bar reads "Overview / Home / Kitchen"; "Home" leads to the overview filtered by Home, and "Kitchen" is no link. |
| AC-OVR-32 | OVR-35, OVR-36 | Given a search and a keyword are selected, when "Overview" is chosen in the top bar, then all models are shown, and the top bar has no further entry. |
| AC-OVR-33 | OVR-38 | Given a keyword of 80 characters and a narrow window, then the top bar stays on one line, and "Add" and the icons can be used. |
| AC-OVR-34 | OVR-40 | Given a library with categories and keywords, then the pen behind "Categories" leads to the Categories page and the one behind "Keywords" to the Keywords page. Given a library without keywords, then there is no pen for them. |
| AC-OVR-35 | OVR-41 | Given "Home" is not selected, when the pointer is over it in the side bar, then it turns yellow. Given it is selected, then it is blue, also under the pointer. |

For AC-OVR-21 to AC-OVR-33, the library has "Hook" in Home / Kitchen, an own creation with the keyword "wall", and the group "Shelf"
in Home with the member "Peg", an own creation, too.

## Decisions

- **What the user organizes comes first in the side bar,** what 3D Butler finds by itself comes last.
- **All keywords, but one of the file types:** keywords narrow the search down; a model rarely has all types of files.
- **The numbers in the side bar are those of the whole library,** so that they do not change with every click.
- **No filter by other creators:** the search finds them.
- **The search finds neither file names nor part names.**
- **The filter is an entry of the trail, not a link of its own or a general "Back"** (user, 2026-12-28). It says where it leads.
- **The top bar of the overview reads like that of a model opened from there** (user, 2026-12-28), also if only a category is
  selected (Q-517). So the line above the entries does not repeat the category.
- **It takes the place of the category** instead of standing in front of it. "Overview / Own creations / Home / Kitchen" would look as
  if "Home" led to the own creations in Home. The category itself is still on the page (TRL-05).
- **What is not a category shows its kind** (user, 2026-12-28), since "Overview / wall" alone could be a category, a keyword or a search.
- **A file type is no blue chip here,** although it is one in the side bar: there, the heading tells it apart from a keyword.
- **A search has the looking glass and no quotation marks,** as one sign is enough.
- **The overview scrolls to the model that was open last** (user, 2026-12-28), since a long list would start from the top each time.

## Out of scope

- Taking back a single filter in the top bar: this stays in the side bar (OVR-21).
- A link back to the results on other pages, e.g. "Keywords", splitting or the list of folders to import.
- Opening the next or previous result directly from a details page.
- A shorter list of keywords in the side bar (OVR-20): only when a library has so many that the filters below move out of view.
- Finding several words in any order: to be considered later (user, 2026-12-26; see `specs/deferred.md`).

## Open questions

None. Q-443 to Q-448, Q-512, Q-513 and Q-517 were answered by the user (2026-12-26, 2026-12-28); see `specs/open-questions.md`.
