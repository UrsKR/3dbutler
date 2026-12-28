# SPEC-068: Back to the search results or filter

- Status: Approved (user, 2026-12-28); roadmap step 26b, built in 1.4.18, waits for the user's check
- Owner: (user)
- Related: areas "Overview" (OVR-16, OVR-21, OVR-22, OVR-24), "Categories" (TRL-01 to TRL-04, TRL-08), "Settings, start, window"
  (the window has no "Back")

## Purpose

A user who has filtered the overview, e.g. by "Own creations", and opens a model finds the way back to what they had found. Today, the
top bar of the model only leads to the whole overview or to the category of the model, and the window of 3D Butler has no "Back" as
a browser does.

## User story

As a user who looks through my own creations one after the other, I want to return from a model to the filtered overview, so that I
need not set the filter again for every model.

## Terms

- **Pure category path:** the trail as it is today, "Overview / Home / Kitchen", with nothing but levels of the category and, for a
  member, its group.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| OVR-27 | If a details page was opened from an overview with a search or filter, the trail in the top bar names it in place of the category: "Overview / Own creations". The entry leads to the overview with the same search, filters, sorting and view. For a member, its group stays the last entry (TRL-02): "Overview / Own creations / Shelf". | Must |
| OVR-28 | Whatever is not part of a pure category path shows what kind of thing it is, as elsewhere in 3D Butler: a keyword is a blue chip, a file type a small outlined tag as in the view "List", "Own creations" has the hammer in front, a search the looking glass, and the new models of a rescan, "New models", the icon of "Rescan library". Screen readers get the kind as a word, e.g. "Search: hook". | Must |
| OVR-33 | If several are selected, the trail shows the first in the order search, keywords, creator, file types, and how many more there are: "hook + 2 more", with the looking glass in front. The tooltip names them all with their kind, and the category if one was selected. | Must |
| OVR-29 | If only a category was selected, or nothing, the trail is the pure category path (TRL-01). | Must |
| OVR-30 | The entry stays while the user goes on from one details page to another, e.g. from a group to a member, and also after editing. After the overview was opened without search and filters, the trail is the pure category path again. Every window and every tab of the browser has its own. | Must |
| OVR-31 | After following the entry, the model or group that was open last is in view, if it is still among the results. | Should |
| OVR-32 | The entry follows the rules of the trail: it is shortened if there is not enough room (TRL-03) and marked under the pointer (TRL-10). Without JavaScript, the trail shows the category. | Must |

## Acceptance criteria

In all of them, the library has "Hook" in Home / Kitchen, an own creation with the keyword "wall", and the group "Shelf" in Home
with the member "Peg", an own creation, too.

- **AC-1** (OVR-27): Given the overview filtered by "Own creations", sorted by date added, when "Hook" is opened, then the top bar
  reads "Overview / Own creations", and the category is still shown in front of the keywords. "Own creations" leads to the overview
  with the same filter and sorting.
- **AC-2** (OVR-28, OVR-33): Given "hook" is typed, and "wall" and "Own creations" are selected, when "Hook" is opened, then the trail
  reads "Overview / hook + 2 more" with the looking glass in front of "hook", and the tooltip names all three with their kind.
- **AC-3** (OVR-29): Given the overview filtered by Home only, or not at all, when "Hook" is opened, then the trail reads
  "Overview / Home / Kitchen".
- **AC-4** (OVR-27, OVR-30): Given the overview filtered by "Own creations", when "Shelf" and then "Peg" are opened and the title of
  "Peg" is changed, then the trail reads "Overview / Own creations / Shelf". When "Overview" and then "Peg" are opened, it reads
  "Overview / Home / Shelf".
- **AC-5** (OVR-30): Given a tab filtered by "Own creations" and one that is not filtered, when "Hook" is opened in both, then only
  the first has "Own creations" in the trail.
- **AC-6** (OVR-31): Given 200 results, when the last one is opened and the entry is followed, then its card is visible.
- **AC-7** (OVR-32): Given a keyword of 80 characters and a narrow window, then the top bar stays on one line, and its icons can be
  used.
- **AC-8** (OVR-28): When "Hook" is opened from the overview filtered by "wall", by STL, by "Own creations" or by the search "hook", then
  the trail shows a blue chip "wall", an outlined tag "STL", "Own creations" with the hammer, or "hook" with the looking glass. Given a
  category "wall", then its entry in a pure category path has neither chip nor icon.

## Decisions

- **The filter is an entry of the trail, not a link of its own or a general "Back"** (user, 2026-12-28). It says where it leads.
- **It takes the place of the category** instead of standing in front of it. "Overview / Own creations / Home / Kitchen" would look as
  if "Home" led to the own creations in Home. The category itself is still on the page (TRL-05).
- **What is not a category shows its kind** (user, 2026-12-28), since "Overview / wall" alone could be a category, a keyword or a search.
- **A file type is no blue chip here,** although it is one in the side bar: there, the heading tells it apart from a keyword.
- **A search has the looking glass and no quotation marks,** as one sign is enough.
- **The overview scrolls to the model that was open last** (user, 2026-12-28), since a long list would start from the top each time.

## Out of scope

- The top bar of the filtered overview itself: to be discussed after this step, in a spec of its own (Q-516; user, 2026-12-28).
- A link back on other pages, e.g. "Keywords", splitting or the list of folders to import.
- Opening the next or previous result directly from a details page.

## Open questions

None. Q-512 and Q-513 were answered by the user (2026-12-28); see `specs/open-questions.md`.
