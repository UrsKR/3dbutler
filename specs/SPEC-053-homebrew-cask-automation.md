# SPEC-053: Automatic update of the Homebrew cask

- Status: Deferred (user, 2026-12-21: once the tap of SPEC-040 is set up and works)
- Owner: (user)
- Related: SPEC-040 (BRW-02, Q-182), SPEC-028 (GitHub Actions), SPEC-038 (release workflow)

## Purpose

Remove the manual step of SPEC-040 BRW-02: after a release, the cask in the tap repository names the
new version and the checksum of its DMG without anyone editing it by hand.

## User story

As the maintainer, I want the release workflow to update the Homebrew cask, so that `brew upgrade`
offers each release without a manual step I could forget.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| BRA-01 | After the DMG is attached to a GitHub release, the release workflow writes the release's version and the DMG's checksum into the cask of the tap repository and commits the change there. | Must |
| BRA-02 | The workflow uses a token with write access to the tap repository only, stored as a repository secret; it is never printed in logs. | Must |
| BRA-03 | If the update fails, the release itself stays valid and the failure is visible in the workflow run; the cask can still be updated by hand as in SPEC-040. | Must |

## Acceptance criteria (draft)

- **AC-1** (BRA-01): Given a new release, when the release workflow finishes, then the cask in the tap
  repository names the new version and the DMG's checksum, and `brew upgrade` installs it.
- **AC-2** (BRA-03): Given a missing or invalid token, when the release workflow runs, then the release
  is published and the cask step fails visibly.

## Out of scope

- Everything of SPEC-040 itself (the tap, the cask, the README text).

## Open questions

- To be refined when the spec is taken up: kind of token (fine-grained personal access token or a
  GitHub App), and whether the workflow commits directly or opens a pull request in the tap.
