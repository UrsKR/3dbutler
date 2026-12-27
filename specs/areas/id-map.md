# Where the old IDs went

Working list for the maintenance M3: the tests still name the old IDs; the code names the new ones. It is deleted when the tests are adapted. The old specs are in the tag `v1.3.0`; deferred requirements are in `specs/deferred.md`.
IDs that are not listed are unchanged.

## Categories (SPEC-017, SPEC-048, SPEC-062)

| Old | New |
|-----|-----|
| CAT-06 | DEP-08, DEP-09 |
| CAT-07 | DEP-02, DEP-05 |
| CAT-08 | withdrawn |
| CAT-11 | withdrawn; TRL-12 |
| DEP-01 | CAT-01 |
| DEP-07 | CAT-09, CAT-13 |
| DEP-10 | CAT-05, LIB-19 |
| DEP-11, DEP-12 | area "Adding and importing" |
| DEP-17, DEP-21 | area "Groups" |
| DEP-18 | dropped: describes that something was removed |
| TRL-06 | INE-12 |
| TRL-07 | TRL-07, MEM-08, SPL-01 |
| TRL-09 | INE-04; for groups KWO-09 |
| SPEC-017 D-1 | withdrawn; TRL-05, DEP-06 |
| SPEC-017 D-2 | CAT-09, CAT-04 |
| SPEC-017 D-3 | CAT-13 |
| SPEC-017 D-4, D-8 | LIB-16 |
| SPEC-017 D-5 | LIB-19 |
| SPEC-017 D-6 | DEP-08 |
| SPEC-017 D-7 | withdrawn; CAT-13, DEP-22 |
| SPEC-017 D-9 | DEP-08, CAT-12 |

| Old acceptance criteria | New |
|-----|-----|
| SPEC-017 AC-1, AC-2 | AC-CAT-01 |
| SPEC-017 AC-3, AC-9 | AC-CAT-09 |
| SPEC-017 AC-4 | AC-CAT-03 |
| SPEC-017 AC-5 | withdrawn |
| SPEC-017 AC-6 | AC-CAT-08, AC-CAT-09 |
| SPEC-017 AC-7 | AC-CAT-10 |
| SPEC-017 AC-8 | AC-CAT-11 |
| SPEC-017 AC-10, AC-12 | AC-CAT-17 |
| SPEC-017 AC-11 | withdrawn; AC-CAT-20, AC-CAT-21 |
| SPEC-048 AC-1 | AC-CAT-01, AC-CAT-02 |
| SPEC-048 AC-2, AC-3 | AC-CAT-03 |
| SPEC-048 AC-4 | AC-CAT-04, AC-CAT-05 |
| SPEC-048 AC-5, AC-6 | AC-CAT-08 |
| SPEC-048 AC-7 | AC-CAT-17 |
| SPEC-048 AC-8 | AC-CAT-18; its second half withdrawn (AC-CAT-20, AC-CAT-21) |
| SPEC-048 AC-9, AC-10 | area "Adding and importing" |
| SPEC-048 AC-11 | withdrawn |
| SPEC-048 AC-12, AC-13, AC-14 | AC-CAT-12, AC-CAT-17 |
| SPEC-048 AC-15 | AC-CAT-13 |
| SPEC-048 AC-16 | AC-CAT-14 |
| SPEC-048 AC-17, AC-21 | area "Groups" |
| SPEC-048 AC-18 | AC-CAT-15 |
| SPEC-048 AC-19 | AC-EDT-01 |
| SPEC-048 AC-20 | AC-CAT-19 |
| SPEC-048 AC-22 | AC-CAT-20 |
| SPEC-048 AC-23 | AC-CAT-21 |
| SPEC-062 AC-1, AC-2, AC-5 | AC-CAT-05, AC-EDT-01 |
| SPEC-062 AC-3 | AC-CAT-12 |
| SPEC-062 AC-4 | AC-CAT-14 |
| SPEC-062 AC-6 | AC-CAT-06 |
| SPEC-062 AC-7 | AC-DET-28 |
| SPEC-062 AC-8 | AC-EDT-01; trail: TRL-10 |
| SPEC-062 AC-9 | AC-CAT-13 |
| SPEC-062 AC-10 | AC-CAT-07 |

## Library, records and deleting (SPEC-001, SPEC-002, SPEC-029, SPEC-059 in part)

| Old | New |
|-----|-----|
| LIB-03, LIB-08 | area "Groups" |
| LIB-07 | area "Adding and importing" (ADD-01) |
| LIB-14, LIB-14a | area "File and part names" |
| LIB-15 | CAT-04 |
| LIB-17 | DEP-19, TRL-05 |
| MOD-04 | DET-05 |
| MOD-08 | TRS-02, TRS-05 |
| MOD-10 | dropped; MOD-07 |
| TRS-01a | TRS-01 |
| TRS-02a | withdrawn; TRS-05 |
| TRS-03 | LIB-19 |
| DLG-13 | TRS-05 |
| SUB-02 | SUB-02 (area "Details pages and editing") |
| SUB-03, SUB-04, SUB-05, SUB-06 | area "File and part names" |
| SUB-07 | OVR-08, PRV-05 |
| SUB-08, SUB-09 | area "Adding and importing" |
| SPEC-001 D-1 to D-6 | area "File and part names"; the undoing of D-5 also LIB-16 |
| SPEC-029 D-1, D-2 | INE-18, INE-11 |
| SPEC-029 D-3 | section "Decisions" |

