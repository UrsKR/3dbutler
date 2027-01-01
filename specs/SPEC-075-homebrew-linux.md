# SPEC-075: Homebrew on Linux

- Status: Approved (user, 2026-12-31); roadmap step 33
- Owner: (user)
- Related: area "Distribution and test systems" (APP-01, APP-03, APP-05, APP-08, BRW-01, BRA-01 to BRA-05)

## Purpose

On Linux, every new version has to be downloaded and installed by hand. With Homebrew, installing and updating is one command each, as on macOS.

## User story

As a maker on Linux with Homebrew, I want to install 3D Butler with one command, so that `brew upgrade` brings me new versions.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| BRW-04 | The command of BRW-01 also works on Linux. It installs the Flatpak of the release, for the present user and without administrator rights. | Must |
| BRW-05 | `brew upgrade` replaces the installed version by the newer one. The settings and the library stay. | Must |
| BRW-06 | `brew uninstall` removes 3D Butler. The settings stay, unless they are to be removed with `--zap`. The library is never touched. | Must |
| BRW-07 | If the Flatpak was installed by hand before, the command replaces it, so that 3D Butler is there once. | Must |
| BRW-08 | If Flatpak is missing, or the computer has no x86-64 processor, nothing is installed, and the reason is shown. | Must |
| BRW-09 | Whenever the cask has changed, it is tested on Linux on GitHub: 3D Butler is installed, started and uninstalled. | Must |
| BRW-10 | The README names the command in the section for Linux. | Must |
| BRA-06 | The cask is updated once the files for both macOS and Linux are attached to the release, with both checksums. Until then, both systems get the previous version. This changes BRA-01, which only waits for macOS. | Must |

BRA-02 to BRA-05 stay as they are. So does the command on macOS and what it installs.

## Acceptance criteria

- **AC-1** (BRW-04, BRW-09): Given Linux with Homebrew and Flatpak, when the command is run, then 3D Butler is installed for the user, has its entry in the
  applications menu, starts and answers.
- **AC-2** (BRW-05): Given an installed version with a library folder in its settings, when a newer one is installed with `brew upgrade`, then the
  newer one starts and shows the same library.
- **AC-3** (BRW-06): When it is uninstalled, then Flatpak does not list it any more, and its settings are still there. With `--zap`, they are gone.
- **AC-4** (BRW-07): Given the Flatpak of an earlier release was installed by hand for the user, when the command is run, then Flatpak lists
  3D Butler once, in the version of the cask.
- **AC-5** (BRW-08): Given Linux without Flatpak, then the installation fails and names Flatpak.
- **AC-6** (BRA-06): Given a cask with version 1.10.0, when 1.11.0 is entered, then only the version and the two checksums are different.
- **AC-7** (BRA-06): Given the build for Linux fails, then the cask stays as it is, also for macOS. After the job was repeated successfully, the cask is updated.

## Text for the README

In the section "Linux", in the same form as for macOS:

> 1. Manual
>    * Download `3D-Butler-<version>-x86_64.flatpak`.
>    * Install it for your user account: `flatpak install --user 3D-Butler-<version>-x86_64.flatpak`
> 2. Homebrew (needs Flatpak)
>    `brew install --cask urskr/3dbutler/3dbutler`
> 3. Start 3D Butler from the entry "3D Butler" in your applications menu.

## Technical notes

- The cask gets a part for each system. The one for Linux downloads the `.flatpak` file of the release and calls
  `flatpak install --user --noninteractive` with it; uninstalling works the same way. Homebrew does not unpack the file, and may run a program of
  the system (read in the source of Homebrew 7.0.24, 2026-12-31).
- Homebrew has no way of its own to install a Flatpak with a cask. Another project's tap does it as described here (hivecommons/homebrew-hive, pull request
  556, 2026-12-29).
- The style check of Homebrew wants both checksums in one `sha256` with a key for each system, not in the parts for the systems.
- `update_cask.py` and the job `homebrew` change: two files, two checksums, and `needs` for both builds.
- The test (BRW-09) is a workflow in the tap. It needs no secret.
- The application does not change, so there is no new version of 3D Butler. The cask for Linux begins with a release that has both files.

- The disk image is the same for Apple and Intel processors, but Homebrew then wants its checksum under both keys. So the checksum for macOS stands
  in the cask twice, and both are changed together (tried with Homebrew 7.0.25, 2027-01-01).
- The cask removes an installed Flatpak first and then installs the file. `flatpak install --reinstall` is not enough: Flatpak 1.14, which Ubuntu 24.04
  has, ignores it for a file and refuses a version that is installed already (read in the source, 2027-01-01).

To verify in the test on GitHub, since there is no Linux computer for development:

- that Flatpak gets its runtime from Flathub by itself, also if Flathub is not set up yet;
- how a version is replaced that is installed already (BRW-05, BRW-07), and which options this needs;
- that a change made with the deploy key starts the workflow in the tap.

## Decisions

- **The existing Flatpak, not a build from source** (user, 2026-12-31). With a formula, users would get Homebrew's versions of Python and Qt, with which
  3D Butler is not tested, and an update of these could break it. The launcher would have to be created by hand, and it would stop working
  after each update.
- **No Flatpak repository.** The file attached to the release is enough; GitHub limits neither the total size nor the traffic of these files, only a single
  one to 2 GiB. `brew bundle` can install Flatpaks, too, but only from such a repository.
- **One version for both systems,** so the cask waits for the build for Linux, usually about a quarter of an hour. If that fails, the release needs a
  repair anyway.
- **No package manager for Windows for now** (user, 2026-12-31). Homebrew only runs there in the Linux environment (WSL 2) and cannot install the
  application for Windows. WinGet could; each version would have to be submitted to Microsoft's collection.

## Out of scope

- An own Flatpak repository, Flathub, AppImage, and the Flatpak for ARM processors.
- A Flatpak that was installed for all users of the computer.

## Open questions

None. Q-539 and Q-540 were answered by the user (2026-12-31); see `specs/open-questions.md`.
