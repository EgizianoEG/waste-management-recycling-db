# Diagrams

Six images. Each one is complete in itself &mdash; nothing is split across sheets.

Rendered at 150 dpi, so the smallest text is ~17 px. Open and zoom; they are too detailed to read at fit-to-window.

## 1. **The ERD.** Chen notation, every entity and every attribute on one sheet

`1_ERD_complete.png` &mdash; 5930 &times; 4459 px, 2.5 MB

25 entity boxes (19 strong + 4 weak + 2 EER subtypes) &middot; 3 M:N relationship diamonds &middot; 42 relationships &middot; 168 attribute ovals. The 3 M:N diamonds become junction relations at mapping time, which is why 25 boxes yields 28 relations.

## 2. **The ERD without normalization.** The denormalized schema the design started from

`2_ERD_before_normalization.png` &mdash; 3941 &times; 3079 px, 1.4 MB

19 entities, all attributes shown. <span style="color:#B00020">Red</span> = 1NF/UNF break, <span style="color:#E65100">orange</span> = 3NF transitive or NULL anomaly. Normalizing this is what produces the 28-entity schema in image 1 (+9 entities, each traceable to one fix).

## 3. **All the normalizations.** Every BEFORE &rarr; AFTER fix, one strip each

`3_normalization_all_14_fixes.png` &mdash; 2292 &times; 4581 px, 0.5 MB

14 fixes: 4&times; 1NF, 2&times; UNF&rarr;1NF, 1&times; 2NF partial dependency, 1&times; 3NF transitive, 3&times; 3NF stored-derived, 1 NULL anomaly, 2 data loss. Fixes 11&ndash;13 are marked in purple because they identify a real 3NF violation and deliberately keep the column &mdash; the dependency remains, only the write path is closed.

## 4. **The normalization steps.** UNF &rarr; 1NF &rarr; 2NF &rarr; 3NF worked through in order

`4_normalization_method_UNF_to_3NF.png` &mdash; 2506 &times; 2809 px, 0.2 MB

A single fat table decomposed one normal form at a time, each stage labelled with what is fixed and what is still broken. This is the method; image 3 is the method applied to the real schema.

## 5. **The full relational mapping.** All 28 relations with every column

`5_relational_schema_complete.png` &mdash; 3655 &times; 4913 px, 1.0 MB

Underlined = primary key, <b>bold</b> = alternate key, <i>italic</i> = foreign key, both = a PK that is also an FK, * = partial key of a weak entity. 45 FK arrows point from each foreign key to the primary key it references. Colour: blue = strong, green = weak, orange = M:N junction, purple = EER subtype.

## 6. **How the ERD became that schema.** The Lecture-5 7-step mapping algorithm

`6_ER_to_relational_mapping_steps.png` &mdash; 1938 &times; 4311 px, 0.4 MB

Each step shows the ER construct on the left and the relation(s) it produces on the right, with the count contributed by that step. Final tally: 19 + 4 + 2 + 0 + 3 + 0 + 0 = 28 relations.

---

## Notation (Lecture 3 Chen notation)

| Symbol | Meaning |
| --- | --- |
| rectangle / **double** rectangle | entity / weak entity |
| diamond / **double** diamond | relationship / identifying relationship |
| oval | attribute |
| <u>underlined</u> | key attribute |
| <u>underlined</u> + `*` | partial key of a weak entity (properly a dashed underline, which the drawing tool cannot produce inside a label) |
| **dashed + italic** oval | derived attribute |
| **bold** | alternate key (UNIQUE and NOT NULL) |
| orange oval on a diamond | attribute of an M:N relationship |
| `1` / `N` / `M` on an edge | cardinality |
| **double edge line** | total participation (single line = partial) |
| circle with `d`, `&sub;` on each arc | disjoint EER specialization |

Two choices worth knowing before the discussion:

1. **Foreign keys are not drawn as attribute ovals in the ERDs.** In the ER model the relationship *is* the
   diamond; the foreign key is what the mapping produces from it. Drawing both states the same fact twice and
   mixes the conceptual layer with the logical one. The foreign-key view is image 5.
2. **EER specialization is beyond Lectures 1&ndash;6.** No lecture covers it. The circle-with-`d` notation and the
   shared-primary-key mapping come from Elmasri &amp; Navathe Ch. 4 and Ch. 9.2 &mdash; the textbook cited on every
   lecture title slide.

---

## Where these come from

These are **generated artifacts**, not hand-drawn. The source of truth is the 28-entity catalog
([`../../design/12_entity_catalog_28.md`](../../design/12_entity_catalog_28.md)) and the Graphviz generators in
[`../../../tools/diagram-build/`](../../../tools/diagram-build/). Do not edit the images directly — regenerate
them with `bash tools/diagram-build/make_images.sh`, or the edit will be lost the next time they are rebuilt.

A build-time check verifies that every attribute, relationship, cardinality and participation in these
images matches the catalog exactly, so the diagrams cannot silently drift from the data dictionary.

The A3 print set (split across seven ERD sheets so it is legible on A3) is in [`../pdf/`](../pdf/) (printable PDFs)
and [`../svg/`](../svg/) (raw vector SVGs), with the print guide at [`../README.md`](../README.md).
