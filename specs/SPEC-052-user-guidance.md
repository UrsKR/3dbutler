# SPEC-052: User guidance

- Status: Draft (roadmap step 20; user, 2026-12-21)
- Owner: (user)
- Related: SPEC-011 (SET-05, first start), SPEC-017 (categories), SPEC-001 (library structure), SPEC-014
  (groups), SPEC-004 (problems list)

## Purpose

Feedback from a user (2026-12-21) shows that the library's structure is not self-explanatory: "Would be
nice to have a clear indication about the expected folder structure", "Do I understand correctly that the
category is based on the folder structure?", "Is everything inside a folder one model?". Groups are not
explained anywhere. This spec adds a short introduction and better help texts.

## User story

As a new user, I want 3D Butler to explain how it reads my folders, so that I understand categories,
models, groups and the problems list before I start.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| GDE-01 | On first start, after the library folder is chosen (SET-05), a short introduction explains: categories and subcategories are folders; a folder with model files is one model; a folder with model sub-folders is a group; the problems list shows what does not fit. Form: Q-255. | Must |
| GDE-02 | The introduction can be started again from the settings page. | Must |
| GDE-03 | The introduction shows the expected structure as an example folder tree (invented names). | Must |
| GDE-04 | Help texts at the places where questions arise: the problems list (what each kind of problem means and how to fix it), the category navigation, a group's page. Exact places: Q-256. | Should |
| GDE-05 | The introduction can be skipped and closed at any step. | Must |

## Acceptance criteria (draft)

- **AC-1** (GDE-01, GDE-05): Given a first start, when the library folder is chosen, then the introduction
  appears and can be closed.
- **AC-2** (GDE-02): Given the settings page, when the user starts the introduction, then it appears as on
  first start.

## Out of scope

- A full manual or video tutorials.
- Other languages (SPEC-042, deferred).

## Open questions

- Q-255: form of the introduction: a few steps in a dialog (next / back / close), one page with the
  explanation and an example tree, or highlights on the real overview (pointing at its parts)?
- Q-256: where are help texts needed most: problems list, category navigation, group page, import dialogs,
  the edit page (renaming)?
- Q-257: should existing users (with settings) see the introduction once after the update that brings it?
