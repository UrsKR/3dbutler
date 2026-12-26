# Specifications

## How specs are written

- One file per feature area, named `SPEC-NNN-short-name.md`, based on `_template.md`.
- Requirements use the form "The system shall ..." and carry a stable ID
  (prefix per spec, e.g. `LIB-01`). IDs are never reused.
- Priority per requirement: **Must** (needed for the first usable version),
  **Should** (planned, not blocking), **Could** (nice to have).
- Acceptance criteria use Given / When / Then and reference requirement IDs.
- Open questions live in the spec (section "Open questions") and are mirrored in
  `open-questions.md` with the same ID (`Q-NNN`).
- What holds for two or more areas is written once (user, 2026-12-26). If it belongs to one of them, the others name its ID,
  e.g. LIB-05 for names of folders. If it belongs to none and is more than a rule or two, it gets a spec of its own on
  which the others are based, e.g. `areas/folder-kinds.md` or `areas/editing-in-place.md`. Rules that only look alike stay apart, and the specs say why.
  Every new or revised spec is compared with the area specs already revised before the user reviews it (user, 2026-12-26).
- Requirements with priority `Deferred` are kept for later and not implemented.
- Requirements marked *(derived)* were not stated by the user but are inferred
  as necessary. They need explicit confirmation.

## Index

