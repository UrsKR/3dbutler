# SPEC-074: A lasting hint about models that are not adopted yet

- Status: Draft; roadmap step 27d
- Owner: (user)
- Related: areas "Adding and importing" (ADD-01), "Settings, start, window" (SET-39, SET-40), "Sorting out folders" (CLN-01, FIX-05)

## Purpose

New clear folders only become models with "Rescan library" (ADD-01). The overview says that there are some, but only as long as the
library shows no model at all (SET-40). As soon as the first unclear folder is answered, this hint is gone, although the other folders are
still waiting, and they look as if they were missing.

## User story

As a maker who puts folders into the library, I want 3D Butler to tell me which ones it does not show yet, so that I do not look
for them in vain.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| SET-47 | As long as there are clear folders that a rescan would adopt, the overview says so, e.g. "2 new models are not adopted yet. Adopt them ...", next to the notice about unclear folders (CLN-01). It does not matter whether models are shown already. This replaces the second sentence of SET-40; the text in an empty library stays as it is. | Must |
| SET-48 | "Adopt them ..." opens the question of SET-39. If the library shows models already, it asks e.g. "Adopt 2 new models?" and names their folders, up to 10 and then "and 5 more". | Must |

Nothing changes in when folders are adopted: only when the user says so (ADD-01).

## Acceptance criteria

- **AC-1** (SET-47): Given a collection with the clear folders `Lamp/` and `Figures/Elf/` and the unclear folder `Box/`, when "Not now" is chosen and
  `Box/` is answered, then the overview shows "Box" and says that 2 new models are not adopted yet.
- **AC-2** (SET-48): When "Adopt them ..." is chosen there, then the question names `Lamp` and `Figures/Elf`. After "Adopt", both are shown, and
  the hint is gone. After "Not now", nothing has changed, and the hint is still there.
- **AC-3** (SET-47): Given every clear folder has a record, then there is no hint.

## Technical notes

- 3D Butler reads the folders at the start, with a rescan, and after an answer or a fix. A folder that is put into the library while it is running
  is therefore only mentioned after one of these; "Rescan library" adopts it at once.

## Out of scope

- Adopting folders without asking, or watching the library folder.

## Open questions

- Q-529: Whoever does not want to adopt a folder sees the hint for good. Is this all right? Proposal: yes. Such a folder can be ignored
  (CLN-06), but 3D Butler offers this only for unclear folders. If it is needed, "Ignore" could be added to the question later.
