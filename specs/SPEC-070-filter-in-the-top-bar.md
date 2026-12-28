# SPEC-070: The filter in the top bar of the overview

- Status: Approved (user, 2026-12-28); roadmap step 26d, built in 1.4.20, waits for the user's check
- Owner: (user)
- Related: areas "Overview" (OVR-16, OVR-21, OVR-24, OVR-27 to OVR-33), "Categories" (DEP-02, TRL-01 to TRL-04, TRL-10)

## Purpose

The top bar of the filtered overview says what is shown, in the same words as the top bar of a model opened from there. So the user
recognizes the way back at once.

## User story

As a user who looks through my own creations, I want the top bar to read the same on the overview and on a model, so that I always
know where I am and where the way back leads.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| OVR-34 | If the overview is shown with a search or filter, its top bar continues "Overview" with the same entry as on a details page opened from there: "Overview / Own creations", with the same icons, chips and tags, "+ 2 more" and the tooltip (OVR-27, OVR-28, OVR-33). | Must |
| OVR-35 | If only a category is selected, the top bar shows its path: "Overview / Home / Kitchen", or "Overview / Uncategorized" (TRL-01). If nothing is selected, it shows only "Overview". | Must |
| OVR-36 | The last entry is what is shown now. It is therefore no link, and screen readers are told that it is the present page. The other levels of a category and "Overview" are links; "Overview" leads to all models. | Must |
| OVR-37 | While the user types a search, the top bar follows along with the results. | Must |
| OVR-38 | The rules of the trail apply here, too: one line, shortened entries, usable icons (TRL-03). If there is too little room for the levels of a category, only the last one is shown; the side bar has them all. | Must |
| OVR-39 | The line above the results only says how many models and groups are shown, also for a category: "2 models". The pen icon for the category (DEP-08) stays there. | Must |

## Acceptance criteria

- **AC-1** (OVR-34): Given the overview filtered by "Own creations", then the top bar reads "Overview / Own creations" with the
  hammer. When "Hook" is opened, then the top bar reads the same.
- **AC-2** (OVR-34, OVR-37): Given the keyword "wall" is selected, when "hook" is typed, then the top bar changes from the blue chip
  "wall" to "hook + 1 more" with the looking glass. When the text is deleted, then it shows "wall" again.
- **AC-3** (OVR-35, OVR-36): Given the overview filtered by Home / Kitchen, then the top bar reads "Overview / Home / Kitchen"; "Home"
  leads to the overview filtered by Home, and "Kitchen" is no link.
- **AC-4** (OVR-35, OVR-36): Given a search and a keyword are selected, when "Overview" is chosen in the top bar, then all models are
  shown, and the top bar has no further entry.
- **AC-5** (OVR-38): Given a keyword of 80 characters and a narrow window, then the top bar stays on one line, and "Add" and the icons
  can be used.
- **AC-6** (OVR-39): Given the overview filtered by Home / Kitchen, then the line above the results reads "2 models" and has the pen
  icon with the tooltip "Rename or move Home / Kitchen".

## Decisions

- **The top bar of the overview reads like that of a model opened from there** (user, 2026-12-28), also if only a category is
  selected (Q-517). So the line above the results does not repeat the category (user, 2026-12-28).

## Out of scope

- Taking back a single filter in the top bar: this stays in the side bar (OVR-21).

## Open questions

None. Q-517 was answered by the user (2026-12-28); see `specs/open-questions.md`.
