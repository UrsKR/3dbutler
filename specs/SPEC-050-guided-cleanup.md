# SPEC-050: Guided clean-up of the library

- Status: Draft (roadmap step 20; user, 2026-12-21; direction set with the user 2026-12-23: a wizard, one
  problem at a time; comes before SPEC-049, which is on hold)
- Owner: (user)
- Related: SPEC-004 (ADD-07, the problems list), SPEC-041 (folder fixes FIX-01 to FIX-07), SPEC-014 (groups),
  SPEC-048, SPEC-049 (on hold), SPEC-001 (LIB-05, LIB-16, safe moves)

## Purpose

After the first rescan of an existing collection, the problems list can be long (a user reported 188
problems, 2026-12-21): "If my library was structured, I wouldn't need a tool like this." That is when people
need 3D Butler most (user, 2026-12-23). Today the list names each problem and offers some fixes (SPEC-041:
show folder, delete empty folder, create model folders). A guided clean-up takes the user through the problems
one at a time and proposes a fix for each, so that an unstructured collection becomes a library step by step.

## User story

As a maker with an unstructured collection, I want 3D Butler to take me through the problems one by one,
propose how to fix each and do it on my confirmation, so that I get a tidy library without sorting folders by
hand.

## Decisions

- Form: a wizard, one problem at a time, rather than a page per kind of problem (user, 2026-12-23).
- Nested model folders are solved with groups where possible ("Make a group"), so that SPEC-049 may not be
  needed (user, 2026-12-23).
- Q-251: answered by the state of the specs: SPEC-048 is built ("too deep" no longer exists); SPEC-049 is on
  hold and changes nothing first.
- The order of the kinds and which fixes come first wait for the counts per kind of the library that gave
  the feedback (Q-326).

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-01 | The problems list offers "Clean up" when it reports at least one problem. It starts a wizard that shows one problem at a time, in the order of the kinds (Q-326) and within a kind alphabetically by path, with its place in the whole ("3 of 188"). | Must |
| CLN-02 | Each step names the problem and its folder in plain words, shows a proposed fix with its effect (old and new paths, files concerned, as the rename preview does, LIB-14a) and offers: "Fix" (the proposal), other fixes where a kind has them, "Skip", "Show folder" (FIX-06) and "Stop". Which fixes per kind: Q-248, proposal below. | Must |
| CLN-03 | Nothing is changed before the user chooses a fix; changes are safe (LIB-16): on failure, the steps already done are undone and the wizard names what went wrong. | Must |
| CLN-04 | After a fix, the folders concerned are rescanned and the wizard moves to the next problem; problems that the fix solved or changed are taken into account (e.g. a group made from a nested folder solves the problems of its members). | Must |
| CLN-05 | "Stop" ends the wizard; the problems list then shows what is left. Skipped problems stay in the list. | Must |
| CLN-06 | Doing the same fix for the remaining problems of a kind at once: Q-249. | Should |
| CLN-07 | Undo of a clean-up session: Q-250. | Could |

### Proposed fixes per kind (Q-248, to be confirmed)

| Kind (ADD-07) | Proposed fix | Other fixes |
|---------------|--------------|-------------|
| Model folder inside another model folder, or containing one | "Make a group": the outer folder becomes a group (group record, SPEC-014 GRP-09), its folders with model files become members (with a sidecar, keyword "auto-adopted"), its own files the group's own files | "Move out": the inner folder moves next to the outer one (a safe move, LIB-15) |
| Files outside any model folder | Create model folders (FIX-01) | — |
| Folder with only other files | Show folder | Delete folder after a confirmation that names its files |
| Empty folder | Delete folder (FIX-02) | — |
| Folder name with odd characters or spaces | Rename to a usable name (LIB-05), with the new name shown | — |
| Same id as another model | Give the copy a new id (the one found second, D-12 order) | — |
| Invalid sidecar | Show folder (the user repairs or removes it) | Replace with a new sidecar (title from the folder name; the old file kept as a backup, to verify) |
| Group without members | Remove the group record (the folder stays) | — |
| Group folder inside a group or model folder | Show folder | — |
| Could not be adopted | Show folder, with the reason | — |

## Acceptance criteria (draft)

- **AC-1** (CLN-01, CLN-02): Given a library with three problems, when the user chooses "Clean up", then the
  first problem is shown as "1 of 3" with its proposed fix and the old and new paths, and nothing has changed.
- **AC-2** (CLN-02, CLN-04, Q-248): Given `Figure/` with `figure.3mf` and the model folder `Figure/Base/`, when
  the user chooses "Make a group", then `Figure/` holds a group record, "Base" is its member, `figure.3mf` its own
  file, and the wizard goes on with the next problem.
- **AC-3** (CLN-03): Given a fix whose move fails, then everything is as before and the wizard names the reason.
- **AC-4** (CLN-05): Given the wizard at "2 of 5", when the user chooses "Stop", then the problems list shows
  the problems left, the skipped one among them.

## Out of scope

- Changes without the user's confirmation.
- Fixes for the user's real collection during development (CLAUDE.md: read-only).
- Recognising part folders by their names (SPEC-049 Q-315).

## Open questions

- Q-248: the fixes per kind (table above): right, and anything missing?
- Q-249: after a fix, offer "Do the same for the remaining <n> of this kind", with one confirmation that
  lists them?
- Q-250: an undo of a whole clean-up session (a log of the moves), or only the safety of each step?
- Q-326: the order of the kinds: waits for the counts per kind from the library that gave the feedback (the
  user will look them up).
- Q-327: does the wizard remember skipped problems for the next time (e.g. "skip for good" per folder), or start
  over each time?