| Old acceptance criteria | New |
|-----|-----|
| SPEC-001 AC-1 | AC-LIB-01 |
| SPEC-001 AC-2, AC-3 | AC-LIB-02 |
| SPEC-001 AC-4 | AC-LIB-03 |
| SPEC-001 AC-5 | AC-CAT-01 |
| SPEC-001 AC-7 | AC-CAT-09 |
| SPEC-001 AC-8 | AC-LIB-07 |
| SPEC-001 AC-9 | AC-LIB-04 |
| SPEC-001 AC-10 | AC-LIB-05 |
| SPEC-001 AC-11 | AC-LIB-06 |
| SPEC-001 AC-12 | withdrawn: such a folder is asked about; area "Sorting out folders" |
| SPEC-001 AC-6, AC-13, AC-14, AC-15, AC-16, AC-17, AC-18, AC-19, AC-20, AC-21, AC-22, AC-23 | area "File and part names" |
| SPEC-002 AC-1 | AC-LIB-10 |
| SPEC-002 AC-2 | AC-DET-15 |
| SPEC-002 AC-3 | AC-LIB-11 |
| SPEC-002 AC-4, AC-6 | AC-LIB-12 |
| SPEC-002 AC-5 | AC-LIB-13 |
| SPEC-002 AC-7 | dropped with MOD-10 |
| SPEC-029 AC-1, AC-2 | AC-LIB-15 |
| SPEC-029 AC-3 | AC-LIB-16 |
| SPEC-029 AC-4, AC-6 | AC-LIB-17 |
| SPEC-029 AC-5 | AC-LIB-18 |
| SPEC-029 AC-7 | AC-DET-22 |
| SPEC-059 AC-1, AC-2, AC-3, AC-4, AC-7, AC-9 | area "File and part names" |
| SPEC-059 AC-5 | area "Overview" |
| SPEC-059 AC-6, AC-8 | area "Adding and importing" |
| SPEC-059 AC-10 | AC-DET-09 |
| SPEC-061 AC-10 | AC-LIB-18 |

## File and part names (SPEC-027, SPEC-034, SPEC-045, SPEC-001 and SPEC-059 in part)

| Old | New |
|-----|-----|
| GCO-09, SPEC-025 AC-8 | GCO-09, AC-NAM-28, AC-NAM-29 |
| PRT-06 | SPEC-058 (deferred) |
| PRT-07 | LIB-14, rule 2 (before: rule 0) |
| PRT-10 | LIB-14, rules 3 and 6 |
| TDY-06 | LIB-16, PRT-02, LIB-14, TDY-02 |
| SUB-04 | PRT-09 |
| SUB-05 | PNF-01 |
| SUB-06 | LIB-14, PRT-11 |
| LIB-14 rule 0 | LIB-14, rule 2 |
| LIB-14 rule 1 | LIB-14, rules 1 and 3 |
| LIB-14 rule 2 | LIB-14, rules 4 and 5 |
| SPEC-001 D-1 | LIB-14a; the dialog: INE-08, INE-16 |
| SPEC-001 D-2, D-4, D-6 | LIB-14 |
| SPEC-001 D-3 | section "Decisions" |
| SPEC-001 D-5 | LIB-16 |
| SPEC-027 D-1 | PRT-01 |
| SPEC-027 D-2 | PRT-03 |
| SPEC-027 D-3 | PRT-09 |
| SPEC-027 D-4 | PRT-08 |
| SPEC-027 D-5 | PRT-05 |
| SPEC-027 D-6 | PRT-11 |
| SPEC-034 D-1 | TDY-02 |
| SPEC-034 D-2 | TDY-01, TDY-04 |
| SPEC-034 D-3 | TDY-03, TDY-05 |

| Old acceptance criteria | New |
|-----|-----|
| SPEC-001 AC-6 | AC-NAM-12 |
| SPEC-001 AC-13, AC-19 | AC-NAM-15 |
| SPEC-001 AC-14, AC-23 | AC-NAM-13 |
| SPEC-001 AC-15, AC-20 | AC-NAM-19 |
| SPEC-001 AC-16 | AC-NAM-14 |
| SPEC-001 AC-17, AC-21 | AC-NAM-20 |
| SPEC-001 AC-18 | AC-NAM-16 |
| SPEC-001 AC-22 | AC-NAM-18 |
| SPEC-027 AC-1 | AC-NAM-22 |
| SPEC-027 AC-2, AC-4, AC-8 | AC-NAM-01 |
| SPEC-027 AC-3, AC-7 | AC-NAM-07 |
| SPEC-027 AC-5 | AC-NAM-02 |
| SPEC-027 AC-6 | AC-NAM-21 |
| SPEC-027 AC-9 | AC-NAM-03 |
| SPEC-027 AC-10 | AC-NAM-04 |
| SPEC-034 AC-1, AC-3 | AC-NAM-22 |
| SPEC-034 AC-2 | AC-NAM-23 |
| SPEC-034 AC-4, AC-5, AC-7 | AC-NAM-24 |
| SPEC-034 AC-6 | AC-NAM-25 |
| SPEC-034 AC-8 | AC-NAM-13, TDY-02 |
| SPEC-045 AC-1, AC-2, AC-4, AC-7 | AC-NAM-08 |
| SPEC-045 AC-3, AC-6 | AC-NAM-10 |
| SPEC-045 AC-5 | AC-NAM-11 |
| SPEC-059 AC-1, AC-2 | AC-NAM-05 |
| SPEC-059 AC-3 | AC-NAM-02, AC-NAM-09 |
| SPEC-059 AC-4 | AC-NAM-17 |
| SPEC-059 AC-7 | AC-NAM-06 |
| SPEC-059 AC-9 | AC-NAM-03 |

