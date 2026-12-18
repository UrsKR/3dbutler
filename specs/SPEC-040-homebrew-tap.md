# SPEC-040: Homebrew tap (macOS)

- Status: Draft (user, 2026-12-18; roadmap step 11)
- Owner: (user)
- Related: SPEC-038 (downloadable applications, APP-01, APP-06, Q-169), ADR-0003 (Briefcase, DMG)

## Purpose

Let people on macOS who use Homebrew install and update 3D Butler with `brew` instead of downloading
the disk image by hand.

## User story

As a maker on macOS who uses Homebrew, I want to install 3D Butler with one command and update it with
`brew upgrade`, so that I don't have to download each new version myself.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| BRW-01 | A public tap repository of the project on GitHub (name: Q-183) holds a cask for the macOS application of SPEC-038: it downloads the release's DMG from GitHub and installs `3D Butler.app` into the Applications folder. | Must |
| BRW-02 | For each release, the cask names the release's version and the checksum of its DMG (how: Q-182). | Must |
| BRW-03 | The README explains installing, updating and uninstalling with Homebrew, including that macOS still asks for "Open Anyway" once, because the application is unsigned (Q-169). | Must |
| BRW-04 | The cask uses only the files of the GitHub release; 3D Butler itself stays without network access (NFR-01). | Must |

## Acceptance criteria (draft)

- **AC-1** (BRW-01, BRW-03): Given Homebrew on macOS, when the user runs the command from the README, then
  `3D Butler.app` is in the Applications folder and starts after "Open Anyway".
- **AC-2** (BRW-02): Given a new release, when the user runs `brew upgrade`, then the new version is
  installed.

## Known constraints (checked 2026-12-18)

- The official Homebrew repository for applications (`homebrew/cask`) is not possible while the
  application is unsigned: "apps, installers and other executable artefacts that Gatekeeper can
  assess must pass Homebrew's Gatekeeper checks" (Homebrew documentation, "Acceptable Casks"). It
  also asks for notability; the thresholds are in Homebrew's acceptance policy (to verify if signing
  is reconsidered, Q-169).
- A tap is a GitHub repository; Homebrew recommends a name starting with `homebrew-`, and casks go in
  a top-level folder `Casks` (Homebrew documentation, "How to Create and Maintain a Tap").
- Homebrew 7.0.21 has no option to skip macOS's download quarantine (`brew install --help`, checked
  locally); a cask-installed 3D Butler therefore needs "Open Anyway" once, like the DMG.
- To verify: the exact install command for a cask from a tap (expected
  `brew install --cask <user>/<tap>/<cask>`).

## Out of scope

- The official `homebrew/cask` repository (see constraints).
- A Homebrew formula building 3D Butler from source.
- Windows and Linux (SPEC-038 covers them).

## Open questions

- Q-182: Update the cask by hand for each release (two lines), or automatically from the release
  workflow (needs a GitHub token with write access to the tap repository, stored as a secret)?
  Proposal: by hand at first.
- Q-183: Name of the tap repository and the cask? Proposal: repository `homebrew-3dbutler` under the
  project's GitHub account, cask `3dbutler`.
