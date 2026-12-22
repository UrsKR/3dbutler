# SPEC-055: What's new after an update

- Status: Approved by the user 2026-12-22 (roadmap step 13, after step 12, Q-269)
- Owner: (user)
- Related: SPEC-011 (settings), SPEC-038 (applications, metainfo), SPEC-040 and SPEC-054 (updates without
  downloading by hand), SPEC-052 (user guidance, first start)

## Purpose

Updates now arrive with `brew upgrade` and `flatpak update` (SPEC-040, SPEC-054), without the user reading a
release page. After each new version, 3D Butler itself tells the user once what changed.

## User story

As a user of 3D Butler, I want to see once what changed after an update, so that I learn about new features
and changed behaviour without looking for release notes.

## Decisions

- Q-265: the texts are kept in the `<description>` of each `<release>` in the metainfo file, so that Linux
  software centres show the same text. The file moves into the package `src/threedbutler`, so that every way
  of installing has it (see constraints); the Flatpak build takes it from there (user, 2026-12-22).
- Q-266: a first installation shows no dialog (user, 2026-12-22).
- Q-267: after skipping versions, the changes of every version since the last one seen, newest first
  (user, 2026-12-22).
- Q-268: a link "What's new" on the settings page, next to the version, opens the full history of all
  versions (user, 2026-12-22).
- Q-269: on the roadmap after step 12, as step 13 (user, 2026-12-22).
- Q-270: settings from 1.0.x without a last seen version count as "last saw 1.0.0" (user, 2026-12-22).

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| NEW-01 | On the first start of a version newer than the last one the user saw, 3D Butler shows a dialog "What's new in 3D Butler <version>" with the changes of that version. | Must |
| NEW-02 | The dialog is shown once per version: after it is closed, it does not appear again for that version. The last seen version is kept with the settings (SPEC-011), not in the library. | Must |
| NEW-03 | The text of the changes is part of the application (no internet access, NFR-01); it is the `<description>` of the version's `<release>` in the metainfo file, which is part of the package `threedbutler` (Q-265). | Must |
| NEW-04 | After skipping versions, the dialog lists the changes of every version since the last one seen, newest first (Q-267). Settings without a last seen version (from 1.0.x) count as "last saw 1.0.0" (Q-270). | Should |
| NEW-05 | A first installation (no settings yet) shows no dialog of this kind (Q-266). | Should |
| NEW-06 | A link "What's new" on the settings page, next to the version, shows the full history of changes of all versions, newest first (Q-268). | Should |
| NEW-07 | The texts are written for users: what they can now do or what behaves differently, in plain words, without requirement IDs or internal step numbers. | Must |

## Acceptance criteria

- **AC-1** (NEW-01, NEW-02): Given settings that last saw 1.1.0 and 3D Butler 1.2.0, when it starts, then the
  dialog for 1.2.0 is shown; after closing it and starting again, it is not shown.
- **AC-2** (NEW-04): Given settings that last saw 1.0.0 and 3D Butler 1.2.0, then the dialog lists 1.2.0 and
  1.1.0.
- **AC-3** (NEW-05): Given no settings, when 3D Butler starts for the first time, then no "What's new" dialog
  appears.
- **AC-4** (NEW-03): Given no network, then the dialog shows its full text.
- **AC-5** (NEW-06): Given any settings, when the user opens "What's new" on the settings page, then the
  changes of all versions are listed, newest first.

## Known constraints (checked 2026-12-22)

- The metainfo file (`src/threedbutler_app/io.github.urskr.threedbutler-app.metainfo.xml`) is used by the
  Flatpak for Linux software centres, but Briefcase copies it into every application: it is in the
  installed macOS application 1.0.0 (`Contents/Resources/app/threedbutler_app/`). The Windows
  application is built from the same sources (expected there too, to verify).
- An installation from source (`uv`, README "From source") contains only the package
  `src/threedbutler` (`[tool.hatch.build.targets.wheel]`); the metainfo file is not part of it.

## Out of scope

- Checking for new versions or downloading them (APP-07: the application checks for no updates).
- The introduction for new users (SPEC-052).

## Open questions

- Q-265 to Q-270: answered (Decisions above).