## File types (SPEC-003, SPEC-012, SPEC-018, SPEC-020 to SPEC-023, SPEC-025)

| Old | New |
|-----|-----|
| FIL-01, FIL-03 | SUB-01, LIB-10, LIB-18 |
| FIL-06 | TRS-01 |
| FIL-07 | dropped; area "File and part names", section "Out of scope" |
| FIL-08 | dropped: describes the code |
| OTH-01 | FIL-04, DET-04 |
| OTH-02, STE-02, OPE-02, FUS-02 | FIL-10 |
| OTH-03 | FIL-05, TRS-01 |
| OTH-06, OBJ-04, STE-04, OPE-04, FUS-03, GCO-04 | FIL-02; area "Overview" (OVR-08) |
| OBJ-01, STE-01, OPE-01, FUS-01, FUS-05, GCO-01, GCO-05 | FIL-02, OTH-05 |
| OBJ-02 | FIL-02, PRV-01, PRV-06, PRV-07, PRV-11, PRV-12 |
| OBJ-03 | withdrawn |
| OBJ-05, FCP-01 | PRV-05 |
| FCP-02 | FCP-02, PRV-15 |
| GCO-08 | PRV-11, FCP-02 |
| GCO-10, GCO-11 | PRV-11, DET-09, PRV-14 |
| OBJ-06 | ADR-0001 |
| STE-03, OPE-03 | FIL-02, PRV-03 |
| STE-05, OPE-05, FCP-04, GCO-06 | section "Out of scope" |
| FUS-04, GCO-03 | FCP-03, PRV-05 |

| Old acceptance criteria | New |
|-----|-----|
| SPEC-003 AC-1 | AC-TYP-01 |
| SPEC-003 AC-2, AC-4 | AC-LIB-08; LIB-10, LIB-18 |
| SPEC-003 AC-3, AC-5 | AC-TYP-08 |
| SPEC-003 AC-6 | AC-TYP-06 |
| SPEC-003 AC-7 | AC-TYP-07 |
| SPEC-012 AC-1, AC-4 | AC-TYP-10 |
| SPEC-012 AC-2 | AC-PRV-13 |
| SPEC-012 AC-3 | AC-PRV-07 |
| SPEC-018 AC-1 | AC-TYP-01, AC-DET-08 |
| SPEC-018 AC-2 | AC-TYP-05 |
| SPEC-018 AC-3 | AC-TYP-04 |
| SPEC-018 AC-4 | AC-TYP-03 |
| SPEC-020 AC-1, SPEC-021 AC-1, SPEC-022 AC-1, SPEC-023 AC-1, SPEC-025 AC-1 | AC-TYP-03 |
| SPEC-020 AC-2 | AC-PRV-01 |
| SPEC-020 AC-3 | AC-PRV-04 |
| SPEC-020 AC-5 | AC-PRV-12 |
| SPEC-020 AC-4, SPEC-021 AC-4, SPEC-022 AC-4, SPEC-023 AC-3, SPEC-025 AC-5 | AC-TYP-02 |
| SPEC-020 AC-6 | area "Sorting out folders" |
| SPEC-021 AC-2, SPEC-022 AC-2, SPEC-023 AC-2 | AC-TYP-05 |
| SPEC-021 AC-3, SPEC-022 AC-3 | AC-PRV-08 |
| SPEC-022 AC-5 | AC-NAM-19 |
| SPEC-023 AC-4 | AC-TYP-10, AC-PRV-13 |
| SPEC-023 AC-5 | AC-TYP-01, AC-TYP-03 |
| SPEC-025 AC-2, AC-6 | AC-TYP-12 |
| SPEC-025 AC-3 | AC-TYP-11 |
| SPEC-025 AC-4 | AC-TYP-10 |
| SPEC-025 AC-7, AC-10 | AC-PRV-06 |
| SPEC-025 AC-9 | AC-PRV-19 |

## Groups (SPEC-014, SPEC-035, SPEC-043, SPEC-048 in part)

| Old | New |
|-----|-----|
| GRP-02 | MEM-02, MEM-03 |
| GRP-03, GRP-22 | MEM-05; DLG-23 |
| GRP-05, GRP-06, GRP-07, GRP-11, GRP-19, GRP-21, GRP-23, GRP-29 | withdrawn |
| GRP-08 | GRP-01 |
| GRP-14 | GRP-14 (area "Previews and thumbnails"), DET-03 |
| GRP-18 | TRS-02 |
| GRP-25 | GRP-26 |
| GRP-27, GRP-28, GRP-30, GRP-31, MEM-04 | area "Adding and importing" |
| LIB-03, LIB-08 | GRP-01; MEM-02, MEM-03 |
| DEP-17 | MEM-08 |
| DEP-21 | GRP-13, INE-21 |
| OWN-01, OWN-02 (SPEC-043) | GRP-32 |
| OWN-03 (SPEC-043) | GRP-33 |
| OWN-04, OWN-05 (SPEC-043) | GRP-34 |
| OWN-06 (SPEC-043) | GRP-35 |
| OWN-07 (SPEC-043) | GRP-36 |
| OWN-08 (SPEC-043) | GRP-01, GRP-26 |

