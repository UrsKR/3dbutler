# SPEC-054: Updates for the Flatpak (Linux)

- Status: Deferred indefinitely (user, 2026-12-22: too vague, too many constraints that could be hit;
  removed from the roadmap). Approved earlier on 2026-12-22 as roadmap step 12b.
- Owner: (user)
- Related: SPEC-038 (downloadable applications, APP-01, APP-06, APP-07; Flatpak bundle, Q-180, Q-227),
  ADR-0003 (Briefcase, Flatpak), SPEC-040 (Homebrew tap, the macOS counterpart)

## Purpose

Let people on Linux receive new versions of 3D Butler through Flatpak, as people on macOS will with
`brew upgrade` (SPEC-040), instead of downloading each new bundle by hand.

## User story

As a maker on Linux, I want `flatpak update` (or my software centre) to install new versions of
3D Butler, so that I don't have to download and install each release myself.

## Decisions

- Q-262: the repository is hosted with GitHub Pages of a separate repository (e.g. `3dbutler-flatpak`),
  so that the growing build history stays out of the application's repository (user, 2026-12-22).
- Q-263: the user creates the GPG key and keeps the private key safely outside GitHub; it is also
  stored as a secret of GitHub Actions. Claude writes the steps (user, 2026-12-22).
- Q-264: the README and the release notes of the first release with updates both say that an earlier
  installation is updated once by installing the new bundle (user, 2026-12-22).

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| FPU-01 | The project publishes a Flatpak repository on the web, with GitHub Pages of a separate repository `3dbutler-flatpak` (Q-262). After each release, a workflow in that repository, started by hand with the version (as the Homebrew cask, Q-182), adds the build from the release's bundle on the branch `stable` (Q-227) and publishes the repository again. *(Proposed change 2026-12-22, not approved: before, the release workflow of the application published it.)* | Must |
| FPU-02 | The repository is signed with a GPG key of the project; the private key is stored as a secret of GitHub Actions in `3dbutler-flatpak` only and never printed in logs. The user creates the key and keeps the private key outside GitHub as well (Q-263). | Must |
| FPU-03 | The bundle attached to the release names the repository and carries its public key (`flatpak build-bundle --repo-url`, `--gpg-keys`), so that installing it sets up the remote for updates. The public key is kept in the application's repository. | Must |
| FPU-04 | `flatpak update` installs a newer release over an installed one; the settings and the cache of 3D Butler stay (as on reinstalling today). | Must |
| FPU-05 | The README's Linux section says how updates arrive, and that an installation from an earlier bundle (without the repository) is updated once by installing the new bundle; the release notes of the first release with updates say the same (Q-264). | Must |
| FPU-06 | 3D Butler itself still checks for nothing and needs no internet access (NFR-01, APP-07); updates are fetched by Flatpak only. | Must |

## Acceptance criteria

- **AC-1** (FPU-01, FPU-03, FPU-04): Given 3D Butler installed from the bundle of one release, when a newer
  release is published and the user runs `flatpak update`, then the newer version is installed and the
  user's settings are unchanged.
- **AC-2** (FPU-02): Given the repository, when Flatpak adds its remote, then it verifies the signature
  (no `--no-gpg-verify`).
- **AC-3** (FPU-01): Given a failure while publishing to the repository, then the release workflow
  run shows it, and the bundle attached to the release still installs.

## Design (proposed 2026-12-22, not approved; kept for a later decision)

- The workflow in `3dbutler-flatpak` downloads the public bundle from the GitHub release, fetches the
  repository as currently published, imports the bundle (`flatpak build-import-bundle --gpg-sign`),
  updates the summary with a limited history (`flatpak build-update-repo --gpg-sign --prune
  --prune-depth`), and publishes the result with GitHub Pages' own deployment (no git branch).
- No credential crosses repositories: the bundle and the published repository are public; the signing
  key is a secret of `3dbutler-flatpak` only.
- Not stored in git, so GitHub's block of files over 100 MiB does not apply to the repository's objects.

## Known constraints (read 2026-12-21)

- Flatpak documentation, "Single-file bundles": "Hosting a repository is the preferred way to distribute
  an application, since repositories allow applications to be updated."
- `flatpak build-bundle` manual, `--repo-url=URL`: "The URL for the repository from which the
  application can be updated. Installing the bundle will automatically configure a remote for this URL."
- Flatpak documentation, "Hosting a repository": "The resulting repository can be hosted on a web
  server for consumption by users"; ".flatpakrepo files should include the base64-encoded version of
  the GPG key that was used to sign the repository." Its example setup uses GitLab Pages.
- GitHub Pages limits (docs.github.com, "GitHub Pages limits", read 2026-12-22): "Published GitHub
  Pages sites may be no larger than 1 GB"; "a *soft* bandwidth limit of 100 GB per month"; deployments
  "will timeout if they take longer than 10 minutes". A first installation downloads about 190 MB, so
  the soft limit is reached at about 500 installations a month (updates download less).
- GitHub blocks files larger than 100 MiB in a git repository ("About large files on GitHub").
- `flatpak build-update-repo --prune --prune-depth=N` keeps at most N old versions of each ref
  (flatpak manual), which keeps the repository below the 1 GB limit (size per version: to measure).
- To verify: whether software centres (KDE Discover, GNOME Software) update the application from this
  remote on their own.

- Flathub requirements (docs.flathub.org, "Requirements" and "Submission", read 2026-12-22):
  - "All source available submissions must be built entirely from source code"; "There is no network
    access during the build process". The Briefcase bundle could not be used; a new build manifest
    would have to list every Python library and the Qt bindings as sources.
  - "Flathub manifests must not contain AI-generated or AI-assisted content", and "AI tools or agents
    must not open or automate Flathub submission pull requests". Claude could not write the manifest.
  - "Applications that have only existed for a very short period of time will generally not be
    accepted. Exceptions may be granted on a case by case basis."
  - Review by volunteers: "There is no definite time limit".
  For these reasons a self-hosted repository is the simpler way (user's question, 2026-12-22).

## Out of scope

- Flathub (the central Flatpak store), see the constraints below; a separate spec if wanted later.
- Updates on Windows.
- Any update check inside 3D Butler (APP-07).

## Open questions

- Q-262 to Q-264: answered (Decisions above).
