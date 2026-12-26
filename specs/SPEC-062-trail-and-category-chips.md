# SPEC-062: Navigation trail and category chips

- Status: Implemented (roadmap step 24, version 1.3.0; done and checked by the user 2026-12-26). Approved (2026-12-26; TRL-05, TRL-09, TRL-10 changed and TRL-12 added by the user the same day)
- Owner: (user)
- Related: SPEC-005 (OVR-16, OVR-18, top bar), SPEC-048 (DEP-05, DEP-16, DEP-21, category on the details page),
  SPEC-051 (KWO-08, keywords button), SPEC-017 (CAT-11, category chips), SPEC-035 (MEM-03, member of a group),
  SPEC-060 (SPL-15, split icon)

## Purpose

On the details page of a model or group, the category is shown twice: as links with a pen icon below the title, and as
yellow chips next to the keywords. The links are navigation, but stand apart from "Overview" in the top bar; the chips
look like the keywords next to them, but do nothing when clicked. Each gets one purpose: the way back is in the top
bar, and the category next to the keywords is changed with a click (user, 2026-12-26).

## User story

As a user, I want to find all navigation in one place and to change category and keywords in the same way, so that I
do not have to learn two of each.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| TRL-01 | On the details page of a model or group, the top bar continues "Overview" with a link per level of its category: "Overview / Home / Kitchen / Drawers". A level leads to the overview filtered to it, as the links below the title do today (DEP-05). Without a category: "Overview / Uncategorized" (DEP-03). | Must |
| TRL-02 | For a member of a group, the group follows as the last entry and leads to the group's page: "Overview / Home / Slatwall / Shelf". "Member of ..." below the title is removed (Q-372). | Must |
| TRL-03 | The trail stays on one line. If there is not enough room, the levels are shortened with "..." and have their full name as tooltip; the icons on the right stay usable (Q-375). | Must |
| TRL-04 | The trail is a navigation landmark with a name of its own for screen readers; the separators are not read out. | Must |
| TRL-05 | The category of a model or group, in front of its keywords, is one button, as the keywords are (KWO-08), with the accessible name "Change category of <title>". It opens the panel of DEP-14 to DEP-16 below it, with the whole path and unchanged rules, including "Leave group" for a member. It is shown as a path in plain text ("Home / Slatwall"), as on the overview's cards, not as chips, so that it cannot be taken for keywords; it stays on the line of the keywords and has the tooltip "Change category" (first yellow chips; changed by the user, 2026-12-26). | Must |
| TRL-06 | Without a category, "Add category" is shown while the pointer is over the place or the button has the focus, as "Add keywords" is. | Must |
| TRL-07 | The line with the category links and its pen icon is removed. The icons "Add to a group" / "Change group" and "Split into models" move next to the edit icon at the title, a little smaller than it, since editing is the most frequent of the three (Q-373). Since step 25c there is no edit icon at the title; the trash icon is the last one there (SPEC-063 INE-10, INE-11). | Must |
| TRL-08 | Without JavaScript the category is plain text; the trail works. | Should |
| TRL-09 | While the pointer is over the category, or its panel is open, its place is highlighted in yellow, as the keywords' place is in blue, with a gray hairline around it, since the yellow alone hardly stands out from the background; nothing moves when it appears. The blue highlight of the keywords gets the same hairline; the red one of a group's keywords (KWO-09) gets a dashed one, so that it does not look as if it could be clicked (user, 2026-12-26). The category on the overview's cards and rows (DEP-19) is highlighted in the same way (user, 2026-12-26). | Must |
| TRL-10 | "Overview" and each entry of the trail are blue and underlined while the pointer is over them or they have the focus (user, 2026-12-26). | Must |
| TRL-11 | "Leave group" in the category panel is shown in red, as a warning; saving stays possible (user, 2026-12-26). | Must |
| TRL-12 | The Keywords page lists keywords only, and the edit page of a model shows only its keywords in the keyword field. Categories can neither be renamed nor removed there; the overview filters by them. Replaces CAT-11 (user, 2026-12-26; settles Q-305). | Must |

## Acceptance criteria

- **AC-1** (TRL-01): Given model "Hook" in `Home/Slatwall/`, its page shows "Overview / Home / Slatwall" in the top bar;
  "Home" leads to the overview filtered to Home.
- **AC-2** (TRL-02): Given member "Cloud" of group "Shelf" in `Home/Slatwall/`, its page shows "Overview / Home / Slatwall /
  Shelf"; "Shelf" leads to the group's page.
- **AC-3** (TRL-05): Given "Hook", when the user clicks its category "Home / Slatwall" and saves the path "Workshop", then the model is
  moved, and trail and category show "Workshop".
- **AC-4** (TRL-05): Given group "Shelf", its category moves it with all members; the members' keywords next to them stay
  without a panel (KWO-09).
- **AC-5** (TRL-01, TRL-06): Given a model directly in the library folder, the trail shows "Overview / Uncategorized", and
  "Add category" appears at the place of the category on hover or focus.
- **AC-6** (TRL-03): Given a path of six long levels in a narrow window, the top bar keeps its height and all its icons.
- **AC-7** (TRL-07): Neither page has a pen icon for the category; the edit icon is unchanged.
- **AC-8** (TRL-09, TRL-10): Given "Hook", the place of its category turns yellow with a gray line under the pointer; "Home"
  and "Overview" in the top bar turn blue and underlined; the place of its keywords gets the same gray line.
- **AC-9** (TRL-11): Given member "Cloud", when the path "Workshop" is typed, "Leave group" is red and "Save" is
  available; for the model "Hook", "Move" is not red.
- **AC-10** (TRL-12): Given "Hook" in `Home/Slatwall/` with the keyword "wall", the Keywords page lists "wall" and neither
  "Home" nor "Home / Slatwall"; its edit page has "wall" as the only chip.

## Out of scope

- The trail on other pages, e.g. the edit page (Q-374).
- Changing the category on the edit page.

## Open questions

None. Q-372 to Q-375 are answered (user, 2026-12-26); see `specs/open-questions.md`.