| Old acceptance criteria | New |
|-----|-----|
| SPEC-014 AC-1 to AC-4, AC-20 | withdrawn |
| SPEC-014 AC-5 | AC-GRP-01 |
| SPEC-014 AC-6 | AC-GRP-02 |
| SPEC-014 AC-7 | AC-PRV-16 |
| SPEC-014 AC-8, AC-9 | AC-GRP-04 |
| SPEC-014 AC-10 | AC-GRP-10 |
| SPEC-014 AC-11 | AC-GRP-06 |
| SPEC-014 AC-12 | AC-GRP-07; area "Library, records and deleting" |
| SPEC-014 AC-13 | AC-GRP-11, AC-GRP-12 |
| SPEC-014 AC-14 | TRS-02 |
| SPEC-014 AC-15 | AC-GRP-20 |
| SPEC-014 AC-16 | AC-GRP-08 |
| SPEC-014 AC-17 | AC-GRP-09 |
| SPEC-014 AC-18, AC-19, AC-21 | area "Adding and importing" |
| SPEC-035 AC-1, AC-2 | AC-GRP-14 |
| SPEC-035 AC-3, AC-6 | AC-GRP-16 |
| SPEC-035 AC-4 | AC-GRP-08, AC-GRP-17 |
| SPEC-035 AC-5 | AC-GRP-18 |
| SPEC-035 AC-7 | AC-GRP-20 |
| SPEC-043 AC-1, AC-3, AC-4, AC-5 | AC-GRP-22 |
| SPEC-043 AC-2 | AC-GRP-23 |
| SPEC-043 AC-6, AC-7 | AC-GRP-24 |
| SPEC-048 AC-17 | AC-GRP-19 |
| SPEC-048 AC-21 | AC-GRP-05 |

## Keywords (SPEC-007, SPEC-051, SPEC-063 in part)

| Old | New |
|-----|-----|
| KEY-08 | area "Groups", section "Decisions"; section "Out of scope" |
| KEY-09 | section "Out of scope" |
| KWO-03 | INE-31, INE-05 |
| KWO-04 | KWO-09 |
| KWO-05 | INE-07 |
| KWO-06 | INE-13 |
| KWO-07 | SPEC-057 (deferred) |
| KWO-08 | INE-12 |
| INE-04, INE-05, INE-07, INE-12 to INE-15 | area "Editing in place" |

| Old acceptance criteria | New |
|-----|-----|
| SPEC-007 AC-1 | AC-KEY-01 |
| SPEC-007 AC-2 | AC-KEY-03 |
| SPEC-007 AC-3 | AC-KEY-12 |
| SPEC-007 AC-4 | AC-KEY-06 |
| SPEC-007 AC-5 | AC-KEY-02 |
| SPEC-007 AC-6 | AC-KEY-13 |
| SPEC-007 AC-7 | withdrawn |
| SPEC-007 AC-8 | AC-KEY-14 |
| SPEC-051 AC-1, AC-2 | AC-KEY-05 |
| SPEC-051 AC-3 | AC-EDT-02 |
| SPEC-051 AC-4 | AC-KEY-07 |
| SPEC-051 AC-5 | AC-EDT-01 |
| SPEC-051 AC-6 | AC-KEY-06, AC-EDT-01 |
| SPEC-051 AC-7 | AC-KEY-10 |
| SPEC-063 AC-18 | AC-KEY-12 |

## Adding and importing (SPEC-004, SPEC-050, SPEC-061, and SPEC-014, SPEC-035, SPEC-048, SPEC-059, SPEC-063 in part)

| Old | New |
|-----|-----|
| ADD-02 | area "What a folder is" |
| ADD-07 | area "Sorting out folders" |
| ADD-27 | ADD-08 |
| ADD-04, ADD-05, ADD-32 | withdrawn |
| ADD-10 | DLG-20 |
| ADD-20 | ADD-40, ADD-48 |
| ADD-22 | ADD-21 |
| ADD-23 | DEP-11, ADD-11 |
| ADD-25 | ADD-46 |
| ADD-26 | SPEC-064 (roadmap step 26) |
| ADD-30 | `specs/deferred.md` |
| ADD-31 | SPEC-065 (roadmap step 27b) |
| ADD-41 | DLG-31, ADD-40 |
| ADD-42 | DEP-12 |
| ADD-43 | SUB-08, ADD-13 |
| ADD-44 | ADD-06 |
| CLN-01 to CLN-03, CLN-05, CLN-08, CLN-09, CLN-12, CLN-13, CLN-20, CLN-22 | area "Sorting out folders" |
| ADD-08, CLN-04, CLN-06, CLN-07, CLN-10 | area "What a folder is" |
| CLN-11 | ADD-11, CLN-15 |
| CLN-19 | CLN-14, DEP-11 |
| CLN-21 | dropped: describes the look |
| DEP-06 | area "Categories"; ADD-11 |
| DLG-22 | DLG-20 |
| DLG-27, DLG-38 | dropped: the names are used in the requirements |
| DLG-30 | ADD-40 |
| DLG-32 | CLN-18 |
| DLG-34 | ADD-48, ADD-47, ADD-28 |
| DLG-35 | DLG-23 |
| DLG-36 | DLG-24 |
| DLG-01 to DLG-12 | area "Dialogs, appearance, guidance" |
| GRP-27 | CLN-10, CLN-18 |
| GRP-30 | CLN-10, ADD-45, ADD-08 |
| GRP-31 | ADD-28, ADD-24 |
| INE-29 | MEM-05, DLG-37 |
| LIB-07 | ADD-01 |
| MEM-04 | DLG-23 |

