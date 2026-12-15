# SPEC-033: Faster reading of large 3MF files

- Status: Deferred (user, 2026-12-15: keep the three.js loader for now and see whether slow 3MF files are a problem in real use; task 3c)
- Related: SPEC-009 (PRV-02, PRV-07)

## Purpose

Some slicer project files load slowly. Measured on 2026-12-15 with a 16.6 MB slicer
project from the user's collection (103 MB of model XML after unpacking), in Chromium
on an Apple M1 Pro:

| Phase | Time |
|-------|------|
| Unpacking (fflate) | 0.65 s |
| General XML parser (DOMParser) | about 2.2 s for the largest part (71 MB) |
| three.js 3MF loader in total | 5.4 to 5.6 s |
| A dedicated reader for vertices and triangles (regular expressions) | 0.6 s for the largest part |

## Idea

Replace the three.js 3MF loader with a lean reader of our own that only extracts
vertices, triangles, components, build items with their transforms, and the unit.
Expected total for the measured file: about 2 s instead of 5.6 s. Colours stay
deferred (PRV-09). The reader could run in a web worker, which keeps the page
responsive (a worker has no DOMParser, so this needs the own reader).

## When to resume

When the user finds slow 3MF files a problem in real use.