| Spec | Title | Status |
|------|-------|--------|
| [SPEC-000](SPEC-000-vision-and-constraints.md) | Vision, scope, constraints, glossary | Approved (step 1) |
| [SPEC-001](SPEC-001-library-storage.md) | Library storage and directory structure | Implemented |
| [SPEC-002](SPEC-002-model-record.md) | Model record (metadata) | Implemented |
| [SPEC-003](SPEC-003-model-files.md) | Model files and file types | Implemented |
| [SPEC-004](SPEC-004-adding-models.md) | Adding, discovering and importing models | Implemented (ADD-48 in step 4c) |
| [SPEC-005](SPEC-005-model-overview.md) | Model overview | Implemented (OVR-17 in step 4c) |
| [SPEC-006](SPEC-006-model-details.md) | Model details page | Implemented |
| [SPEC-007](SPEC-007-keywords.md) | Keywords | Implemented |
| [SPEC-008](SPEC-008-source-link-metadata.md) | Source link and metadata fetch | Withdrawn (2026-12-17) |
| [SPEC-009](SPEC-009-model-preview.md) | Model preview (STL, 3MF) | Implemented |
| [SPEC-010](SPEC-010-slicer-handover.md) | Slicer handover | Withdrawn (2026-12-14) |
| [SPEC-011](SPEC-011-settings.md) | Settings | Implemented |
| [SPEC-012](SPEC-012-freecad-preview.md) | FreeCAD (FCStd) preview picture | Implemented (step 3d) |
| [SPEC-013](SPEC-013-foundry-import.md) | Import from foundry sites | Withdrawn (2026-12-17) |
| [SPEC-014](SPEC-014-groups.md) | Groups of models | Implemented (step 5, version 0.5.0; GRP-23 withdrawn) |
| [SPEC-015](SPEC-015-terminal-launch.md) | Starting 3D Butler from the terminal | Implemented |
| [SPEC-016](SPEC-016-launchers.md) | Launchers (Dock, Start menu, applications menu) | Implemented (step 8; open: check of 8b on Windows) |
| [SPEC-017](SPEC-017-categories.md) | Categories and subcategories | Implemented |
| [SPEC-018](SPEC-018-other-files.md) | Other files | Implemented |
| [SPEC-019](SPEC-019-license-readme-files.md) | Showing README and LICENSE file contents | Draft (step 29) |
| [SPEC-020](SPEC-020-filetype-obj.md) | File type: OBJ | Implemented (9a, 0.9.0) |
| [SPEC-021](SPEC-021-filetype-step.md) | File type: STEP | Implemented (step 14a) |
| [SPEC-022](SPEC-022-filetype-openscad.md) | File type: OpenSCAD | Implemented (9b, 0.9.1) |
| [SPEC-023](SPEC-023-filetype-fusion.md) | File type: Fusion F3D and F3Z | Implemented (9b, 0.9.1) |
| [SPEC-024](SPEC-024-filetype-lychee.md) | File type: Lychee LYS | Deferred |
| [SPEC-025](SPEC-025-filetype-gcode.md) | File type: G-code | Implemented (step 14b) |
| [SPEC-026](SPEC-026-filetype-freecad-backup.md) | File type: FreeCAD backup | Withdrawn |
| [SPEC-027](SPEC-027-parts.md) | Parts (part names for files) | Implemented |
| [SPEC-028](SPEC-028-cross-platform-tests.md) | Automated tests on Windows and Linux | Implemented (step 6a, version 0.6.0) |
| [SPEC-029](SPEC-029-system-trash.md) | Deleting files and models | Implemented |
| [SPEC-030](SPEC-030-markdown-description.md) | Description as Markdown | Draft (step 28) |
| [SPEC-031](SPEC-031-own-creations.md) | Own creations | Implemented (step 7, version 0.7.0) |
| [SPEC-032](SPEC-032-appearance.md) | Appearance (light, dark, follow system) | Implemented (step 2f+) |
| [SPEC-033](SPEC-033-fast-3mf-reader.md) | Faster reading of large 3MF files | Deferred |
| [SPEC-034](SPEC-034-tidy-file-names.md) | Tidying file names | Implemented |
| [SPEC-035](SPEC-035-group-membership.md) | Managing group membership | Implemented (step 5f, version 0.5.5) |
| [SPEC-036](SPEC-036-license-summary.md) | License links and suggestions | Implemented (step 6b, version 0.6.0) |
| [SPEC-037](SPEC-037-icon-refinements.md) | Icon refinements (small sizes, macOS margins) | Draft (step 31) |
| [SPEC-038](SPEC-038-downloadable-apps.md) | Downloadable applications | Implemented (step 8, 8d to 8f) |
| [SPEC-039](SPEC-039-own-window.md) | Own application window | Implemented (step 10, version 1.0.0; open: KDE check of the branch `stable`) |
| [SPEC-040](SPEC-040-homebrew-tap.md) | Homebrew tap (macOS) | Implemented (step 12) |
| [SPEC-041](SPEC-041-folder-fixes.md) | Fixing folder problems from the problems list | Implemented (step 8g, version 0.8.5) |
| [SPEC-042](SPEC-042-languages.md) | Languages of the user interface | Deferred |
| [SPEC-043](SPEC-043-group-own-files-to-members.md) | Moving a group's own model files into member folders | Implemented (9c, 0.9.2) |
| [SPEC-044](SPEC-044-collapsible-members.md) | Collapsible sections on the group and model pages | Implemented (step 15) |
| [SPEC-045](SPEC-045-part-names-instead-of-file-names.md) | Part names instead of file names | Implemented (step 16) |
| [SPEC-046](SPEC-046-images-as-thumbnails.md) | Images as thumbnails | Implemented (step 11) |
| [SPEC-047](SPEC-047-zip-archives.md) | ZIP archives in model folders | Draft (step 27a) |
| [SPEC-048](SPEC-048-deeper-categories.md) | Folders deeper than category and subcategory | Implemented (step 18) |
| [SPEC-049](SPEC-049-models-inside-models.md) | Model folders inside model folders | Withdrawn (replaced by SPEC-059 and SPEC-050) |
| [SPEC-050](SPEC-050-guided-cleanup.md) | What is this folder? Sorting an unsorted library | Implemented (steps 20c to 20g) |
| [SPEC-051](SPEC-051-keywords-from-overview.md) | Keywords from the overview | Implemented (step 21); KWO-09 checked by the user |
| [SPEC-052](SPEC-052-user-guidance.md) | New user experience | Implemented (step 22) |
| [SPEC-053](SPEC-053-homebrew-cask-automation.md) | Automatic update of the Homebrew cask | Deferred |
| [SPEC-054](SPEC-054-flatpak-updates.md) | Updates for the Flatpak (Linux) | Deferred |
| [SPEC-055](SPEC-055-whats-new.md) | What's new after an update | Implemented (step 13) |
| [SPEC-056](SPEC-056-collapse-all.md) | "Collapse all" and "Expand all" on the group page | Deferred |
| [SPEC-057](SPEC-057-bulk-keywords.md) | Keywords for several models at once | Deferred |
| [SPEC-058](SPEC-058-part-names-by-pattern.md) | Part names from file names by a regular expression | Deferred |
| [SPEC-059](SPEC-059-files-in-sub-folders.md) | Files in a model's sub-folders | Implemented (step 20b) |
| [SPEC-060](SPEC-060-split-into-models.md) | Splitting a model into several models | Implemented (steps 20a, 20g) |
| [SPEC-061](SPEC-061-dialogs-and-shortcuts.md) | Dialogs and keyboard shortcuts | Implemented (steps 23a to 23c) |
| [SPEC-062](SPEC-062-trail-and-category-chips.md) | Navigation trail and category chips | Implemented (step 24) |
| [SPEC-063](SPEC-063-editing-in-place.md) | Editing in place on the details page | Implemented (step 25) |

Open questions: [open-questions.md](open-questions.md)
Architecture decisions: [../docs/adr/](../docs/adr/)
