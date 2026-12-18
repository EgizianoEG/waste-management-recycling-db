# Design Rationale: How Each Step Was Made, and Why

**Project:** Waste Management & Recycling System (E-JUST CNC 314, Fall 2026, project #6)  
**Covers:** the conceptual design (ERD), the ER→Relational mapping, the relational schema, and
normalization (the four things graded on reasoning rather than output).  
**Written:** 2026-12-18, against the 28-entity design.

This is the *why* document. The *what* lives elsewhere:

| Question | File |
| --- | --- |
| What are the entities and columns? | `12_entity_catalog_28.md` |
| How does the ERD become relations? | `09_er_to_rm_mapping_28.md` |
| Is it in 3NF, and how do we know? | `10_normalization_proof_28.md` |
| What rules must we obey? | `CONCEPTS.md` (lectures), `reference/.../SRS.md` (requirements) |
| What happened, in order? | `PROCESS_LOG.md` |
| Why does *this* entity / attribute / relationship / FK exist? | **`ENTITY_REFERENCE.md`**: item by item, all 28 / 42 / 45 |

Every decision below is recorded as **decision → reason → what we rejected**, because the rejected
alternative is usually what a marker asks about.

---

## 1. Method: one source of truth, generated outputs, automated checks

### 1.1 The problem this solves

An earlier version kept the ERD, the relational-schema diagram, the mapping document and the
normalization proof as four hand-maintained artefacts. They drifted. `trip_bin_pickup` ended up with two
incompatible column sets across four files; `route_bin_stop` had three different names for one column
and a minutes-versus-seconds unit conflict; five foreign keys disagreed about whether they pointed at
`employee` or at the `driver` subtype. Each file was individually plausible, which is why nobody noticed.

### 1.2 The decision

**`12_entity_catalog_28.md` is the single source of truth.** The ERD, the relational-schema diagram and
the normalization strips are **generated from it** by `build/erdgen.py`, `build/schemagen.py` and
`build/normgen.py`. Nothing downstream is hand-edited.

**Why:** drift becomes structurally impossible rather than something we promise to watch for. Change a
column in the catalog and every diagram changes with it on the next build.

**Rejected:** keeping the diagrams hand-drawn for better layout control. The layout is slightly worse in
places than a human would draw; correctness is worth more on a graded deliverable, and a wrong
cardinality costs more marks than an awkward edge.

### 1.3 Verification

Four checks run via `build/verify_all.sh`. All four pass.

| Check | What it proves |
| --- | --- |
| `verify_docs.py` | the catalog, the mapping document and the proof name the identical 28 entities |
| `verify_erd.py` | every catalog attribute appears as an oval and nothing extra does; no FK ovals leak in; partial keys and derived attributes are marked |
| `verify_edges.py` | all 42 cardinalities and *both* participations per relationship match the catalog; the recursive relationship carries role labels; no sheet mixes `1`/`N` with `(min,max)` |
| `verify_coverage.py` | each of the 42 relationships appears on exactly one A3 sheet; no entity or attribute is missing |

**Why automate:** these are exactly the properties a marker spot-checks, and exactly the properties a
human reviewer gets wrong after the fortieth relationship.

---

## 2. Scope: why 28 entities

### 2.1 The baseline

The reference repository's `SRS.md` §8 contains an audited **25-entity** catalogue: 16 strong, 4 weak,
3 associative, 2 subtype. We took that as given rather than redesigning, because it was already
reconciled against the functional requirements.

### 2.2 What we added, and the requirement each traces to

| Added | Traces to |
| --- | --- |
| `waste_code` | FR-01 / FR-08 hazardous classification. `is_hazmat_required`, `is_hazmat_certified` and truck type `ENCLOSED_HAZMAT` all presuppose a regulatory code catalogue to key off. |
| `fuel_log` | Spec #6 requires reporting on *"collection efficiency"*. Fuel per route and per tonne is the standard denominator for that. |
| `vehicle_maintenance_order` | FR-06 already blocks a truck moving to `MAINTENANCE` while on an `IN_PROGRESS` trip. That rule presupposes maintenance records exist. |

**Rule applied:** an entity is in scope only if it traces to the project brief or to a numbered SRS
requirement. "Realistic systems have this" is not sufficient.

### 2.3 What we removed, and why

The design previously had 30 entities. `fee_payment` and `notification` were **dropped**.

`SRS.md` §1.3 *Explicit Out-of-Scope Boundaries* states:

> *"**Billing and payment processing:** Citizens do not pay invoices or earn financial reward points in this scope."*
> *"**External SMS or email gateways:** OTPs are … displayed in a development demo banner … instead of calling paid third-party messaging providers."*

Neither billing nor notifications appears in the project-#6 brief either (billing belongs to project #5,
notifications to #7). Two entities contradicting our own requirements document is a worse answer than
two fewer entities.

**Rejected:** amending §1.3 to permit them. The reference is the agreed scope; widening it to justify
work already done is backwards.

**Consequence:** the normalization story is unaffected. The BEFORE schema went from 21 to 19 entities and
the AFTER from 30 to 28, so it is still **+9 entities, each traceable to one fix**.

---

## 3. The ERD (conceptual design, R#2)

### 3.1 Why Chen and not crow's foot

Lecture 3 teaches Chen; `CONCEPTS.md` §3 codifies it. A crow's-foot diagram cannot express what this
course grades: the relationship diamond as a first-class object, attributes hanging off a relationship,
the weak-entity double rectangle, and the identifying-relationship double diamond. We keep no crow's-foot
version in the deliverable set, so there is no ambiguity about which notation is being marked.

### 3.2 Foreign keys are not drawn as attribute ovals

**Decision:** the ERD shows no FK ovals. 45 FK columns are omitted from it.

**Why:** in the ER model a relationship *is* the diamond. The foreign key is what Lecture-5 mapping
*produces from* that diamond at the logical stage. Drawing `zone_id` as an oval on `SMART_BIN` *and* a
`contains` diamond to `ZONE` states the same fact twice and mixes the conceptual layer with the logical
one. The FK view is the relational-schema sheet, where it belongs.

There is a second, harder reason. The earlier draft drew FKs as **dashed ovals**, even though `CONCEPTS.md` §3
defines a dashed oval as a **derived attribute**. One glyph meant two things, separated only by italics
at 8 pt. Removing FK ovals frees the dashed oval to mean derived, unambiguously.

**Rejected:** keeping FK ovals "so the reader can see the join". That is what the schema sheet is for.

### 3.3 Why 25 boxes yield 28 relations

The ERD has **25 entity boxes**. The three associative entities (`truck_stream_compatibility`,
`route_bin_stop`, `trip_bin_pickup`) appear only as **M:N diamonds**, because at the conceptual level
that is what they are. They become relations at Lecture-5 Step 5.

**Why it matters:** a marker counting boxes finds 25 while the documents say 28. The diagram title states
the reconciliation explicitly rather than leaving it to be discovered, which converts a discrepancy into
a point we score on.

### 3.4 Why each weak entity is weak

An entity is weak when it has no identifying attribute of its own; its identity is borrowed from an
owner plus a discriminator.

| Weak entity | Partial key | Why it cannot stand alone |
| --- | --- | --- |
| `bin_sensor_reading` | `reading_at` | a timestamp identifies a reading only *for a given bin* |
| `processed_material_output` | `output_line_no` | "line 3" is meaningless without the batch |
| `request_status_history` | `history_seq_no` | "transition 2" is meaningless without the request |
| `otp_verification` | `otp_seq_no` | "OTP 4" is meaningless without the account |

**Rejected:** giving each a surrogate `IDENTITY` PK and making the owner an ordinary FK. That would make
them strong entities and lose the modelling fact that they are existence-dependent. It would also permit
an orphan row, which `ON DELETE CASCADE` on an identifying relationship prevents by construction.

### 3.5 Partial keys are marked with an asterisk

Lecture 3 and `CONCEPTS.md` require a **dashed underline** for a partial key. Graphviz cannot render a
dashed underline inside an HTML label. We print `reading_at *` with a legend entry.

**Why disclose it:** the alternative was a solid underline, which is the notation for a *full* key and
would have been simply wrong on four entities. A documented substitution beats a silent error.

### 3.6 EER specialization, and the honesty problem it created

`employee` specializes into `driver` and `facility_inspector`, disjoint.

**Why:** flattening them into `employee` leaves 5 driver columns NULL for ~85% of rows and 2 inspector
columns NULL for ~95%. That is not a normal-form violation, but it breaks Codd's rule on consistent
interpretation of NULL, and `SRS.md` §5 BR-01 permits a 1:1 split precisely for a genuine subtype
hierarchy.

**The honesty problem:** an earlier draft claimed *"Lecture 6 permits specialization when attributes are
disjoint."* We extracted the text of all six lecture PDFs and checked. **No lecture covers
specialization.** Lecture 3 stops at weak entities; Lecture 5's algorithm has no specialization step. The
claim was unsupported.

**How it is handled now:** EER is attributed to **Elmasri & Navathe Ch. 4 and Ch. 9.2** (the textbook
cited on every lecture title slide) and flagged in writing as beyond-syllabus. If a marker wants strict
Lecture-1-to-6 scope, the fallback is stated: collapse both subtypes back into `employee` with nullable
columns and accept the NULLs.

**Notation:** a **circle containing `d`** with a **subset symbol `⊂`** on each subtype arc. Not a
diamond. An earlier draft drew it as a diamond labelled `ISA(d)` with cardinality labels `1` and `0..1`
on the arcs, which is wrong three ways: specialization is not a relationship, so it is not a diamond and takes no
cardinality.

### 3.7 How cardinality and participation were derived

These were not drawn by eye. Both follow mechanically from the schema, which is why a generator can
check them:

- **Cardinality:** `1:N` unless the catalog declares `M:N` (3 cases) or `1:1` (2 cases).
- **Participation on the child side:** **total** (double line) if and only if the FK is `NOT NULL`.
  30 of 42 relationships are total on the child side. The other 12 are partial: **9** because the FK is
  nullable (listed in §4.3), and **3** because they are M:N, where participation is partial on both
  sides by nature and there is no single FK to test.
- **Participation on the parent side:** **partial** (single line) unless every parent instance must
  have at least one child. This is true **once** in the whole schema: every `service_request` gets a
  `request_status_history` row at creation (FR-21), so that relationship alone is total on both sides.

**Why this rule matters:** it is the most common place to lose marks and the most common place to *gain*
them, because the answer to "why is this line double?" becomes a one-sentence appeal to a `NOT NULL`
constraint rather than an opinion.

An earlier draft had five participation errors, including `COLLECTION_TRIP —delivers— INTAKE_LOAD` drawn
as partial when `intake_load.trip_id` is `NOT NULL`, and three identifying relationships drawn as total
on the *owner* side, which would claim every bin must already have a sensor reading, every freshly
opened batch must already have output lines, and every user account must have an OTP.

### 3.8 The recursive relationship carries role labels

`service_request duplicate_of service_request` is unary. Lecture 3 is explicit: *"Role — describes the
function of an entity in a relationship. Example: Employee supervises Employee → Supervisor and
Subordinate."* Ours is labelled **original** / **duplicate**.

**Why:** without role names a self-loop is ambiguous about direction. An earlier draft omitted them
entirely, and when first added they overlapped into unreadable text; this was fixed by lengthening the edge so
the diamond sits clear of the entity.

### 3.9 `citizen.phone` is single-valued (the multivalued decision)

This was a three-way contradiction: the ERD drew `phones` as a **double oval** (multivalued), the mapping
document declared *"we have no multivalued attributes"*, and the schema had one atomic `phone` column.

Lecture 5 Step 6 is mandatory and admits no exception: *"Multivalued Attributes: require the creation of
a separate table… the primary key is usually a combination of the foreign key and the multivalued
attribute."* "Conceptual only" is not a defence when the lecture gives a compulsory mapping rule.

**Decision: `phone` is single-valued.** The ERD draws a plain oval, Step 6 legitimately produces zero
relations, and the statement "no multivalued attributes" is now true of every artefact. This matches the
reference schema (`SRS.md` §8 #19).

**The alternative, costed:** keeping it multivalued obliges `citizen_phone(citizen_id, phone)` with PK
`{citizen_id, phone}` (a 29th relation). We show that pattern on the mapping sheet, explicitly labelled
as the one we did **not** need, so a marker can see we know the rule rather than that we forgot it.

### 3.10 Audit columns are omitted from the ERD

`created_at` and `deleted_at` (29 columns across 19 master tables) do not appear as ovals.

**Why:** they are infrastructure for the soft-delete pattern (`SRS.md` §5 BR-04), not domain facts about
the entity. They are fully specified in the data dictionary and will be in the DDL.

### 3.11 Why the ERD is split across A3 sheets

R#2 requires an A3 hard copy. A3 is 1191 × 842 pt. A Chen ERD of 28 relations needs 25 boxes, 42 diamonds
and 169 ovals; on one sheet it measures **2846 × 2140 pt**, so fitting A3 means **39% scale and ~3.5 pt
type**, which is far below the ~6 pt print-legibility floor. (A tighter layout gets it to roughly 2067 × 1581 pt
and 4.8 pt, still unreadable, and at the cost of labels colliding.)

**This cannot be fixed by layout.** We measured five layout engines and every `size=` strategy: scaling
the drawing scales the type with it, so effective point size is invariant. The content has to be divided.

**The split is by the six SRS modules**, because that is how `SRS.md` §2 and §4 already organise the
system, so the sheets align with the functional requirements. The relationships divide cleanly: **23 are
internal to one module** (on that module's sheet) and **19 cross module boundaries** (on the module map).
`verify_coverage.py` proves each of the 42 appears exactly once. For measured effective type on the seven ERD
sheets, the current figures are always in `../erd/README.md`, which is
regenerated from the rendered files on every build.

**Measurement method, since the earlier assessment was wrong:** effective size is
`min font-size × internal SVG scale × page fit`. An earlier note recorded the normalization sheet as
"fits A3" from its declared dimensions alone; its internal scale of 0.713 actually put it at 5.6 pt.

---

## 4. ER → Relational mapping (Lecture 5)

The seven steps were applied in order. Output: **28 relations, 45 FK constraints.**

| Step | Construct | New relations | FKs added |
| --- | --- | :-: | :-: |
| 1 | strong entities | 19 | 0 |
| 2 | weak entities | 4 | 4 |
| 3 | 1:1 and EER subtypes | 2 | 4 |
| 4 | 1:N and recursive | 0 | 31 |
| 5 | M:N | 3 | 6 |
| 6 | multivalued attributes | 0 | 0 |
| 7 | n-ary relationships | 0 | 0 |
| | **total** | **28** | **45** |

45 FKs for 42 relationships, because each M:N junction carries two.

### 4.1 Why FKs land where they do

Mechanical, per Lecture 5: on the **N side** of a 1:N; **both** inside the composite PK of an M:N
junction; on the **total-participation side** of a 1:1. The only judgment calls are below.

### 4.2 Role-enforcing FKs point at the subtype, not the supertype

`collection_trip.driver_id` and `fuel_log.driver_id` reference **`DRIVER`**, not `EMPLOYEE`.
`intake_load.inspector_id` and `processing_batch.inspector_id` reference **`FACILITY_INSPECTOR`**.

**Why:** only a driver may drive a trip and only an inspector may sign off a load. Referencing
`EMPLOYEE(employee_id)` would let any employee be booked, recoverable only by a trigger. Referencing
`DRIVER(employee_id)` makes the rule **declarative** (the row cannot exist unless that employee is
subtyped as a driver) and costs nothing, because `DRIVER.employee_id` is itself both the subtype PK and
an FK onto `EMPLOYEE`, so integrity to the supertype still holds transitively. It also matches the
reference's report `RPT-07`, which joins the `driver` subtype directly.

**Rejected:** FK to `EMPLOYEE` plus a trigger checking `role_discriminator`. A trigger is a worse version
of a constraint the engine enforces for free.

**Two deliberate exceptions.** `vehicle_maintenance_order.mechanic_id` and
`service_request.assigned_employee_id` stay on `EMPLOYEE`. There is no `mechanic` subtype, because
mechanics carry no role-specific attributes and `SRS.md` §5 BR-01 forbids splitting a 1:1 table without a
genuine subtype; and a service request may legitimately be assigned to any employee.

### 4.3 Nullability is a modelling decision, not a default

Nine FKs are nullable. Each nullable FK **is** the statement "participation is partial on this side", so
each needs a reason:

| Nullable FK | Reason |
| --- | --- |
| `collection_trip.schedule_id` | ad-hoc recovery trips exist (FR-13) |
| `intake_load.batch_id` | a rejected load is never batched (FR-15) |
| `service_request.bin_id` | not every complaint concerns a specific bin |
| `service_request.assigned_employee_id` | a request is unassigned when first filed |
| `service_request.duplicate_of_request_id` | most requests are not duplicates |
| `vehicle_maintenance_order.mechanic_id` | a work order is raised before a mechanic is assigned |
| `audit_log.user_account_id` | system actions have no human actor |
| `employee.user_account_id` | portal access is optional |
| `citizen.user_account_id` | field agents register citizens who never self-register |

Two were corrected during the audit. `intake_load.trip_id` had been nullable with the comment "intake can
arrive without a logged trip", but FR-15 raises a ticket *for an arriving trip*, and every zone KPI in
`SRS.md` §6.1 resolves waste through `trip → route → zone`, which breaks on NULL. It is now `NOT NULL`.
`facility_inspector.center_id` was nullable; FR-07 certifies an inspector *for* a centre, so it is
`NOT NULL` too.

### 4.4 Referential actions

All 45 FKs are accounted for:

| Action | Count | Where | Why |
| --- | :-: | --- | --- |
| `CASCADE` | 7 | `otp_verification` (1), subtype → supertype `driver`/`facility_inspector` (2), config junctions `truck_stream_compatibility`/`route_bin_stop` (4) | ephemeral 5-minute security challenges (not long-term audit history), subtype identity, and configuration pairs; no multiple-cascade-path conflicts |
| `NO ACTION` *(explicit)* | 5 | `bin_sensor_reading`, `processed_material_output`, `request_status_history`, `trip_bin_pickup` (both FKs) | master tables use soft deletes (`deleted_at`), operational logs are immutable (`SRS.md` §5 BR-07), and `NO ACTION` prevents accidental history wipeout and SQL Server multiple-cascade-path errors |
| `SET NULL` | 1 | `service_request.bin_id` | a bin can be removed while its complaint history must survive |
| `NO ACTION` *(default)* | 32 | every ordinary parent-child FK | master data should not disappear silently under a referencing row |

**Why `otp_verification` stays `CASCADE` while history tables use `NO ACTION`.** `otp_verification` holds ephemeral 5-minute verification challenges rather than long-term operational audit history, so removing a user account cleanly removes its pending OTPs with no multiple-cascade-path conflict. By contrast, `bin_sensor_reading`, `processed_material_output`, `request_status_history`, and `trip_bin_pickup` are immutable operational history (`SRS.md` §5 BR-07) and must never be wiped out silently by a parent delete.

**Caught late:** the catalog originally stated no `ON DELETE` at all for 7 of these (the weak-entity
owner FK on `bin_sensor_reading` and all six junction FKs), while the mapping document specified
`CASCADE`. The two disagreed, and since the catalog is the source of truth the generated schema would
have silently defaulted them to `NO ACTION`. Now stated explicitly in the catalog.

---

## 5. Relational and physical choices

### 5.1 Surrogate primary keys

Every strong entity uses `INT IDENTITY(1,1)` except `audit_log`, which uses `BIGINT IDENTITY(1,1)` for high-volume append-only logging. Natural keys (`employee_code`, `plate_number`, `code`) are declared as **alternate keys** via filtered `UNIQUE` indexes on soft-deleted master tables (`request_code` on `service_request` and `driver.license_number` use plain `UNIQUE` because those tables have no `deleted_at` column).

**Why:** a surrogate PK is stable under correction (a mistyped national ID can be fixed without
rewriting every referencing row) and it makes 2NF trivially true for 21 of the 28 tables, since a
single-column key admits no partial dependency. The natural keys are still enforced, so no uniqueness is
lost.

**Caught during the audit:** `truck.vin` was underlined as a candidate key but is **nullable**. A
candidate key cannot contain NULL (Lecture 4, entity integrity), so `vin` is now documented as a
filtered-unique constraint only, and is **not** a prime attribute. The same test exonerates
`employee.email` and `citizen.email`, which are nullable-unique and correctly left unmarked, while
`user_account.email` is `NOT NULL` and correctly marked.

### 5.2 Type choices worth defending

| Choice | Reason |
| --- | --- |
| `CHAR(17)` for VIN | ISO 3779, fixed length |
| `DECIMAL(9,6)` for lat/lng | 6 decimal places ≈ 11 cm, the GIS standard |
| `DECIMAL(10,2)` for weights | exact decimal arithmetic: the mass-balance sums in FR-17 must not drift as binary `FLOAT` does |
| `NVARCHAR` throughout | Arabic-safe |
| `NVARCHAR(20)` + `CHECK IN (…)` for enums | `SRS.md` §5 BR-02 forbids trivial lookup tables for simple enumerations |
| `deleted_at DATETIME2(0) NULL` | `SRS.md` §5 BR-04 soft-delete pattern; filtered unique indexes keep uniqueness among live rows |

**Corrected during the audit:** the weight rationale previously read *"never FLOAT; weighbridge accuracy
is ±10 kg"*. That argued against its own conclusion, since 2 decimal places is a thousand times the stated
instrument resolution. The real reason is exact decimal arithmetic for mass balance. Separately, the EWC
waste code was cited to "EU Directive 2008/98/EC"; the List of Waste is established by **Commission
Decision 2000/532/EC** as amended by **2014/955/EU**, and Directive 2008/98/EC Art. 7 only *refers* to
that list.

---

## 6. Normalization (Lecture 6)

### 6.1 Result

All 28 tables are **1NF** and **2NF**. **25 of 28** are 3NF unconditionally. Three carry stored derived
columns and are a documented departure (see §6.4).

### 6.2 Why 2NF is trivial for most tables, and how the rest were checked

2NF forbids a non-prime attribute depending on *part* of a composite key. A single-column key has no
proper subset, so 21 tables satisfy 2NF by construction. The seven with composite keys (4 weak entities
and 3 junctions) were each checked individually by asking, for every non-prime attribute, whether it
depends on one half of the key alone. `10_normalization_proof_28.md` §2–§3 records the answer per table.

The clearest case is `route_bin_stop`, which has a second candidate key `{route_id, stop_sequence}`
alongside the PK `{route_id, bin_id}`, so `bin_id` and `stop_sequence` are *both* prime, which changes
which attributes need checking at all.

### 6.3 How 3NF was checked

For each table: enumerate the FDs, then for every non-trivial `X → A` confirm that `X` is a superkey or
`A` is prime. 52 explicit FDs are written out in the proof. Where an FD looked plausible but does not
hold, the proof says why: for example, `trip_bin_pickup.outcome → exception_reason` is an *existence*
constraint from FR-12, enforced by `CHECK`, not a functional dependency, because two `BLOCKED` pickups
carry different reason text.

### 6.4 The three tables that are not strictly 3NF (stated plainly)

Five columns are derivable from other columns **in the same row**:

| Table | Column | Formula |
| --- | --- | --- |
| `fuel_log` | `total_cost_egp` | `liters_dispensed × unit_price_egp` |
| `intake_load` | `net_weight_kg` | `gross − tare` |
| `intake_load` | `accepted_weight_kg` | `gross − tare − rejected` |
| `service_request` | `sla_due_at` | f(`submitted_at`, `priority`) |
| `service_request` | `is_sla_met` | `resolved_at ≤ sla_due_at` |

Each creates an FD whose determinant is not a superkey and whose dependent is not prime. **On the strict
definition that is a 3NF violation, and we say so** rather than arguing around it.

**Why we keep them:** the reason 3NF forbids such an FD is that the redundancy permits the three
anomalies. As SQL Server `PERSISTED` computed columns, all three are impossible: the column cannot appear
in an `INSERT` column list or be assigned in an `UPDATE` (error 271), so the two copies can never
disagree; the determinants are in the same row and `NOT NULL`, so no insertion anomaly; deleting the
value requires deleting the row. The redundancy is **physical, not logical**; the column *is* the
expression.

**The route back is one line:** drop the five columns and read them from a view. No other table changes.

**What was wrong before:** the proof claimed *"Lecture 6 permits this (derived attributes may be stored
if the system guarantees consistency)."* We extracted all six lecture PDFs: **Lecture 6 never mentions
derived attributes**; its scope is guidelines, anomalies, NULLs, FDs and 1NF/2NF/3NF. Derived attributes
are a **Lecture 3** concept. The quoted permission does not exist. The defence is now argued from the 3NF
definition itself, which is what Lecture 6 *does* give us.

**And the fix labels are honest.** Normalization strips 11–13 identify a real 3NF violation and then
*keep* the column. A `PERSISTED` computed column is still stored and still redundantly determined; only
the write path closes. Calling that "now in 3NF" would be false, so those three strips are drawn in a
separate colour and labelled *"write path closed — FD REMAINS"*.

**Implementation constraint:** `SRS.md` §5 BR-05 notes that a persisted computed column must not
reference another computed column. `accepted_weight_kg` therefore spells out `gross − tare − rejected`
rather than `net − rejected`, and `is_sla_met` inlines the whole `sla_due_at` expression.

### 6.5 The snapshot caches are a different thing entirely

Three further columns look similar and are **not** 3NF violations:

| Table | Column | Caches |
| --- | --- | --- |
| `smart_bin` | `current_fill_pct` | latest `bin_sensor_reading.fill_pct` |
| `smart_bin` | `last_reading_at` | `MAX(reading_at)` for that bin |
| `collection_trip` | `total_collected_kg` | `SUM(intake_load.net_weight_kg)` for that trip |

**Why the distinction is exact:** normal forms are defined over the FDs *of a single relation*. The
determinant of each value above lives in a **different relation**, so there is no FD inside `smart_bin`
or `collection_trip` to violate anything. These are controlled cross-relation redundancy, sanctioned by
`SRS.md` §5 BR-06 and maintained by trigger. The risk is staleness, not an update anomaly, and the
mitigation is the trigger plus a reconciliation query, not decomposition.

So the answer to *"isn't `current_fill_pct` derived too?"* is **yes, but not from anything in its own
table, so 3NF has nothing to say about it**, which is a stronger position than the one in §6.4, not a weaker one.

### 6.6 Demonstrating the work: the 14 fixes

The schema is 3NF *by design*: the FD rules were applied while choosing entities, so no fat table ever
reached the DDL. That is good engineering and bad evidence. To make the reasoning visible we built a
deliberately denormalized **19-entity BEFORE** schema with 14 named defects and fixed each one.

| Class | Count | Fixes |
| --- | :-: | --- |
| 1NF (non-atomic or multivalued) | 4 | 1, 2, 3, 8 |
| UNF → 1NF (repeating group) | 2 | 4, 7 |
| **2NF (partial dependency)** | 1 | 5 |
| 3NF (transitive dependency) | 1 | 6 |
| 3NF (stored derived, retained) | 3 | 11, 12, 13 |
| NULL anomaly | 1 | 9 |
| Data loss | 2 | 10, 14 |
| **total** | **14** | |

11 are normal-form violations proper; the other 3 are design defects that normalization vocabulary does
not cover, and are labelled as such rather than inflating the count.

**Fix 5 was added during the audit** because the original 13 contained **no 2NF example at all**, though
Lecture 6 devotes five slides to it. It is a genuine one: after Fix 4 extracts the repeating group, a
careless extraction leaves `trip_date`/`truck_plate` dependent on `trip_id` alone and
`bin_code`/`bin_zone_id` on `bin_id` alone, which are partial dependencies on part of the composite key
`{trip_id, bin_id}`. The anomalies are concrete: re-dating a trip means one update per bin on it, and a
bin's code cannot be recorded until it appears on some trip.

**The +9 entities answer.** Each new entity traces to exactly one fix: `bin_sensor_reading` (1),
`truck_stream_compatibility` (2), `route_bin_stop` (3), `trip_bin_pickup` (4),
`processed_material_output` (7), `driver` + `facility_inspector` (9), `request_status_history` (10),
`otp_verification` (14). Note also that fixes 5, 6, 11, 12 and 13 add **no** entities: normalization is
not synonymous with adding tables, and we can demonstrate both kinds.

---

## 7. Decision log: alternatives considered and rejected

| Decision | Rejected alternative | Why |
| --- | --- | --- |
| 28 entities | keep 30 | `fee_payment` / `notification` contradict `SRS.md` §1.3 |
| Catalog is source of truth; diagrams generated | hand-maintain each artefact | four artefacts had already drifted into mutual contradiction |
| No FK ovals on the ERD | draw them dashed | duplicates the diamond, and collides with "derived" |
| ERD across 7 A3 sheets | one A3 at 53% | 4.8 pt type; unreadable, and no layout setting fixes it |
| `phone` single-valued | keep the double oval | Lecture 5 Step 6 would oblige a 29th relation |
| FK → subtype for role-bearing refs | FK → `EMPLOYEE` + trigger | declarative beats procedural at no cost |
| Surrogate PKs | natural keys as PKs | stability under correction; makes 2NF trivial |
| Keep 5 derived columns, labelled honestly | drop them for strict 3NF | read performance on the §6 KPIs; anomalies are provably impossible |
| Enum via `CHECK` | lookup tables | `SRS.md` §5 BR-02 |
| Subtypes for driver / inspector | nullable columns on `employee` | 85–95% NULLs |
| No `mechanic` subtype | subtype it for symmetry | no role-specific attributes; BR-01 forbids a 1:1 split without one |
| `smart_bin` coordinates: plain index, no `UQ` | filtered `UQ(location_lat, location_lng)` | multiple bins for different waste streams often share the exact same station coordinates; `bin_code` handles uniqueness |
| Drop SLA clock pausing (`is_sla_clock_paused`) | keep pausable SLA clock | keeps `sla_due_at` and `is_sla_met` as deterministic `PERSISTED` computed columns (`is_sla_met` returns `NULL` while open) |
| Filtered unique index on `user_account_id` | plain `UNIQUE(user_account_id)` | SQL Server allows only one `NULL` in a plain `UNIQUE` constraint; both `employee` and `citizen` use `WHERE user_account_id IS NOT NULL AND deleted_at IS NULL` |
| `NO ACTION` on history tables; `CASCADE` on OTP | `CASCADE` on all weak entities | protects immutable history (`BR-07`) and avoids cascade-path risks; OTPs are ephemeral 5-minute challenges |
| Omit `national_id` + Dynamic Data Masking | store `national_id` or split into 1:1 PII table | no FR/RPT needs `national_id` (data minimization); a 1:1 PII table in the same DB breaks `BR-01` without adding a real security boundary. Remaining PII (`email`, `phone`, `salary_egp`) uses SQL Server `MASKED WITH` |
| `citizen.phone` non-unique + sentinel `citizen_id = 0` | make `citizen.phone` `NOT NULL UNIQUE` or `service_request.citizen_id` nullable | phone numbers are recycled and reassigned across people over time, so they are not reliable identifiers; a reserved sentinel `citizen_id = 0` keeps `R31` total participation for anonymous/dispatched reports |

---

## 8. Known risks, and the prepared answer

| A marker might say | Answer |
| --- | --- |
| "Your ERD isn't on one A3 sheet." | It cannot be, at legible size; measurements are in `../erd/README.md`. Seven A3 sheets, verified complete and non-overlapping. |
| "Specialization isn't in our lectures." | Correct, and we flag it. Elmasri Ch. 4 / Ch. 9.2. The fallback design is documented. |
| "These five columns break 3NF." | Agreed, and named individually in §6.4, with the reason for keeping them and the one-line route back. |
| "Why is `vehicle_maintenance_order` in a waste project?" | FR-06 presupposes maintenance records; fuel and maintenance feed the "collection efficiency" KPI the brief requires. |
| "Where are the foreign keys on the ERD?" | Deliberately absent (§3.2). The FK view is the relational-schema sheet. |
| "Count your entities." | 25 boxes + 3 M:N diamonds = 28 relations. Stated on the diagram title. |
| "Show me a 2NF violation." | Fix 5 (§6.6). |

---

## 9. What this design does not yet include

Design and documentation are complete and verified. Production is not:

- SQL Server DDL for the 28 tables (the catalog has every type, constraint and default needed)
- Seed data
- The 10 DQL reports from `SRS.md` §6.2, with relational algebra and output screenshots
- The bonus set: GUI covering all DML, views, synonyms, roles and grants (**marked on all, not any**)
- The printed cover page

These carry the remaining marks. Nothing above blocks them.
