# CONCEPTS.md: Lecture rules this project MUST follow

Authority: Dr. Mohamed Issa, CNC 314, E-JUST (Lectures 1–6 and Elmasri/Navathe 7e).
All schema drafts and diagrams in this project must obey these rules. If a draft conflicts with a lecture or textbook rule below, the draft must be updated (or the deviation explicitly documented).

---

## 1. Database design lifecycle (Lecture 1)

Requirements → Analysis → **Conceptual (ERD)** → **Logical (relational schema)** → Physical → Implementation.
Deliverables map to this lifecycle: R#1 = requirements; R#2 = ERD; R#3 = schema + dictionary; R#4 = implementation queries.

## 2. Architecture terminology (Lecture 2)

Use the ANSI/SPARC vocabulary when describing layers: Internal / Conceptual / External. Use DDL for structure, DML for data.

## 3. ERD construction rules (Lecture 3, Chen notation)

- **Rectangle** = entity. **Double rectangle** = weak entity.
- **Oval** = attribute. **Double oval** = multivalued. **Dashed oval** = derived. **Underlined** = key. **Dashed underline** = partial key (for weak entities).
- **Diamond** = relationship. **Double diamond** = identifying relationship (to a weak entity).
- **Single line** = partial participation. **Double line** = total participation.
- Cardinality labels: 1:1, 1:N, M:N (or (min,max) pairs). **Pick one of the two and use it throughout.** Lecture 3 presents (min,max) as an *alternative* notation, not a supplement. This project uses 1 / N / M everywhere.
- Degree: unary (recursive), binary, ternary.
- **Recursive (unary) relationships must carry role labels** on each arc. Lecture 3: *"Role — describes the function of an entity in a relationship. Example: Employee supervises Employee → Supervisor and Subordinate."* Ours is `service_request duplicate_of service_request`, labelled *original* / *duplicate*.
- **Relationship attributes** hang off the diamond, not off either entity. Lecture 3 has a slide for this ("Example Attribute of a Relationship Type"). Our `route_bin_stop` and `trip_bin_pickup` diamonds carry 3 and 7 attributes respectively.

Attribute taxonomy: Simple vs Composite; Single vs Multi-valued; Stored vs Derived; Key.

### 3a. Conventions this project adds, and why

These are *not* in Lecture 3. They exist because Graphviz cannot draw some Chen marks, or because a
decision had to be recorded. Any of them may be asked about, so each has a stated reason.

| Convention | Reason |
| --- | --- |
| Partial key printed as <u>name</u>`*` with a legend line | A dashed underline cannot be produced inside a Graphviz HTML label. The asterisk plus the legend carries the same meaning. |
| **Foreign keys are NOT drawn as attribute ovals** | In the ER model the relationship *is* the diamond; the FK is what Lecture-5 mapping produces from it. Drawing both states one fact twice and mixes the conceptual layer with the logical one. It also frees the dashed-oval glyph to mean *derived* only, as this file requires. The FK view is the relational-schema sheet. |
| **Bold** oval = alternate key (UNIQUE, NOT NULL) | Lecture 4 distinguishes candidate from primary keys; the ERD would otherwise lose that. A *nullable* unique column is **not** marked, because a candidate key cannot be NULL. |
| Audit columns (`created_at`, `deleted_at`) omitted from the ERD | Infrastructure, not domain facts. Present in the data dictionary and the DDL. |

### 3b. EER specialization (beyond Lectures 1–6)

**No lecture covers specialization/generalization.** Lecture 3 stops at weak entities; Lecture 5's
mapping algorithm has no specialization step. The construct is used anyway (for `employee` →
`driver` / `facility_inspector`) and is attributed to **Elmasri & Navathe Ch. 4** (EER model) and
**Ch. 9.2 Option 8A** (multiple relations for subclasses), the textbook cited on every lecture title
slide. Notation:

- **One shared circle** containing **`d`** = disjoint specialization (`o` would be overlapping).
- **Single line** from the supertype (`employee`) to the circle = **partial** specialization (not every employee is a driver or inspector; a double line on this side would mean total specialization).
- **Subset symbol `⊂`** on a single-line arc from the circle to each subtype (`driver`, `facility_inspector`).
- **No cardinality labels** on specialization arcs: specialization is not a relationship and does not
  take 1 / N.

Do not draw ISA as a diamond. If the marker wants strict Lecture-1-to-6 scope only, the fallback is
to collapse both subtypes into `employee` with nullable columns and say so, though that reintroduces
85–95% NULLs, which is why we did not.

## 4. Relational model (Lecture 4)

- **Superkey** = any set of attributes that uniquely identifies tuples.
- **Candidate key** = minimal superkey. **Primary key** = chosen candidate. **Alternate key** = other candidate(s).
- **Foreign key** = attribute(s) referencing a PK of another relation; values must match an existing PK value OR be NULL.
- **Entity integrity**: PK cannot be NULL.
- **Referential integrity**: FK must reference an existing PK or be NULL.
- Update actions on FK violation: **RESTRICT**, **CASCADE**, **SET NULL**.

## 5. ER → Relational mapping (Lecture 5)

- Strong entity → table; its PK becomes table PK.
- Weak entity → table with (owner PK + partial key) as composite PK; owner PK is also FK.
- 1:1 relationship → add FK to one side (prefer the side with total participation).
- 1:N relationship → FK goes on the **N** side.
- M:N relationship → separate junction table with both FKs as composite PK + any relationship attributes.
- n-ary (ternary+) relationship → new table with FK for every participant.
- Composite attribute → split into component columns.
- Multivalued attribute → separate table (owner PK + value) with composite PK.
- Derived attribute → do NOT store; compute in queries.

## 6. Normalization (Lecture 6): MUST reach 3NF

- **Functional dependency X → Y**: tuples agreeing on X must agree on Y.
- **Prime attribute** = member of some candidate key; **nonprime** = otherwise.
- **1NF**: all attribute values atomic. No composite, multivalued, or nested attributes in a tuple.
- **2NF**: 1NF **and** every nonprime attribute is **fully** functionally dependent on **every** candidate key (no partial dependency on part of a composite key). Vacuously satisfied when the PK is a single column.
- **3NF**: 2NF **and** no transitive dependency: for every non-trivial FD X → A, either X is a superkey OR A is a prime attribute.
- Anomalies that normalization removes: **Insert**, **Delete**, **Update (modification)**.
- Null policy: minimize NULLs; attributes that are often NULL belong in a separate relation.

## 7. Project-specific rules (from spec)

- Deliverables: R#1 Business/System Requirements + Stakeholders; R#2 ERD on A3 hardcopy; R#3 Schema + Data Dictionary; R#4 Reports with SELECT (aggregate, set operators, conditions, joins) + corresponding relational algebra + screenshots.
- Bonus: GUI with DML + views + synonyms + user access control.
- NOTE: the spec has **no** entity-count or attribute-count target. An earlier "~60 attributes" guideline was a user recollection, not a spec requirement, and was removed from scope.

## 8. Review checklist before finalizing a schema

Before claiming a schema is correct, verify:
- [ ] Every table has a single clearly marked PK; composite PKs only where justified by rule 5.
- [ ] Every FK references an existing PK with the correct type.
- [ ] No multivalued or composite column survives (1NF).
- [ ] No nonprime attribute depends on part of a composite PK (2NF).
- [ ] No nonprime attribute depends on another nonprime attribute (3NF).
- [ ] Each ER→RM decision follows the mapping rule in section 5.
- [ ] R#4 queries collectively cover aggregates, set ops, conditions, joins; each has its RA counterpart.
