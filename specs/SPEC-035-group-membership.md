# SPEC-035: Managing group membership

- Status: Implemented (step 5f, version 0.5.5; reviewed and approved by the user 2026-12-17; MEM-08 and members starting a group added during the review, Q-135). Spec approved by the user 2026-12-16
- Owner: (user)
- Related: SPEC-014 (groups; takes over GRP-02, GRP-03, GRP-22), SPEC-017 (moving, CAT-04, CAT-05), SPEC-001 (LIB-13, LIB-15, LIB-16, LIB-19), SPEC-004 (creating and importing)

## Purpose

Since step 5, groups come from the file manager (rescan, GRP-11) or from "Import folder" (GRP-27 to GRP-31). (Since step 18a, the rescan no longer adopts groups: GRP-11 withdrawn, SPEC-048 Q-291.)
This spec lets the user build and change groups in the app: start a group from a model, move models into, out
of and between groups, and add models to a group from the group page.

## User story

As a collector, I want to put models that belong together into a group, and take them out again, without
leaving 3D Butler, so that my library stays organised as it grows.

## Decisions (user, 2026-12-16)

- **Q-132 (a):** a group is always created together with its first member; there is no empty new group, so
  the removal of empty groups (GRP-26, Q-128) stays as it is.
- **Q-132 (A):** turning a model into a group makes the model the first member: a group folder takes the
  model's place and the model folder moves into it unchanged. The model keeps its creator, licence, links and
  keywords. "Creating a group" and "turning a model into a group" are the same action.

## Requirements

| ID | Requirement | Priority | Source |
|----|-------------|----------|--------|
| MEM-01 | **Start a group from a model.** The move page offers "Create new group and move into it" with a title (proposed: the model's title). The group folder is created where the model is now (same category and subcategory), named after the group title (LIB-05), with a group record (GRP-09); the model folder moves into it unchanged and is its first member. For a member, the new group is created next to its current group (that group's category and subcategory), and the model leaves its group (MEM-03); groups are not nested. Title, files and record of the model stay as they are. | Must | Q-132, Q-135 |
| MEM-02 | **Move a model into an existing group** (was GRP-02). The move page of a model offers the existing groups as target. The model folder moves into the group folder unchanged and takes the group's category and subcategory (GRP-08). | Must | GRP-02 |
| MEM-03 | **Move a member out of its group or into another group** (was GRP-02; since SPEC-048 step 18e, out of the group with the category pen on the details page, DEP-16; since SPEC-062 with a click on the category). A member's move page offers a category / subcategory or another group as target; this replaces the refusal of step 5c (GRP-15). A group left without members and own files is removed (GRP-26). | Must | GRP-02 |
| MEM-04 | **Create or import a model into a group** (was GRP-03, GRP-22). "New model" and "Import folder" (single model) offer an existing group as target instead of category and subcategory; the new model folder is created in the group folder. While a group is chosen, the category and subcategory fields are disabled and greyed out together with their headers (user, 2026-12-17). Importing a group into a group is not offered (Q-115). (Since step 20e, an unclear folder can be imported into a group as one model: SPEC-050 CLN-18.) (Since step 23b, "New model" asks for a group only when opened from a group's page, in place of the category: SPEC-061 DLG-23. Since step 23c the same applies to a single folder: DLG-35.) | Must | GRP-03, GRP-22 |
| MEM-05 | **Add models from the group page.** The group page offers "New model in this group" and "Import a folder into this group" as icons next to the members' heading, like "Add files" (user, 2026-12-17), which open MEM-04 with the group chosen. (Since 2026-12-25 "Add model to this group" and "Add folder to this group": SPEC-061 DLG-27. Since step 25d only "Add model to this group"; a folder is imported by way of its link "Add folder": SPEC-063 INE-29.) Existing models are moved in from their own move page (MEM-02). | Must | user, 2026-12-16 |
| MEM-08 | (Since SPEC-048 step 18e, built 2026-12-23, DEP-16 and DEP-17: the category target moves to the details page; the page "Group <title>" shows the two group targets.) **The move page shows every target** (Q-135, principle of least surprise): "Move into a category" (for a member: "Move out of “<group>” into a category"), "Move into existing group" and "Create new group and move into it" are always listed. A target that is not possible is shown disabled with the reason: no other group exists; a group cannot be placed in a group. | Must | user, 2026-12-17 |
| MEM-06 | All moves follow LIB-15 and LIB-16: a folder of the same name at the target (case ignored) refuses the move and nothing changes; category folders left empty are removed (LIB-19). A group cannot become a member, and a group folder is never offered as category (Q-115, GRP-17). | Must | LIB-15, LIB-16 |
| MEM-07 | A move that changes membership keeps the group's chosen thumbnail valid where possible: when the chosen thumbnail of a group (GRP-14) is a file of a model that leaves the group, the choice is cleared (automatic again). | Should | GRP-24 |

## Acceptance criteria

- **AC-1** (MEM-01): Given model "Lid rack" in `Home/Kitchen/Lid rack/`, when the user moves it "Into a new group" titled "Kitchen helpers", then `Home/Kitchen/Kitchen helpers/3dbutler-group.json` exists, the model is at `Home/Kitchen/Kitchen helpers/Lid rack/` with unchanged files and sidecar, and the overview shows the group card "Kitchen helpers" with 1 member instead of the model card.
- **AC-2** (MEM-01): Given the same model, when the new group gets the model's own title "Lid rack", then the result is `Home/Kitchen/Lid rack/Lid rack/` (group folder and member folder of the same name).
- **AC-3** (MEM-02): Given model "Hook" in `Home/Slatwall/Hook/` and group "Shelf" in `Home/Slatwall/Shelf/`, when "Hook" is moved into "Shelf", then it is at `Home/Slatwall/Shelf/Hook/` and the group page lists it as member.
- **AC-4** (MEM-03): Given member "Cloud" of "Shelf", when it is moved to category "Workshop", then it is at `Workshop/Cloud/`, its page has no link to "Shelf" any more, and "Shelf" keeps its other members; when the last member leaves a group without own files, the group is removed and the page says so.
- **AC-5** (MEM-04, MEM-05): Given the group page of "Shelf", when the user chooses "New model in this group" and creates "Bin", then `Home/Slatwall/Shelf/Bin/` exists with the uploaded files and is a member.
- **AC-6** (MEM-06): Given `Home/Slatwall/Shelf/hook/` exists, when "Hook" is moved into "Shelf", then nothing is moved and the page names the clash.
- **AC-7** (MEM-07): Given "Shelf" uses `Cloud/cloud.stl` as chosen thumbnail, when "Cloud" leaves the group, then the group's thumbnail is chosen automatically again.

## Out of scope

- Moving several models at once (selection in the overview).
- Bulk import into a group.
- Groups at other levels marked by the user (GRP-19, still deferred).
- Turning a group back into a single model.

## Open questions

- Q-132: answered (a) and (A), see Decisions.
- Q-133: answered: yes (user, 2026-12-16). Is the move page the right place for "Into a new group" and "Into a group" (one page with three kinds of target: category / subcategory, existing group, new group)? Proposal: yes; the details page keeps its single move icon.
- Q-135: answered by the user 2026-12-17: all targets are always shown, unavailable ones disabled with the reason (MEM-08); members can also start a new group, created next to their current group (MEM-01; place confirmed by the user 2026-12-17). Changed during the review of step 5f.
- Q-134: answered: yes (user, 2026-12-16). Is MEM-05 enough for "add models from the group page", with existing models moved in from their own move page? Proposal: yes; a model picker on the group page is deferred.