| Old acceptance criteria | New |
|-----|-----|
| SPEC-004 AC-1, AC-18 | AC-ADD-01 |
| SPEC-004 AC-2 | AC-ADD-02 |
| SPEC-004 AC-3 | area "Sorting out folders" |
| SPEC-004 AC-4 | AC-ADD-05 |
| SPEC-004 AC-5 | AC-ADD-06 |
| SPEC-004 AC-6 | AC-ADD-20, AC-ADD-23 |
| SPEC-004 AC-7, AC-19 | AC-ADD-23 |
| SPEC-004 AC-8, AC-13, AC-22 | AC-ADD-14 |
| SPEC-004 AC-9, AC-10 | AC-ADD-10 |
| SPEC-004 AC-11 | AC-ADD-13 |
| SPEC-004 AC-12, AC-17 | AC-ADD-03 |
| SPEC-004 AC-14 | AC-ADD-11, AC-LIB-02 |
| SPEC-004 AC-15, AC-16 | AC-ADD-15 |
| SPEC-004 AC-20 | AC-ADD-24 |
| SPEC-004 AC-21 | AC-ADD-10, AC-ADD-20 |
| SPEC-014 AC-18 | AC-FLD-04 |
| SPEC-014 AC-19 | AC-ADD-22 |
| SPEC-014 AC-21 | AC-ADD-23 |
| SPEC-048 AC-9 | AC-ADD-20 |
| SPEC-048 AC-10 | AC-ADD-12 |
| SPEC-050 AC-1 to AC-7, AC-9 | area "Sorting out folders" |
| SPEC-050 AC-8 | AC-FLD-04, AC-ADD-21 |
| SPEC-050 AC-10, AC-12 | AC-ADD-21 |
| SPEC-050 AC-11 | AC-ADD-17 |
| SPEC-050 AC-13 | AC-ADD-25 |
| SPEC-050 AC-14 | AC-ADD-26 |
| SPEC-050 AC-15 | AC-ADD-27 |
| SPEC-059 AC-6 | AC-ADD-13 |
| SPEC-059 AC-8 | AC-ADD-04 |
| SPEC-061 AC-1 to AC-9 | area "Dialogs, appearance, guidance" |
| SPEC-061 AC-20 | AC-ADD-05, AC-ADD-07 |
| SPEC-061 AC-21 | AC-ADD-07 |
| SPEC-061 AC-22 | DLG-20, DLG-23 |
| SPEC-061 AC-23, AC-34, AC-36 | AC-ADD-16 |
| SPEC-061 AC-24 | AC-ADD-06 |
| SPEC-061 AC-25, AC-26 | AC-ADD-08 |
| SPEC-061 AC-30 | AC-ADD-10 |
| SPEC-061 AC-31 | AC-ADD-11 |
| SPEC-061 AC-32 | AC-ADD-17 |
| SPEC-061 AC-33 | AC-ADD-20 |
| SPEC-061 AC-35 | AC-ADD-14 |

## Sorting out folders (SPEC-041, SPEC-050, SPEC-060, and SPEC-004 in part)

| Old | New |
|-----|-----|
| ADD-02 (reported folders) | ADD-50 |
| CLN-05 | withdrawn |
| CLN-09 | ADD-50 |
| CLN-22 | CLN-01 |
| FIX-07 | ADD-07 |
| SPL-06 | SPL-03, SPL-08 |
| SPL-11 | CLN-06, CLN-33, CLN-29 |
| SPL-07 | area "What a folder is" |
| SPL-12 | SPL-04, SPL-05 |
| SPL-13 | SPL-10 |
| SPL-15 | SPL-01; the look is dropped |

New IDs for parts of old ones: ADD-50 (from ADD-07), CLN-25 (from the terms of SPEC-050), CLN-26 (from CLN-03), CLN-28 and
CLN-31 (from CLN-12), CLN-29 and CLN-33 (from CLN-06), CLN-30 (from CLN-12 and CLN-17), CLN-32 (from the details of step 20e), CLN-34 (Q-440).

| Old acceptance criteria | New |
|-----|-----|
| SPEC-004 AC-3 | AC-SRT-19 |
| SPEC-020 AC-6 | AC-SRT-21 |
| SPEC-041 AC-1, AC-3, AC-4 | AC-SRT-21 |
| SPEC-041 AC-2 | AC-SRT-19, FIX-01 |
| SPEC-041 AC-5, AC-6, AC-7 | AC-SRT-22 |
| SPEC-041 AC-8 | AC-SRT-23 |
| SPEC-041 AC-9 | AC-SRT-20 |
| SPEC-050 AC-1 | AC-FLD-01, AC-SRT-01 |
| SPEC-050 AC-2 | AC-FLD-04, AC-SRT-04 |
| SPEC-050 AC-3 | AC-FLD-04, AC-SRT-04 |
| SPEC-050 AC-4 | AC-SRT-06 |
| SPEC-050 AC-5 | withdrawn |
| SPEC-050 AC-6 | AC-SRT-18 |
| SPEC-050 AC-7 | AC-FLD-05, AC-SRT-07 |
| SPEC-050 AC-9 | AC-FLD-06, AC-SRT-08 |
| SPEC-060 AC-1, AC-7 | AC-SRT-11 |
| SPEC-060 AC-2 | AC-SRT-12 |
| SPEC-060 AC-3, AC-4 | AC-SRT-13 |
| SPEC-060 AC-5 | SPL-03, AC-SRT-06 |
| SPEC-060 AC-6 | AC-SRT-17 |
| SPEC-060 AC-8 | AC-SRT-14 |
| SPEC-060 AC-9 | AC-SRT-14, AC-SRT-18 |
| SPEC-060 AC-10, AC-11 | AC-SRT-15 |
| SPEC-060 AC-12 | AC-SRT-16 |

