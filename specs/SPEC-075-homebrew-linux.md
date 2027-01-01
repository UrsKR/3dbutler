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
| BRW-09 | Before a release is entered in the cask of the tap, the changed cask is tested on Linux on GitHub: 3D Butler is installed, started, updated and uninstalled. If the test fails, the cask stays as it is. The test can also be started by hand. | Must |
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
- **AC-8** (BRW-09): Given the test of the changed cask fails, then the cask in the tap stays as it is, also for macOS.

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
- The test (BRW-09) is a workflow of 3D Butler, `cask-test.yml`. The release workflow calls it before the job `homebrew`; the key for the tap is not
  available to it. Started by hand, it tests the cask as it is in a branch of the tap, so that a change by hand can be tested before it is public.
- The application does not change, so there is no new version of 3D Butler. The cask for Linux begins with a release that has both files.

- The disk image is the same for Apple and Intel processors, but Homebrew then wants its checksum under both keys. So the checksum for macOS stands
  in the cask twice, and both are changed together (tried with Homebrew 7.0.25, 2027-01-01).
- The cask removes an installed Flatpak first and then installs the file. `flatpak install --reinstall` is not enough: Flatpak 1.14, which Ubuntu 24.04
  has, ignores it for a file and refuses a version that is installed already (read in the source, 2027-01-01).

Confirmed by the test on GitHub with version 1.6.0 (2027-01-01): Flatpak gets its runtime from Flathub by itself, also if Flathub is not set up yet, and an
installed version is replaced (BRW-05, BRW-07). To verify with the next release: that the release workflow runs the test before it updates the cask.

## Decisions

- **The existing Flatpak, not a build from source** (user, 2026-12-31). With a formula, users would get Homebrew's versions of Python and Qt, with which
  3D Butler is not tested, and an update of these could break it. The launcher would have to be created by hand, and it would stop working
  after each update.
- **The test belongs to 3D Butler, not to the tap** (Q-556, user, 2027-01-01). In the tap, it would only run after a change is public. This changes
  BRW-09, which first asked for a test after each change of the cask.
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

None. Q-539, Q-540 (2026-12-31) and Q-556 (2027-01-01) were answered by the user; see `specs/open-questions.md`.
