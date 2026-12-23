# SPEC-051: Keywords from the overview

- Status: Draft (roadmap step 21; user, 2026-12-21)
- Owner: (user)
- Related: SPEC-007 (keywords), SPEC-005 (overview), SPEC-014 (GRP-04)

## Purpose

Keywords are set on a model's page today (KEY-01 to KEY-04). Feedback from a user (2026-12-21): setting
keywords from the overview would be faster, e.g. by right-click on a card.

## User story

As a maker tagging many models, I want to add and remove keywords from the overview, so that I need not
open every model.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| KWO-01 | From a card of the overview, the user can add and remove keywords of that model, with the autocomplete of KEY-02. How it opens: Q-252. | Must |
| KWO-02 | Several models can be selected and get or lose a keyword together: Q-253. | Should |
| KWO-03 | The action can be used with the keyboard, not only with the mouse, as the Import menu (OVR-17). | Must |
| KWO-04 | Groups: Q-254. | Must |
| KWO-05 | The overview keeps its filters, search and scroll position after the change. | Must |

## Acceptance criteria (draft)

- **AC-1** (KWO-01, KWO-05): Given the overview filtered by "Home", when the user adds the keyword "kitchen"
  to a card, then the card shows it and the overview still shows "Home".

## Out of scope

- Renaming or merging keywords (exists on the Keywords page, KEY-05 and following).

## Open questions

- Q-252: how does it open: right-click on a card (a menu of 3D Butler's own; the browser's menu would be
  replaced there), a small keyword icon on each card, or both?
- Q-253: selecting several cards (checkboxes in a selection mode) for keywords in bulk: now or later?
- Q-254: on a group's card: keywords of the group's own record, of all members, or not offered (a group
  card shows its members' keywords, GRP-04)?
