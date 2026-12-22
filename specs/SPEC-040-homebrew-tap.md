# SPEC-040: Homebrew tap (macOS)

- Status: Implemented (step 12a, 2026-12-22; checked by the user: installed with Homebrew, "Open Anyway" once, starts). Approved by the user 2026-12-21 (drafted 2026-12-18)
- Owner: (user)
- Related: SPEC-038 (downloadable applications, APP-01, APP-06, Q-169), ADR-0003 (Briefcase, DMG), SPEC-053 (automatic cask update, deferred), SPEC-054 (Flatpak updates, step 12b)

## Purpose

Let people on macOS who use Homebrew install and update 3D Butler with `brew` instead of downloading
the disk image by hand.

## User story

As a maker on macOS who uses Homebrew, I want to install 3D Butler with one command and update it with
`brew upgrade`, so that I don't have to download each new version myself.

## Decisions

- Q-182: the cask is updated by hand for each release at first. Updating it from the release workflow
  is deferred to SPEC-053, once the tap is set up and works.
- Q-183: tap repository `homebrew-3dbutler` under the author's GitHub account, cask `3dbutler`
  (user, 2026-12-21: `3dbutler-homebrew` would sort next to the application's repository, but the
  prefix `homebrew-` is kept because it makes the short tap command work, see constraints).
- The tap's files (cask, README, the manual update steps of BRW-02 in `UPDATING.md`) live in the tap
  repository, not in this one. The cask's first version is 1.0.0 (user, 2026-12-21).
- Q-261: the Homebrew section of the README covers macOS only at first, with one line pointing Linux
  users to the Flatpak (user, 2026-12-21).

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| BRW-01 | A public tap repository `homebrew-3dbutler` of the project on GitHub (Q-183) holds a cask `3dbutler` for the macOS application of SPEC-038: it downloads the release's DMG from GitHub and installs `3D Butler.app` into the Applications folder. | Must |
| BRW-02 | For each release, the cask names the release's version and the checksum of its DMG. The maintainer updates both by hand after the release (Q-182); a short description of the steps is kept in the repository. | Must |
| BRW-03 | The README's macOS installation names Homebrew as the second way to install, with the install command, next to the manual download; the note on "Open Anyway" (Q-169) applies to both (user's README text, 2026-12-22; earlier draft: a heading of its own). Updating and uninstalling are explained in the tap's own README. It covers macOS (Q-261). | Must |
| BRW-04 | The cask uses only the files of the GitHub release; 3D Butler itself stays without network access (NFR-01). | Must |

## Acceptance criteria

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
- The application of release 1.0.0 is universal: its executable and all 113 native libraries
  contain code for both `arm64` and `x86_64` (`lipo -archs`, checked 2026-12-21 on the installed
  application). The cask needs no restriction to one processor type.
- Homebrew supports "macOS (Sequoia 15 and newer), Linux and Windows Subsystem for Linux (WSL)"
  (brew.sh, quoted by the user 2026-12-21). Whether a cask can install on Linux at all is to verify;
  this cask installs a macOS application from a DMG and is macOS-only in any case.
- Homebrew 7.0.21 has no option to skip macOS's download quarantine (`brew install --help`, checked
  locally); a cask-installed 3D Butler therefore needs "Open Anyway" once, like the DMG.
- Tap naming (Homebrew documentation, "Taps", reviewed 2026-10-25, read 2026-12-21): "`brew tap
  <user>/<repository>` clones `https://github.com/<user>/homebrew-<repository>`"; "On GitHub, a
  repository must be named `homebrew-<repository>` to use the one-argument form of `brew tap`"; other
  names need the two-argument form `brew tap <user>/<repository> <URL>`.
- Install command (Homebrew documentation, "Tap Trust"): `brew install --cask user/repository/cask`.
  This command alone adds the tap: without a `brew tap` before it, the application was installed and
  the tap was listed afterwards (user, 2026-12-22).

## Out of scope

- The official `homebrew/cask` repository (see constraints).
- A Homebrew formula building 3D Butler from source.
- Windows (SPEC-038 covers it); Linux at first (Q-261).
- Updating the cask from the release workflow (SPEC-053, deferred).

## Open questions

- Q-182, Q-183, Q-261: answered (Decisions above).
