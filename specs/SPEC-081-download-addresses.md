# SPEC-081: Source links from the download address

- Status: Approved (user, 2027-01-01); roadmap step 39
- Owner: (user)
- Related: areas "Adding and importing" (RDM-09, RDM-10, ADD-52, ADD-66); SPEC-079, SPEC-080

## Purpose

Windows and macOS remember where a file was downloaded from. If nothing else tells where a model is from, this does. Suggested in pull request 1 for Windows.

## User story

As a maker who downloads plain STL files, I want the model to have at least the website as source link, so that I know where to look for it.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| DLA-01 | On Windows and macOS, the address that the system has stored with a downloaded file becomes the source link of a model. | Must |
| DLA-02 | It is only used if there is no other link at all: none in the files (also not the bare address of MakerWorld, RDM-09), none in a record and none entered by the user (user, 2027-01-01). | Must |
| DLA-03 | Only the page from which the download was started is used, never the address of the file itself, which is often only valid for a short time. | Must |
| DLA-04 | Only pages of the websites in RDM-20 are used, without GitHub and GitLab. An address that only names the website is used as well. | Must |
| DLA-05 | If the files of a model name different pages, none is used (RDM-06). If one names a page and the others only its website, the page is used. | Must |
| DLA-06 | This applies to "Add folder / archive", where the address of the archive counts for everything in it, to a rescan, and to models whose files are read on request (EXD-01). | Must |
| DLA-07 | The address stored with a file is never changed. On other systems, nothing is read. | Must |

## Acceptance criteria

- **AC-1** (DLA-01): Given `Pen Tray/tray.stl` with the stored page `https://www.printables.com/model/77-pen-tray`, when the folder is added, then this is the source link.
- **AC-2** (DLA-02): Given a README of Thingiverse or a 3MF file of MakerWorld beside it, then only their link is used.
- **AC-3** (DLA-03, DLA-04): Given only the address of the file is stored, or a page of another website, then there is no source link. Given `https://www.printables.com`, then this is the link.
- **AC-4** (DLA-05): Given two files with different pages, then there is no source link.
- **AC-5** (DLA-06): Given a ZIP archive with a stored page, when it is added, then the model has this link.
- **AC-6** (DLA-07): On Linux, nothing is read, and adding works as before.

## Technical notes

- **macOS:** extended attribute `com.apple.metadata:kMDItemWhereFroms`, a list with the address of the file and then the page. Of twelve files at hand from MakerWorld,
  MyMiniFactory and Printables, all name only the website as page (2027-01-01).
- **Windows:** the stream `Zone.Identifier` of the file, entry `ReferrerUrl`; `HostUrl` is the address of the file. To verify with real files.
- It is lost easily: none of 655 files in a library had it, and 3D Butler does not copy it. So it is read from the original, before or while it is copied.
- Reading belongs in the platform layer.

To verify: whether files that the system itself unpacks from a downloaded archive have an address of their own.

## Out of scope

- "Add model": the browser hands over the files without what the system has stored with them.
- Linux.

## Open questions

None. Q-555 was answered by the user (2027-01-01); see `specs/open-questions.md`.
