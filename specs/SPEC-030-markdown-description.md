# SPEC-030: Description as Markdown

- Status: Deferred (user, 2026-12-30). Earlier: Deferred (2026-12-14, Q-081), then planned as a roadmap step (2026-12-26)
- Related: SPEC-006 (DET-10)

## Purpose

Show a model's description with formatting (headings, lists, links) instead of
plain text.

## Why deferred until now

Needs a Markdown library (to be chosen and verified: license, offline use, safe
handling of embedded HTML). Until then the description is plain text with its
line breaks (DET-10).

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| MDD-01 | The system shall render the description as Markdown. | Draft |
| MDD-02 | Rendering shall not load remote content (no remote images) and shall not execute embedded HTML or scripts (NFR-02). | Draft |
| MDD-03 | Links in the description open in a new browser tab. | Draft |
