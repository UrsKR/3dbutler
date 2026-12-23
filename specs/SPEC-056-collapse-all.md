# SPEC-056: "Collapse all" and "Expand all" on the group page

- Status: Deferred (user, 2026-12-23: removed from step 15, probably not needed)
- Owner: (user)
- Related: SPEC-044 (COL-01, COL-05, COL-06; this was COL-04 there, Q-205)

## Purpose

Collapse or expand all member sections of a group page at once, instead of one by one (SPEC-044).

## User story

As a collector, I want to collapse all members of a large group with one action, so that I see the
member list at a glance and then open only the members of interest.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| CAL-01 | The members' heading on the group page offers "Collapse all" and "Expand all". | Deferred |
| CAL-02 | The result is remembered like a change to a single member (SPEC-044 COL-05). | Deferred |
| CAL-03 | Without JavaScript, the actions are not shown (SPEC-044 COL-06). | Deferred |

## Acceptance criteria

- **AC-1** (CAL-01): Given three members, when the user chooses "Collapse all", then all three are
  collapsed; "Expand all" expands them again.
- **AC-2** (CAL-02): Given "Collapse all" was chosen, when the page is reloaded, then all members are
  still collapsed.

## Considerations

- **Built once and removed (step 15, 2026-12-23):** two small buttons under the members' heading. The
  user was not happy with them; a new attempt should first settle their look and place.
- **Remembering:** the state has to be saved when the button is used, not from the members' toggle
  events, which can arrive after the page is left (found in step 15).
- **File sections of a model page** (SPEC-044 COL-07) had no such actions; a model has at most three
  sections by type.

## Out of scope

- Everything SPEC-044 covers.

## Open questions

- None yet; to settle when the spec is taken up: look and place of the actions.
