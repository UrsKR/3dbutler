# SPEC-048: Folders deeper than category and subcategory

- Status: Draft (roadmap step 18; user, 2026-12-21)
- Owner: (user)
- Related: SPEC-017 (CAT-08), SPEC-001 (LIB-02), SPEC-004 (ADD-02, ADD-07), SPEC-014 (GRP-11), SPEC-049,
  SPEC-050

## Purpose

Today a library has at most two levels above a model: category and subcategory (LIB-02); models deeper
down are reported as "needs sorting" and not adopted (CAT-08). Feedback from a user (2026-12-21): deeper
folder structures are common in real libraries, and reporting them all makes a long problems list.

## User story

As a maker with a deeper folder structure, I want 3D Butler to take my models where they are, so that I
need not restructure my library first.

## Options (for Q-239)

- A: any number of category levels (a category path, e.g. `Home / Kitchen / Drawers`); navigation as a
  tree.
- B: keep two levels; deeper levels become keywords of the model.
- C: keep two levels and the report; the guided clean-up (SPEC-050) proposes moves.

## Requirements (draft, for option A)

| ID | Requirement | Priority |
|----|-------------|----------|
| DEP-01 | A model can lie at any depth below the root; the folders above it form its category path. | Must |
| DEP-02 | The category navigation shows the path as a tree; selecting a level includes everything below it (as CAT for subcategories today). | Must |
| DEP-03 | Changing a model's category path moves its folder (as CAT-04), creating folders as needed. | Must |
| DEP-04 | Renaming a level renames its folder (as CAT-06). | Should |
| DEP-05 | Recognising models and groups (ADD-02, GRP-11) no longer depends on a fixed depth: Q-241. | Must |

## Acceptance criteria (draft)

- **AC-1** (DEP-01): Given `<root>/Home/Kitchen/Drawers/Handle/` with `handle.stl`, when the library is
  rescanned, then "Handle" is adopted with the category path Home / Kitchen / Drawers.

## Out of scope

- Models outside the library root.

## Open questions

- Q-239: which option (A, B, C, or another)?
- Q-240: for option A: a maximum depth, or none?
- Q-241: how to tell a category folder from a model or group folder at any depth? Proposal: a folder with
  model files is a model; a folder without own model files whose sub-folders are models is a category
  (or a group, by GRP-11's other conditions). What about a folder with both (SPEC-049)?
- Q-242: what happens to the existing fields "category" and "subcategory" in the sidecar (SPEC-002) and
  on the edit page?
- Q-243: the overview's filters "Without category" / "Without subcategory" (OVR-14) with deeper paths?