## Editing in place (SPEC-048, SPEC-051, SPEC-062, SPEC-063 in part)

New IDs for parts of old ones: INE-31 (from KWO-03, TRL-05 and INE-02), INE-32 (from DEP-14, KWO-01 and INE-05), INE-33 (from
INE-05), INE-34 (from DEP-14, INE-06 and INE-07). What SPEC-063 says about single fields is in area "Details pages and editing".

| Old acceptance criteria | New |
|-----|-----|
| SPEC-063 AC-3 | AC-EDT-05 |
| SPEC-063 AC-9, AC-11 | AC-EDT-03, AC-EDT-04 |
| SPEC-063 AC-12, AC-13 | AC-EDT-07 |

## Overview (SPEC-005, and SPEC-018, SPEC-031, SPEC-059 in part)

| Old | New |
|-----|-----|
| OVR-03 | OVR-02 |
| OVR-08a | withdrawn |
| OVR-10 | OVR-17, OVR-11 |
| OVR-13 | DEP-02 |
| OVR-14 | DEP-03 |
| OVR-20 | section "Out of scope" |
| OWN-01, OWN-03 (SPEC-031) | unchanged |
| OWN-02 (SPEC-031) | OWN-01, INE-06 |
| OWN-08 (SPEC-031) | OWN-01 |
| OWN-06 (SPEC-031) | section "Decisions" |
| OWN-07 (SPEC-031) | OVR-04 |
| OWN-09 (SPEC-031) | OWN-05; area "Groups", section "Decisions" |
| SUB-07 (filter) | OVR-08 |

New IDs for parts of old ones: OVR-21 (from OVR-04, OVR-05, OWN-04), OVR-22 (from OVR-04, OVR-07).

| Old acceptance criteria | New |
|-----|-----|
| SPEC-005 AC-1 | AC-OVR-01 |
| SPEC-005 AC-2 | AC-OVR-05 |
| SPEC-005 AC-2a | AC-OVR-08 |
| SPEC-005 AC-3 | AC-OVR-06 |
| SPEC-005 AC-4 | AC-OVR-04 |
| SPEC-005 AC-5 | AC-OVR-02 |
| SPEC-005 AC-6 | AC-OVR-07 |
| SPEC-005 AC-8 | AC-CAT-03 |
| SPEC-005 AC-9 | AC-OVR-13 |
| SPEC-005 AC-10 | AC-OVR-12 |
| SPEC-031 AC-1, AC-2, AC-9 | AC-DET-33 |
| SPEC-031 AC-3 | AC-DET-17 |
| SPEC-031 AC-4, AC-5, AC-7 | AC-OVR-03 |
| SPEC-031 AC-6 | AC-OVR-08 |
| SPEC-031 AC-8 | AC-OVR-05 |
| SPEC-059 AC-5 | AC-OVR-07 |

## Details pages and editing (SPEC-006, SPEC-036, SPEC-044, SPEC-063, and parts of others)

| Old | New |
|-----|-----|
| DET-03 | DET-03, PRV-11 (area "Previews and thumbnails") |
| DET-05a | LIB-14a, INE-08 |
| DET-07, DET-08 | withdrawn |
| DET-09 | DET-09, PRV-15 (area "Previews and thumbnails") |
| DET-11 | DET-11, INE-26, FIL-09, FIL-10 |
| DET-12 | dropped: a member leads to its group (GRP-15) |
| DET-14 | TRL-05 |
| DET-15 | LCS-01 |
| DET-16, IMG-07 | DET-04 |
| INE-01 | DET-05 |
| INE-03 | INE-02 |
| INE-04 (pen icon) | INE-02 |
| INE-10 | DET-11, INE-09 |
| INE-22 | DET-02a |
| INE-24 | area "Dialogs, appearance, guidance" |
| INE-28 | INE-21 |
| COL-02 | COL-01 |
| COL-03 | COL-05 |
| COL-04 | withdrawn; SPEC-056 |
| COL-07 | COL-01 |
| COL-08 | COL-05 |
| COL-09 | COL-06 |
| LCS-02 to LCS-04 | LCS-01 |
| LCS-06 | INE-06 |
| LCS-09 | LCS-08 and the table of licenses |
| LCS-11 | LCS-10 |
| LCS-13 | LCS-10; section "Decisions" |

New IDs for parts of old ones: DET-17 (from INE-27), DET-18 (from DET-09 and PRT-03).

