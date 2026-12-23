# SPEC-044: Collapsible sections on the group and model pages

- Status: Implemented (step 15, 2026-12-23; checked and approved by the user; COL-04 moved to SPEC-056, Deferred)
- Owner: (user)
- Related: SPEC-014 (GRP-13, the group's details page), SPEC-035 (MEM-05, the members' heading),
  SPEC-006 (DET-04, the model's file list grouped by type), SPEC-027 (PRT-03, grouped by part)

## Purpose

The details page of a group lists one section per member with all its files (GRP-13). Groups with many
members or many files make the page long. Collapsing member sections lets the user see the members at a
glance and open only the ones of interest. In the same way, the sections of a model's file list (by type:
CAD, printable, other; or by part) can be collapsed, so that the files of interest are seen at a glance.

## User story

As a collector, I want to collapse the member sections of a group page, so that I can find a member
quickly in a group with many members or files.

As a collector, I want to collapse sections of a model's file list, for example the other files, so that
the files I work with are seen at a glance.

## Decisions

- Q-204: when the page opens, every member section is expanded (user, 2026-12-23).
- Q-205: "Collapse all" and "Expand all" were offered (user, 2026-12-23); after trying them in step 15,
  the user removed them and moved them to SPEC-056, Deferred (user, 2026-12-23).
- Q-206: the state of each member is remembered: if the user collapsed two members and left a third
  open, the group page looks the same when the user comes back (user, 2026-12-23).
- Q-279: the sections of a model's file list are added to this spec (step 15) (user, 2026-12-23).
- Q-280: on the model page, both groupings (by type and by part) can be collapsed; the file tables of the
  group page stay without sections (user, 2026-12-23).
- Q-281: the state of the file sections is remembered per model (user, 2026-12-23).
- Q-282: when a model page opens for the first time, all file sections are expanded (user, 2026-12-23).

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| COL-01 | Each member section on the group page can be collapsed and expanded with a control in its heading (mouse and keyboard; announced as expanded or collapsed to assistive technology). The member's title stays a link to its page. | Must |
| COL-02 | A collapsed section shows the member's title and the number of its files (e.g. "12 files", NFR-11); the file table is hidden. | Must |
| COL-03 | When a group page opens for the first time, every member section is expanded (Q-204). Afterwards the remembered state applies (COL-05); a member without a remembered state, e.g. one added later, is expanded. | Must |
| COL-04 | Moved to SPEC-056 ("Collapse all" and "Expand all"), Deferred (user, 2026-12-23). | Withdrawn |
| COL-05 | The expanded or collapsed state of each member is remembered in the browser per group, so that it survives reloads such as choosing a file for the 3D view (`?preview=`), leaving the page and coming back later, and restarting 3D Butler. Nothing is written into the library or the records (Q-206). | Should |
| COL-06 | Without JavaScript, the member sections can still be collapsed and expanded one by one (COL-05 then does not apply). | Should |
| COL-07 | On a model's page, each section of the file list (grouped by type or by part) can be collapsed and expanded with a control in its heading row (mouse and keyboard; announced as expanded or collapsed to assistive technology). A collapsed section shows only its heading row with the name and the number of files (e.g. "CAD · 3"). | Must |
| COL-08 | When a model page opens for the first time, every file section is expanded (Q-282). The state of each section is remembered in the browser per model and grouping, in the same way as COL-05 (reloads, coming back later, restarts); a section without a remembered state is expanded (Q-281). | Should |
| COL-09 | Without JavaScript, the file sections are shown expanded and offer no control. | Must |

## Acceptance criteria

- **AC-1** (COL-01, COL-02): Given a group with the members "Core" (3 files) and "Gear Set" (1 file),
  when the user collapses "Core", then its file table is hidden, its heading shows "Core" and "3 files",
  and the section "Gear Set" is unchanged.
- **AC-2** (COL-01): Given a collapsed member, when the user clicks its title, then the member's page
  opens; when the user uses the control instead, the section expands.
- **AC-3** (COL-03): Given a group page opened for the first time, then all member sections are expanded.
- **AC-4**: moved to SPEC-056 AC-1 (user, 2026-12-23).
- **AC-5** (COL-05): Given "Core" collapsed, when the user previews a file of another member (the page
  reloads), then "Core" is still collapsed.
- **AC-6** (COL-05): Given a group with "Core", "Gear Set" and "Base", where the user collapsed "Core"
  and "Gear Set" and left "Base" expanded, when the user opens another page and later comes back to the
  group, then "Core" and "Gear Set" are collapsed and "Base" is expanded.
- **AC-7** (COL-07): Given a model with 2 CAD, 3 printable and 1 other file, grouped by type, when the
  user collapses "Other", then its file is hidden, its heading row still shows "Other · 1", and the CAD
  and printable sections are unchanged; using the control again expands it.
- **AC-8** (COL-08): Given "Other" collapsed on the model "Gear Box", when the user opens another page
  and later comes back, then "Other" is still collapsed on "Gear Box"; on another model opened for the
  first time, all sections are expanded.
- **AC-9** (COL-08): Given the file list of "Gear Box" grouped by part with the part "Lid" collapsed,
  when the user switches to grouping by type and back, then "Lid" is collapsed again and the type
  sections are expanded.
- **AC-10** (COL-09): Given JavaScript is off, then all file sections are shown expanded.

## Considerations

- **Simple implementation:** the browser's own disclosure element (`<details>` with `<summary>`) gives
  COL-01, COL-02 and COL-06 without script; a little script gives COL-05.
- **File sections:** the sections of a model's file list are row groups of one table, so that the
  columns line up across sections. The disclosure element cannot be used inside a table; a button in the
  heading row and a little script hide the section's rows instead (COL-07). Without script nothing is
  hidden (COL-09); splitting the list into separate tables was rejected because the columns would no
  longer line up.
- **Remembering (Q-206):** state kept in the browser (local storage) applies to that browser only. The
  own window of SPEC-039 keeps its storage between launches (`private_mode=False` with a storage path,
  built in step 10). Clearing the browser's site data forgets the state; that is acceptable. The browser and the own window keep separate
  states; keeping the state in the library's records or in 3D Butler's settings folder instead was
  considered and not wanted (user, 2026-12-23).
- **Keys:** the state is stored per group by member id, so it stays valid when a member is renamed; per
  model and grouping by section (type sections by kind, part sections by part name, so renaming a part
  forgets that section's state).

## Out of scope

- Collapsing the group's own files or the files of a member on the group page (these tables have no
  sections).
- "Collapse all" and "Expand all", on the group page and for the file sections of a model (SPEC-056, Deferred).
- Reordering members.

## Open questions

- Q-204 to Q-206 and Q-279 to Q-282: answered (Decisions above).
