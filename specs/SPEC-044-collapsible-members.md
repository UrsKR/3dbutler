# SPEC-044: Collapsible member sections on the group page

- Status: Draft (user, 2026-12-19; scheduled at the end of the roadmap)
- Owner: (user)
- Related: SPEC-014 (GRP-13, the group's details page), SPEC-035 (MEM-05, the members' heading)

## Purpose

The details page of a group lists one section per member with all its files (GRP-13). Groups with many
members or many files make the page long. Collapsing member sections lets the user see the members at a
glance and open only the ones of interest.

## User story

As a collector, I want to collapse the member sections of a group page, so that I can find a member
quickly in a group with many members or files.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| COL-01 | Each member section on the group page can be collapsed and expanded with a control in its heading (mouse and keyboard; announced as expanded or collapsed to assistive technology). The member's title stays a link to its page. | Must |
| COL-02 | A collapsed section shows the member's title and the number of its files (e.g. "12 files", NFR-11); the file table is hidden. | Must |
| COL-03 | When the page opens, every member section is expanded (Q-204). | Must |
| COL-04 | The members' heading offers "Collapse all" and "Expand all" (Q-205). | Should |
| COL-05 | The expanded or collapsed state of each member is remembered in the browser per group, so that it survives reloads such as choosing a file for the 3D view (`?preview=`). Nothing is written into the library or the records (Q-206). | Should |
| COL-06 | Without JavaScript, the sections can still be collapsed and expanded one by one (COL-04 and COL-05 then do not apply). | Should |

## Acceptance criteria

- **AC-1** (COL-01, COL-02): Given a group with the members "Core" (3 files) and "Gear Set" (1 file),
  when the user collapses "Core", then its file table is hidden, its heading shows "Core" and "3 files",
  and the section "Gear Set" is unchanged.
- **AC-2** (COL-01): Given a collapsed member, when the user clicks its title, then the member's page
  opens; when the user uses the control instead, the section expands.
- **AC-3** (COL-03): Given a group page opened for the first time, then all member sections are expanded.
- **AC-4** (COL-04): Given three members, when the user chooses "Collapse all", then all three are
  collapsed; "Expand all" expands them again.
- **AC-5** (COL-05): Given "Core" collapsed, when the user previews a file of another member (the page
  reloads), then "Core" is still collapsed.

## Considerations

- **Simple implementation:** the browser's own disclosure element (`<details>` with `<summary>`) gives
  COL-01, COL-02 and COL-06 without script; a little script gives COL-04 and COL-05.
- **Remembering (Q-206):** state kept in the browser applies to that browser only; with the own window
  of SPEC-039 it is kept by the window's web view (to verify in step 10).

## Out of scope

- Collapsing the group's own files or the sections of a model's file list.
- Reordering members.

## Open questions

- Q-204: Initial state: all expanded (as today), all collapsed, or collapsed above a number of members?
  Proposal: all expanded.
- Q-205: "Collapse all" and "Expand all"? Proposal: yes.
- Q-206: Remember the state per group in the browser? Proposal: yes; without it, every preview click
  (which reloads the page) would expand everything again.