| Old acceptance criteria | New |
|-----|-----|
| SPEC-006 AC-1 | AC-DET-01 |
| SPEC-006 AC-2 | AC-DET-18 |
| SPEC-006 AC-3, AC-6 | AC-DET-05 |
| SPEC-006 AC-4 | AC-PRV-08 |
| SPEC-006 AC-5 | AC-DET-04 |
| SPEC-006 AC-7 | AC-EDT-05 |
| SPEC-006 AC-8 | AC-DET-21 |
| SPEC-006 AC-9 | AC-DET-08, AC-DET-10 |
| SPEC-006 AC-10 | AC-DET-02 |
| SPEC-036 AC-1 to AC-5 | AC-DET-29 |
| SPEC-036 AC-6 | AC-DET-17 |
| SPEC-036 AC-7 to AC-9 | AC-DET-30 |
| SPEC-036 AC-10 to AC-13 | AC-DET-31, AC-DET-29 |
| SPEC-036 AC-14 | AC-DET-32 |
| SPEC-044 AC-1, AC-2, AC-7 | AC-DET-11 |
| SPEC-044 AC-3, AC-5, AC-6, AC-8, AC-9 | AC-DET-12 |
| SPEC-044 AC-4 | withdrawn; SPEC-056 |
| SPEC-044 AC-10 | AC-DET-13 |
| SPEC-046 AC-7 | AC-DET-08 |
| SPEC-063 AC-1, AC-2 | AC-DET-15 |
| SPEC-063 AC-4 | AC-LIB-13 |
| SPEC-063 AC-5 | AC-DET-18 |
| SPEC-063 AC-6 | AC-DET-19 |
| SPEC-063 AC-7 | AC-GRP-11, AC-DET-15 |
| SPEC-063 AC-8 | AC-DET-22, AC-DET-10 |
| SPEC-063 AC-10 | AC-DET-28 |
| SPEC-063 AC-14 | AC-DET-20 |
| SPEC-063 AC-15 | AC-DET-23 |
| SPEC-063 AC-16 | AC-DET-25 |
| SPEC-063 AC-17 | AC-DET-26 |
| SPEC-063 AC-19 | AC-DET-24 |
| SPEC-063 AC-20 | AC-DET-27 |
| SPEC-063 AC-21 | AC-DET-03, AC-DET-07 |

## Previews and thumbnails (SPEC-009, SPEC-012, SPEC-046, and parts of others)

| Old | New |
|-----|-----|
| PRV-02 | PRV-01 |
| PRV-08 | PRV-01 |
| PRV-09, PRV-10 | section "Out of scope" |
| IMG-01 | FIL-02, PRV-05; files in sub-folders count since SUB-07 |
| IMG-02 | DET-09 |
| IMG-03 | PRV-05, GRP-14 |
| SPEC-009 D-1, D-2, D-5 | PRV-04, PRV-13, section "Technical notes" |
| SPEC-009 D-3 | PRV-07, PRV-03, PRV-05 |
| SPEC-009 D-4 | PRV-12, PRV-06 |
| SPEC-009 D-6 | PRV-11, DET-03 |
| SPEC-009 D-7 | DET-09, PRV-14, PRV-15 |
| SPEC-009 D-8 | PRV-04 |

New IDs for parts of old ones: PRV-14 and PRV-15 (from SPEC-009 D-7 and GCO-10).

| Old acceptance criteria | New |
|-----|-----|
| SPEC-009 AC-1, AC-2 | AC-PRV-01 |
| SPEC-009 AC-3 | AC-PRV-02 |
| SPEC-009 AC-4 | AC-PRV-08 |
| SPEC-009 AC-5 | AC-PRV-22 |
| SPEC-009 AC-6 | AC-PRV-12 |
| SPEC-009 AC-7 | AC-PRV-23 |
| SPEC-009 AC-8 | AC-PRV-03 |
| SPEC-046 AC-1 | AC-PRV-18 |
| SPEC-046 AC-2 | AC-PRV-12 |
| SPEC-046 AC-3 | dropped: images in sub-folders count since SUB-07 |
| SPEC-046 AC-4 | AC-PRV-19 |
| SPEC-046 AC-5 | AC-PRV-05 |
| SPEC-046 AC-6 | AC-PRV-22 |
| SPEC-046 AC-8 | AC-PRV-13 |

## Dialogs, appearance, guidance (SPEC-032, SPEC-052, SPEC-055, SPEC-061 and SPEC-063 in part)

| Old | New |
|-----|-----|
| APP-01, APP-02 (SPEC-032) | APR-01 |
| APP-03 (SPEC-032) | APR-02 |
| APP-04 (SPEC-032) | APR-03 |
| APP-05 (SPEC-032) | APR-04 |
| APP-06 (SPEC-032) | APR-03, APR-05 |
| APP-07 (SPEC-032) | APR-01 |
| GDE-04 | withdrawn |
| GDE-06, GDE-15 | GDE-01 |
| GDE-10 | GDE-08 |
| GDE-12 | GDE-01, GDE-13 |
| GDE-16 | GDE-14 |
| GDE-17 | GDE-02, GDE-13, GDE-01 |
| NEW-03 | NEW-07; section "Decisions" |
| NEW-04 | NEW-01; section "Technical notes" |
| DLG-04 | DLG-03, DLG-04 |
| DLG-09 | DLG-14, INE-05 |
| DLG-13 | TRS-05 |
| INE-24 | APR-06 |

New IDs for parts of old ones: DLG-14 (from DLG-09), DLG-15 (from DLG-02), DLG-16 and DLG-17 (from the notes of SPEC-061). GDE-18 is new.
APR replaces APP, which SPEC-038 also uses.

