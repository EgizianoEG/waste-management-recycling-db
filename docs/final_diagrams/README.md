# Final diagram set — print guide

**16 sheets · 13 legible at A3 · 3 poster-grade by design.**

Everything here is **generated** from the 28-entity catalog (`12_entity_catalog_28.md`), which is the
single source of truth. The Graphviz generators and their consistency checks live in the ERD lead's
working folder and are not committed to this repo. **Do not edit these files directly** — they are
overwritten on every rebuild. Request a regenerate instead.

Single-image versions of each diagram (one complete PNG per topic, nothing split across sheets) are in
[`complete/`](./complete/).

Effective text size is measured from each rendered SVG as
`min font-size x internal scale x A3 fit`. At or above **6 pt** is legible in print.

| # | Sheet | Natural size | A3 orientation | A3 scale | Text at A3 | Print at |
|---|---|---|---|---|---|---|
| 01 | `01_erd_module_map` | 1274x883 pt | landscape | 93% | 8.4 pt | A3 |
| 02 | `02_erd_M1_geography_and_bins` | 947x792 pt | landscape | 106% | 7.8 pt | A3 |
| 03 | `03_erd_M2_fleet_and_workforce` | 771x792 pt | portrait | 109% | 6.6 pt | A3 |
| 04 | `04_erd_M3_scheduling_and_collection` | 906x792 pt | landscape | 106% | 7.5 pt | A3 |
| 05 | `05_erd_M4_recycling_operations` | 1099x792 pt | landscape | 106% | 8.9 pt | A3 |
| 06 | `06_erd_M5_citizens_and_requests` | 1152x784 pt | landscape | 103% | 9.3 pt | A3 |
| 07 | `07_erd_M6_auth_and_audit` | 839x792 pt | landscape | 106% | 6.9 pt | A3 |
| 08 | `08_erd_full_poster` | 2067x1581 pt | landscape | 53% | 4.8 pt | **A2**, or A3 tiled x2 |
| 09 | `09_erd_before_normalization` | 1294x1236 pt | landscape | 68% | 6.1 pt | A3 |
| 10 | `10_normalization_fixes_1to7` | 782x1057 pt | portrait | 108% | 8.6 pt | A3 |
| 11 | `11_normalization_fixes_8to14` | 1072x1031 pt | landscape | 82% | 6.5 pt | A3 |
| 12 | `12_normalization_method` | 1203x1349 pt | portrait | 70% | 6.3 pt | A3 |
| 13 | `13_er_to_rm_mapping_steps_1to4` | 868x1102 pt | portrait | 97% | 6.8 pt | A3 |
| 14 | `14_er_to_rm_mapping_steps_5to7` | 831x1104 pt | portrait | 101% | 8.1 pt | A3 |
| 15 | `15_relational_schema` | 1755x2358 pt | portrait | 48% | 3.8 pt | **A2**, or A3 tiled x2 |
| 16 | `16_relational_schema_keys_only` | 2470x1264 pt | landscape | 48% | 3.9 pt | **A2**, or A3 tiled x2 |

## What to hand in, by requirement

| Requirement | Sheets | Note |
|---|---|---|
| **R#2 — ERD, A3 hard copy** | `01` + `02`–`07` | Seven A3 sheets, each measured legible. Together: all 25 entity boxes, 3 M:N diamonds, 169 attribute ovals, 42 relationships. `build/verify_all.sh` proves none is missing or duplicated. |
| R#2 — optional wall copy | `08_erd_full_poster` | Same ERD on one sheet. A1/A2 or digital. Not a substitute for the A3 set. |
| **R#3 — schema** | `15`, `16` | Exceed A3 — print A2 or tile. **The authoritative data dictionary is the per-column tables in `12_entity_catalog_28.md`**, which is what R#3 asks to document and prints as ordinary A4 text. |
| **ER → RM mapping (Lecture 5)** | `13`, `14` | The 7-step algorithm worked through construct by construct. Companion to `09_er_to_rm_mapping_28.md`. |
| **Normalization (Lecture 6)** | `09`, `10`, `11`, `12` | BEFORE schema, all 14 BEFORE→AFTER fixes, and the UNF→1NF→2NF→3NF method. All A3-legible. |

## Why the ERD is split across sheets

A3 is 1191 x 842 pt. A Chen ERD of 28 relations needs 25 entity boxes, 42 relationship diamonds and
~169 attribute ovals; on one sheet it measures 2067 x 1581 pt, so fitting A3 means 53% scale and
~4.8 pt text — below the legibility floor. No layout engine or `size=` hint avoids this: scaling the
drawing scales the type with it. The content has to be divided.

The split follows the six SRS modules, which is how `SRS.md` §2 and §4 organise the system, so the
sheets line up with the functional requirements. The 42 relationships divide cleanly: **23 are
internal to one module** (on that module's sheet) and **19 cross module boundaries** (on the module
map, sheet 01). Each relationship appears exactly once across the set — checked, not assumed.

## Notation (Lecture 3 / `CONCEPTS.md` §3)

| Symbol | Meaning |
|---|---|
| rectangle / **double** rectangle | entity / weak entity |
| diamond / **double** diamond | relationship / identifying relationship |
| oval | attribute |
| <u>underlined</u> | key attribute |
| <u>underlined</u> + `*` | **partial key** of a weak entity (a dashed underline, which Graphviz cannot draw inside an HTML label — hence the asterisk and this note) |
| **dashed + italic** oval | derived attribute |
| **bold** | alternate key (UNIQUE and NOT NULL) |
| `1` / `N` / `M` on an edge | cardinality |
| **double edge line** | total participation (single line = partial) |
| circle with `d`, `⊂` on each arc | disjoint EER specialization |

Two deliberate choices a marker may ask about:

1. **Foreign keys are not drawn as attribute ovals.** In the ER model the relationship *is* the
   diamond; the FK is what Lecture-5 mapping produces from it. Drawing both states the same fact
   twice and mixes the conceptual with the logical layer. The FK view is sheets 15–16.
2. **EER specialization is beyond Lectures 1–6.** Lecture 3 stops at weak entities and Lecture 5's
   algorithm has no specialization step. The circle-with-`d` notation and the shared-PK mapping come
   from Elmasri & Navathe Ch. 4 and Ch. 9.2, the textbook cited on every lecture title slide. This is
   flagged as beyond-syllabus in `10_normalization_proof_28.md` §4.1 rather than attributed to a lecture.

## Consistency guarantee

Four automated checks run on every rebuild, and all four pass for the files in this folder:

1. the catalog, the ER→RM mapping document and the normalization proof name the identical 28 entities;
2. every attribute in the catalog appears as an oval and nothing extra does — no foreign-key ovals,
   partial keys and derived attributes correctly marked;
3. all 42 cardinalities and both participations per relationship match the catalog, the recursive
   relationship carries role labels, and no sheet mixes `1`/`N` with `(min,max)` notation;
4. each of the 42 relationships appears on exactly one sheet, and no entity or attribute is missing
   from the set.
