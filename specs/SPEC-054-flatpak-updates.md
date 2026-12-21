# SPEC-054: Updates for the Flatpak (Linux)

- Status: Draft (user, 2026-12-21; roadmap step 12b)
- Owner: (user)
- Related: SPEC-038 (downloadable applications, APP-01, APP-06, APP-07; Flatpak bundle, Q-180, Q-227),
  ADR-0003 (Briefcase, Flatpak), SPEC-040 (Homebrew tap, the macOS counterpart, step 12a)

## Purpose

Let people on Linux receive new versions of 3D Butler through Flatpak, as people on macOS will with
`brew upgrade` (SPEC-040), instead of downloading each new bundle by hand.

## User story

As a maker on Linux, I want `flatpak update` (or my software centre) to install new versions of
3D Butler, so that I don't have to download and install each release myself.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| FPU-01 | The project publishes a Flatpak repository on the web (where: Q-262). For each release, the release workflow adds the release's build to it on the branch `stable` (Q-227). | Must |
| FPU-02 | The repository is signed with a GPG key of the project; the private key is stored only as a secret of GitHub Actions and never printed in logs (Q-263). | Must |
| FPU-03 | The bundle attached to the release names the repository (`flatpak build-bundle --repo-url`), so that installing it sets up the remote for updates. | Must |
| FPU-04 | `flatpak update` installs a newer release over an installed one; the settings and the cache of 3D Butler stay (as on reinstalling today). | Must |
| FPU-05 | The README's Linux section says how updates arrive, and that an installation from an earlier bundle (without the repository) is updated once by installing the new bundle (Q-264). | Must |
| FPU-06 | 3D Butler itself still checks for nothing and needs no internet access (NFR-01, APP-07); updates are fetched by Flatpak only. | Must |

## Acceptance criteria (draft)

- **AC-1** (FPU-01, FPU-03, FPU-04): Given 3D Butler installed from the bundle of one release, when a newer
  release is published and the user runs `flatpak update`, then the newer version is installed and the
  user's settings are unchanged.
- **AC-2** (FPU-02): Given the repository, when Flatpak adds its remote, then it verifies the signature
  (no `--no-gpg-verify`).
- **AC-3** (FPU-01): Given a failure while publishing to the repository, then the release workflow
  run shows it, and the bundle attached to the release still installs.

## Known constraints (read 2026-12-21)

- Flatpak documentation, "Single-file bundles": "Hosting a repository is the preferred way to distribute
  an application, since repositories allow applications to be updated."
- `flatpak build-bundle` manual, `--repo-url=URL`: "The URL for the repository from which the
  application can be updated. Installing the bundle will automatically configure a remote for this URL."
- Flatpak documentation, "Hosting a repository": "The resulting repository can be hosted on a web
  server for consumption by users"; ".flatpakrepo files should include the base64-encoded version of
  the GPG key that was used to sign the repository." Its example setup uses GitLab Pages.
- To verify: that GitHub Pages can serve the repository, and its size limits for a repository that
  grows with each release (a bundle is about 187 MB, SPEC-038); whether old builds can be pruned.
- To verify: whether software centres (KDE Discover, GNOME Software) update the application from this
  remote on their own.

## Out of scope

- Flathub (the central Flatpak store): its submission rules and review are not checked; a separate
  spec if wanted.
- Updates on Windows.
- Any update check inside 3D Butler (APP-07).

## Open questions

- Q-262: where to host the repository: GitHub Pages of the application's repository, of a separate
  repository, or elsewhere? Proposal: a separate repository with GitHub Pages, so that the build history
  stays out of the application's repository (to verify: size limits).
- Q-263: who creates and keeps the GPG key (the private key also kept safely outside GitHub, for
  recovery)? Proposal: the user creates it; Claude writes the steps.
- Q-264: installations from earlier bundles have no remote: is a note in the README enough, or should
  the release notes of the first release with updates say it too?