| Old acceptance criteria | New |
|-----|-----|
| SPEC-032 AC-1 | AC-DLG-16 |
| SPEC-032 AC-2, AC-3 | AC-DLG-15 |
| SPEC-032 AC-4 | AC-DLG-17 |
| SPEC-052 AC-1, AC-4, AC-5 | AC-DLG-19 |
| SPEC-052 AC-2 | AC-DLG-21 |
| SPEC-052 AC-3, AC-10 | AC-DLG-20 |
| SPEC-052 AC-6, AC-8 | AC-DLG-25 |
| SPEC-052 AC-7 | AC-DLG-26 |
| SPEC-052 AC-9 | AC-DLG-22, AC-DLG-24 |
| SPEC-052 AC-11 | AC-DLG-23 |
| SPEC-055 AC-1, AC-2 | AC-DLG-28 |
| SPEC-055 AC-3 | AC-DLG-29 |
| SPEC-055 AC-4 | NEW-07 |
| SPEC-055 AC-5 | AC-DLG-30 |
| SPEC-061 AC-1 | AC-DLG-01 |
| SPEC-061 AC-2 | AC-DLG-03 |
| SPEC-061 AC-3 | AC-DLG-04 |
| SPEC-061 AC-4 | AC-DLG-02 |
| SPEC-061 AC-5 | AC-DLG-12 |
| SPEC-061 AC-6 | AC-DLG-08 |
| SPEC-061 AC-7 | AC-DET-21, AC-DET-26 |
| SPEC-061 AC-8 | AC-DLG-14 |
| SPEC-061 AC-9 | AC-DLG-11 |

## Settings, start, window (SPEC-011, SPEC-015, SPEC-016, SPEC-039)

| Old | New |
|-----|-----|
| SET-02 | SET-01, LIB-01 |
| SET-03, SET-10 | withdrawn |
| SET-08 | RUN-02; section "Decisions" |
| SET-12 | SET-07, SET-09 |
| SET-13 | SET-14 |
| SET-16 | SET-15 |
| RUN-03, RUN-04, RUN-09 | RUN-01 |
| RUN-05 (port of another program) | RUN-10 |
| LCH-02, LCH-03, LCH-11 | LCH-01 |
| LCH-04 | WIN-02, WIN-04, LCH-08; section "Decisions" |
| LCH-05 | withdrawn |
| LCH-10 | RUN-05, WIN-02 |
| LCH-12, WIN-10 | not a requirement for the user; the platform layer is NFR-04 |
| LCH-13 | LCH-13 (area "Distribution and test systems") |
| WIN-05 | LCH-08 |
| WIN-07 | RUN-01 |
| WIN-08 | WIN-01 |
| WIN-11 | APP-01 (area "Distribution and test systems") |

New IDs for parts of old ones: RUN-10 (from RUN-05), LCH-15 (from LCH-06). SET-20 and SET-21 are new.

| Old acceptance criteria | New |
|-----|-----|
| SPEC-011 AC-1 | AC-SET-04 |
| SPEC-011 AC-2 | AC-SET-09 |
| SPEC-011 AC-3 | AC-SET-01 |
| SPEC-011 AC-4, AC-6 | AC-SET-11 |
| SPEC-011 AC-5 | withdrawn |
| SPEC-011 AC-7 | AC-SET-12 |
| SPEC-011 AC-8 | AC-SET-06 |
| SPEC-011 AC-9 | AC-SET-07 |
| SPEC-011 AC-10 | AC-SET-10 |
| SPEC-011 AC-11 | AC-DLG-06 |
| SPEC-015 AC-1, AC-2 | AC-SET-13 |
| SPEC-015 AC-3 | AC-SET-14 |
| SPEC-015 AC-4, AC-5 | AC-SET-17 |
| SPEC-016 AC-1, AC-2, AC-4 to AC-6 | AC-SET-25 |
| SPEC-016 AC-3 | AC-SET-27; section "Technical notes" |
| SPEC-016 AC-7, AC-8, AC-11 | AC-SET-23, AC-SET-24 |
| SPEC-016 AC-9 | AC-SET-15 |
| SPEC-016 AC-10 | AC-SET-28 |
| SPEC-016 AC-12 | AC-SET-26 |
| SPEC-039 AC-1, AC-7, AC-9 | AC-SET-13 |
| SPEC-039 AC-2 | AC-SET-14 |
| SPEC-039 AC-3, AC-6 | AC-SET-21 |
| SPEC-039 AC-4 | AC-SET-22 |
| SPEC-039 AC-5 | AC-SET-23 |
| SPEC-039 AC-8 | AC-SET-20 |

## Distribution and test systems (SPEC-028, SPEC-038, SPEC-040)

| Old | New |
|-----|-----|
| XPT-04, XPT-05 | XPT-01 |
| XPT-07 | done with step 6a; no requirement any more |
| APP-03 (SPEC-038, no "Create launcher") | LCH-06 |
| APP-07 (SPEC-038, no internet access) | APP-07; NFR-01 |
| BRW-03 | BRW-01; section "Decisions" |
| BRW-04 | BRW-01 |

`APP` now only means the requirements of SPEC-038; those of SPEC-032 are called `APR`. APP-08 to APP-11 and XPT-09 are new.

| Old acceptance criteria | New |
|-----|-----|
| SPEC-028 AC-1, AC-2 | AC-DIS-09 |
| SPEC-028 AC-3 | done with step 6a |
| SPEC-038 AC-1 | AC-DIS-01 |
| SPEC-038 AC-2 | AC-DIS-04 |
| SPEC-038 AC-3 | AC-DIS-05 |
| SPEC-040 AC-1, AC-2 | AC-DIS-07 |

## Vision and constraints (SPEC-000)

| Old | New |
|-----|-----|
| NFR-02 | NFR-01 |
| NFR-07 | RUN-02 |
| Glossary: Model directory | model folder |
| Glossary: Sidecar file | record |
| Glossary: Subcategory | level of a category (CAT-01) |
| Scope of the first version | dropped: all areas together say what 3D Butler does |

SPEC-000 had no acceptance criteria; AC-VIS-01 to AC-VIS-08 are new.
