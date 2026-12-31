# SPEC-053: Automatic update of the Homebrew cask

- Status: Approved (user, 2026-12-31); roadmap step 29; built, to be checked with the next release. Earlier: Deferred (user, 2026-12-21)
- Owner: (user)
- Related: area "Distribution and test systems" (APP-02, APP-05, APP-10, BRW-01, BRW-02)

## Purpose

After a release, the maintainer enters its version and the checksum of the disk image in the cask by hand (BRW-02). This is easily
forgotten, and until it is done, Homebrew installs the previous version.

## User story

As the maintainer, I want a release to update the Homebrew cask, so that `brew upgrade` offers it without a step that I could forget.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| BRA-01 | Once the disk image is attached to a release, its version and checksum are entered in the cask of the tap, without waiting for Windows and Linux. Nothing else in the cask changes. This replaces BRW-02. | Must |
| BRA-02 | The access used for this can only change the tap. It is stored as a secret of the repository on GitHub and does not appear in the logs. | Must |
| BRA-03 | If the update fails, the release stays as it is, and the run on GitHub is marked as failed and names the reason. The step can be repeated alone. The steps by hand stay described in the tap. | Must |
| BRA-04 | The cask only ever goes to a newer version. For the same version with the same checksum, nothing happens; for an older one, the cask stays, and the run says so. | Must |
| BRA-05 | A release marked as "pre-release" on GitHub and a trial build (APP-02) leave the cask as it is. | Should |

## Acceptance criteria

- **AC-1** (BRA-01): Given a cask with version 1.5.0, when version 1.5.5 is entered with the checksum of its disk image, then only the lines
  `version` and `sha256` are different.
- **AC-2** (BRA-01): Given the release `v1.5.5`, when its disk image is attached, then the tap has a new commit with version 1.5.5, and
  `brew upgrade` installs it (checked by the user at the next release).
- **AC-3** (BRA-03): Given a cask without a line `version` or `sha256`, or with two of them, then nothing is written, and the reason is named.
  Given a missing key, then the disk image is still attached, and only the update of the cask fails.
- **AC-4** (BRA-04): Given a cask with version 1.10.0, when 1.9.0 is to be entered, then it stays unchanged. When 1.10.0 is entered again, then
  there is no new commit.
- **AC-5** (BRA-05): Given a pre-release or a trial build, then the update of the cask does not run.

## Technical notes

- The access that GitHub gives a workflow is limited to its own repository (GitHub documentation, read 2026-12-30). For the tap, it needs one of
  its own.
- A deploy key belongs to a single repository, can be given write access and does not expire. It is not tied to an account (same source).
- A job of its own in `release.yml` after the one for macOS, so that it can be repeated alone. A script in `.github/scripts/` changes the
  cask; it uses only the standard library and is tested like `check_tag.py`.
- The application does not change, so there is no new version of 3D Butler.

## Setup by the maintainer, once

1. Create a pair of keys for this purpose only.
2. Add the public one to the tap as a deploy key with write access.
3. Add the private one to the repository of 3D Butler as a secret, and delete both files.

## Out of scope

- Checking the cask by installing it on GitHub.
- Updates for the Flatpak.

## Decisions

- **A deploy key** (user, 2026-12-30, Q-530): it is only valid for the tap and does not have to be renewed, unlike an access token. A workflow in
  the tap that looks for new releases would need no secret, but would be late, and GitHub switches it off after 60 days without activity.
- **Pre-releases do not reach the cask** (user, 2026-12-30, Q-531).

## Open questions

None.
