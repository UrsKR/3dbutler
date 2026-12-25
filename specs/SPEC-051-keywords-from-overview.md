# SPEC-051: Keywords from the overview

- Status: Implemented (step 21, 2026-12-23; checked and approved by the user); KWO-08 (details page)
  added at the user's request 2026-12-23; KWO-09 (group cards say why they are not editable) added at the
  user's request 2026-12-23, built, checked and approved by the user
- Owner: (user)
- Related: SPEC-007 (keywords), SPEC-005 (overview), SPEC-014 (GRP-04)

## Purpose

Keywords are set on a model's page today (KEY-01 to KEY-04). Feedback from a user (2026-12-21): setting
keywords from the overview would be faster, e.g. by right-click on a card.

## User story

As a maker tagging many models, I want to add and remove keywords from the overview, so that I need not
open every model.

## Decisions

- Q-252: clicking a card's keywords opens the panel; no extra icon on every card. A card without keywords
  shows "Add keywords" only while the pointer is over the card or the button has the keyboard focus
  (user, 2026-12-23: option b).
- Q-253: several models at once later, in a deferred spec of its own, SPEC-057 (user, 2026-12-23).
- Q-254: not offered on group cards in this step (user, 2026-12-23).
- Q-289: each change is saved at once, without a Save button (user, 2026-12-23).
- Q-290: a card that no longer matches the filter stays until the next reload or filter change
  (user, 2026-12-23).

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| KWO-01 | On each model card of the overview (grid view) and each row (list view), the keywords are one button with the accessible name "Edit keywords of <title>"; a click on them, or Enter or Space, opens a small panel at the card with the model's keywords as chips with a remove button and an input with the suggestions of KEY-04; Enter or a comma adds a keyword, as on the edit page (KEY-02, KEY-03). A card or row without keywords shows "Add keywords" in muted text in their place while the pointer is over it or the button has the keyboard focus (Q-252). | Must |
| KWO-02 | Each change is saved at once, without a Save button, and the card shows the new keywords. A change made meanwhile elsewhere (MOD-09) is not overwritten: the panel says so and shows the current keywords. Nothing else of the model is changed (Q-289). | Must |
| KWO-03 | The button and the panel work with the keyboard: the button is reachable with Tab; Escape closes the panel and returns the focus to the button (as the Import menu, OVR-17). | Must |
| KWO-04 | Group cards do not offer the action (Q-254); their members' keywords are edited on the members' pages. | Must |
| KWO-05 | The overview keeps its filters, search and scroll position after a change. A card that no longer matches the filter after a change stays until the overview is reloaded or filtered again (Q-290). | Must |
| KWO-06 | Without JavaScript, the keywords stay plain text and no "Add keywords" is shown; keywords are edited on the model's edit page as today. | Should |
| KWO-07 | Several models at once: SPEC-057 (Q-253). | Deferred |
| KWO-09 | On a group card or row (KWO-04), the keywords show the tooltip "Keywords of a group come from its members; edit them on the members' pages." while the pointer is over them, and their background turns light red, as the editable keywords of a model turn light blue (user, 2026-12-23). A group without keywords shows nothing. | Must |
| KWO-08 | A model's details page offers the same one-click editing (user, 2026-12-23): its keywords are one button that opens the panel of KWO-01 to KWO-03. Category and subcategory, shown there as chips (CAT-11), stay outside the button and are changed by moving the model (CAT-04). A model without keywords shows "Add keywords" while the pointer is over the page's top block (title, category, keywords, information) or the button has the keyboard focus (as Q-252). | Must |

## Acceptance criteria

- **AC-1** (KWO-01, KWO-02, KWO-05): Given the overview filtered by "Home", when the user adds the keyword
  "kitchen" to the card "Lid rack", then the card shows "kitchen", the sidecar contains it, and the
  overview still shows "Home" at the same scroll position.
- **AC-2** (KWO-01): Given "Lid rack" with the keyword "gift", when the user removes it in the panel, then
  the card no longer shows it and the sidecar no longer contains it.
- **AC-7** (KWO-09): Given group "Gear Kit" with the member keyword "gears", when the pointer is over its keywords,
  then the tooltip says that they come from its members and the background is light red; no panel opens on a
  click.
- **AC-5** (KWO-01, Q-252): Given "Battery stand" without keywords, then its card shows no "Add keywords"
  until the pointer is over the card; clicking it opens the panel.
- **AC-3** (KWO-03): Given the overview, when the user tabs to "Edit keywords" of a card and presses Enter,
  then the panel opens with the focus in its input; Escape closes it and the focus is on the button again.
- **AC-4** (KWO-02): Given the sidecar of "Lid rack" changed by hand after the overview was opened, when
  the user opens the panel, then it shows the current keywords with a note that they were changed
  elsewhere; given a change by hand while the panel is open, when the user adds a keyword, then nothing is
  overwritten and the panel shows the current keywords with a message.

- **AC-6** (KWO-08): Given the details page of "Lid rack" in Home with the keyword "gift", when the user
  clicks "gift" and adds "kitchen", then the page shows "Home", "gift" and "kitchen" without reloading,
  and the sidecar contains both keywords; given "Battery stand" without keywords, "Add keywords" appears
  only while the pointer is over the page's top block.

## Considerations

- **The card:** only its picture and title are a link (to the model's page); the keyword chips are outside
  it, so they can become a button without a button inside a link. In the list view the keywords have a
  cell of their own.
- **Chips as a button:** today the chips do nothing when clicked, so no existing behaviour is lost.
- **Right-click** (as the feedback suggested) is not offered: it would replace the browser's own menu on
  the card (e.g. "Open in new tab") and cannot be seen or reached with the keyboard.
- **Saving at once** fits the panel's small size and needs no "unsaved changes" handling; the edit page
  keeps its Save button.

## Out of scope

- Renaming or merging keywords (exists on the Keywords page, KEY-05 and following).
- Editing other fields from the overview.

## Open questions

- None (Q-252 to Q-254, Q-289 and Q-290 answered; see Decisions).
