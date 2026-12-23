# SPEC-050: Guided clean-up of the library

- Status: Draft (roadmap step 20; user, 2026-12-21)
- Owner: (user)
- Related: SPEC-004 (ADD-07, the problems list), SPEC-041 (folder fixes), SPEC-048, SPEC-049, SPEC-001
  (LIB-16, safe moves)

## Purpose

After the first rescan of an existing collection, the problems list can be long (a user reported 188
problems, 2026-12-21): "If my library was structured, I wouldn't need a tool like this." Today the list
names each problem and offers some fixes (SPEC-041: show folder, delete empty folder, create model
folders). A guided clean-up takes the user through the problems and proposes a fix for each, so that an
unstructured collection becomes a library step by step.

## User story

As a maker with an unstructured collection, I want 3D Butler to propose how to fix each problem and do it
on my confirmation, so that I get a tidy library without sorting folders by hand.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-01 | The problems list groups problems by kind (nested, too deep, files outside model folders, adoption failed, ...) with their counts. | Must |
| CLN-02 | For each kind, a proposed fix is shown with its effect (old and new paths), as the rename preview does (LIB-14a). Which fixes: Q-248. | Must |
| CLN-03 | Nothing is changed before the user confirms; moves are safe (LIB-16): on failure, the steps already done are undone. | Must |
| CLN-04 | Fixes can be applied one by one or for all problems of a kind at once: Q-249. | Should |
| CLN-05 | After a fix, the library is rescanned and the list shows what is left. | Must |

## Acceptance criteria (draft)

- **AC-1** (CLN-02, CLN-03): Given a model too deep at `<root>/A/B/C/Model/`, when the user opens the
  proposal, then it shows the target path, and nothing moves until the user confirms.

## Out of scope

- Changes without the user's confirmation.
- Fixes for the user's real collection during development (CLAUDE.md: read-only).

## Open questions

- Q-248: which proposals per kind? For example: too deep -> move up to a chosen category; nested -> make a
  group, make a sub-folder part of the model (SPEC-049) or move the inner folder out; files outside model
  folders -> create model folders (exists, SPEC-041).
- Q-249: one by one, all of a kind at once, or both? With one confirmation for a whole batch?
- Q-250: an undo of a whole clean-up session (a log of the moves), or only the safety of each step?
- Q-251: does SPEC-048 or SPEC-049 change first which problems exist? (Their answers shrink this spec.)
