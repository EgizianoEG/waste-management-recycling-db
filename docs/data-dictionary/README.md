# Data dictionary

The full data dictionary for R#3 is
[`../design/12_entity_catalog_28.md`](../design/12_entity_catalog_28.md).

It is kept in `docs/design/` rather than here because it is also the **single source of truth** the
diagrams and `ENTITY_REFERENCE.md` are generated from, and the generators resolve it relative to the
other design documents.

It covers all **28 entities** and **243 column rows**, each with its SQL Server type, nullability, key
role, constraint and notes (13 distinct types, 60 rows carrying a `CHECK` or range, and 33 carrying a
`DEFAULT`). That is everything needed to write the DDL.

| Looking for | Go to |
| --- | --- |
| Column types, nullability, constraints, defaults | [`../design/12_entity_catalog_28.md`](../design/12_entity_catalog_28.md) |
| Why a given entity, attribute, relationship or FK is what it is | [`../design/ENTITY_REFERENCE.md`](../design/ENTITY_REFERENCE.md) |
| Why the design was approached this way | [`../design/DESIGN_RATIONALE.md`](../design/DESIGN_RATIONALE.md) |
| How the ERD maps to relations (Lecture 5) | [`../design/09_er_to_rm_mapping_28.md`](../design/09_er_to_rm_mapping_28.md) |
| 1NF / 2NF / 3NF proof per table (Lecture 6) | [`../design/10_normalization_proof_28.md`](../design/10_normalization_proof_28.md) |
