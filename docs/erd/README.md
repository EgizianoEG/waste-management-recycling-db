# ERD and schema print guide

For one set, use **12 A3 sheets** (01 to 07 and 10 to 14), **one A2 sheet** (09) and **three A1 sheets** (08, 15 and 16).

Print the [PDFs](pdf/) at **actual size (100%)** on the paper shown below. Keep auto-rotation enabled and disable shrink-to-fit. The pages include 10 mm margins. Use the [SVGs](svg/) for vector viewing and the six [PNG overviews](png/) for zooming.

## Discussion order

- **R#2**. Submit sheets 01–07 on A3. Start with the 19 cross-module relationships on 01, then use the six module sheets for the other 23. Together they show 25 entity boxes, 3 many-to-many relationships mapped to junction tables, and 168 attribute ovals. Sheet 08 is an optional A1 overview.
- **Normalization**. Compare the starting model on 09 (A2) with the corrections and rationales on 10–11. Cases 11–13 retain dependencies in computed columns to avoid inconsistent writes. Sheet 12 walks through a single decomposition.
- **Mapping**. Sheets 13–14 explain the seven mapping steps and reconcile the 28 relations.
- **R#3**. Sheets 15–16 are A1 schema references. Use the [catalog](../design/12_entity_catalog_28.md) for the printable data dictionary.

## Recommended paper by file

Minimum type size is taken from non-space characters in each finished PDF, rounded to 0.1 pt. Inspect any size below the 7 pt target closely on a proof print. Larger sheets can also be viewed digitally or printed as tiles at 100% with overlap.

| Sheet | Paper | Width x height (mm) | Orientation | Minimum type | 7 pt check |
| --- | --- | --- | --- | ---: | --- |
| [01_erd_module_map](pdf/01_erd_module_map.pdf) | A3 | 420 x 297 | Landscape | 7.7 pt | Meets target |
| [02_erd_M1_geography_and_bins](pdf/02_erd_M1_geography_and_bins.pdf) | A3 | 420 x 297 | Landscape | 7.0 pt | Meets target |
| [03_erd_M2_fleet_and_workforce](pdf/03_erd_M2_fleet_and_workforce.pdf) | A3 | 420 x 297 | Landscape | 7.1 pt | Meets target |
| [04_erd_M3_scheduling_and_collection](pdf/04_erd_M3_scheduling_and_collection.pdf) | A3 | 297 x 420 | Portrait | 7.5 pt | Meets target |
| [05_erd_M4_recycling_operations](pdf/05_erd_M4_recycling_operations.pdf) | A3 | 420 x 297 | Landscape | 8.0 pt | Meets target |
| [06_erd_M5_citizens_and_requests](pdf/06_erd_M5_citizens_and_requests.pdf) | A3 | 420 x 297 | Landscape | 8.5 pt | Meets target |
| [07_erd_M6_auth_and_audit](pdf/07_erd_M6_auth_and_audit.pdf) | A3 | 297 x 420 | Portrait | 7.4 pt | Meets target |
| [08_erd_full_poster](pdf/08_erd_full_poster.pdf) | A1 | 841 x 594 | Landscape | 9.6 pt | Meets target |
| [09_erd_before_normalization](pdf/09_erd_before_normalization.pdf) | A2 | 594 x 420 | Landscape | 7.6 pt | Meets target |
| [10_normalization_fixes_1to7](pdf/10_normalization_fixes_1to7.pdf) | A3 | 297 x 420 | Portrait | 8.3 pt | Meets target |
| [11_normalization_fixes_8to14](pdf/11_normalization_fixes_8to14.pdf) | A3 | 297 x 420 | Portrait | 8.3 pt | Meets target |
| [12_normalization_method](pdf/12_normalization_method.pdf) | A3 | 420 x 297 | Landscape | 12.8 pt | Meets target |
| [13_er_to_rm_mapping_steps_1to4](pdf/13_er_to_rm_mapping_steps_1to4.pdf) | A3 | 297 x 420 | Portrait | 10.6 pt | Meets target |
| [14_er_to_rm_mapping_steps_5to7](pdf/14_er_to_rm_mapping_steps_5to7.pdf) | A3 | 297 x 420 | Portrait | 10.6 pt | Meets target |
| [15_relational_schema](pdf/15_relational_schema.pdf) | A1 | 594 x 841 | Portrait | 8.5 pt | Meets target |
| [16_relational_schema_keys_only](pdf/16_relational_schema_keys_only.pdf) | A1 | 841 x 594 | Landscape | 8.7 pt | Meets target |

## Reading the ERD

Boxes denote entities, diamonds denote relationships and ovals denote attributes. Double borders identify weak entities and their identifying relationships. Keys have a solid underline. Partial keys in the module ERDs use a dashed underline and an asterisk. Bold indicates an alternate key, and a dashed oval indicates a derived value. Double lines indicate total participation. A circle marked d separates disjoint subtypes.

ERDs use relationships to express associations. Foreign key columns appear in the relational schemas. See the [design rationale](../design/DESIGN_RATIONALE.md) for supporting arguments.

Regenerate with the [diagram tools](../../tools/diagram-build/). Their four semantic checks cover the entity set, attributes, participation and cardinality, and module coverage.
