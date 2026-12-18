# Normalization Proof — 28-Entity Schema (1NF · 2NF · 3NF)

**Project:** Waste Management & Recycling System (E-JUST CNC 314 · Fall 2026)
**Scope:** All 28 entities in `12_entity_catalog_28.md`
**Target normal form:** 3NF (per Lecture 6; BCNF and higher explicitly out of scope)
**Rationale for every decision below:** `DESIGN_RATIONALE.md`
**Companion visualizations:** `../erd/svg/10_normalization_fixes_1to7.svg` & `11_normalization_fixes_8to14.svg` (the 14 BEFORE→AFTER strips of §7.1, also combined in `../erd/png/3_normalization_all_14_fixes.png`) and `../erd/svg/12_normalization_method.svg` (the UNF→1NF→2NF→3NF walkthrough)

---

## 0. Methodology (Lecture 6, slides on 1NF/2NF/3NF)

For every table *R* with attribute set *A(R)*, primary key *K*, candidate key set *CK(R)* and functional-dependency set *F(R)*, we prove:

| Normal Form | Condition | How we check |
| --- | --- | --- |
| **1NF** | every attribute value is atomic; no repeating groups; no multivalued attributes stored in one column | inspect each column's domain |
| **2NF** | 1NF AND every non-prime attribute is **fully functionally dependent** on every candidate key (i.e. no partial dependency on a proper subset of a composite key) | trivially satisfied when PK is a single surrogate; for composite PKs, show no attribute depends on a proper subset |
| **3NF** | 2NF AND no non-prime attribute is **transitively dependent** on any candidate key (i.e. for every non-trivial FD `X → A` in F+: either X is a superkey, or A is a prime attribute) | enumerate FDs; show no `nonprime → nonprime` FDs exist |

**Prime attribute** = member of any candidate key. **Non-prime** = everything else. We use surrogate single-column PKs (`IDENTITY(1,1)`) for most strong entities, which makes 2NF trivially hold and reduces 3NF to "no hidden transitive FD among non-key columns."

Natural keys (e.g. `employee_code`, `code`, `plate_number`) are declared as **alternate keys** via `UNIQUE` constraints; they are candidate keys, so their attributes are prime too.

---

## 1. Strong entities with single-column surrogate PK (19 tables)

For these, the only candidate keys are the surrogate PK and any declared `UNIQUE` natural key(s). 2NF is trivial. We only need to show 3NF.

§1.1–§1.16 cover one table each; §1.17 groups the three remaining account/audit tables. 16 + 3 = **19 strong entities**.

### 1.1 `waste_code`

- **Attributes:** waste_code_id, code, description, is_hazardous
- **Candidate keys:** {waste_code_id}, {code}
- **Prime:** waste_code_id, code · **Non-prime:** description, is_hazardous
- **FDs:** waste_code_id → {code, description, is_hazardous}; code → {waste_code_id, description, is_hazardous}
- **1NF** ✅ atomic (is_hazardous is BIT, not a list). **2NF** ✅ trivial. **3NF** ✅ no `nonprime → nonprime` FD; description and is_hazardous depend only on the key.

### 1.2 `zone`

- **Attributes:** zone_id, code, name, district, area_km2, population
- **Candidate keys:** {zone_id}, {code}
- **FDs:** zone_id → all; code → all
- **3NF** ✅ area_km2 and population are independent facts about the zone, not derivable from district.

### 1.3 `waste_stream`

- **Attributes:** waste_stream_id, code, name, bulk_density_kg_m3, is_divertible, is_hazmat_required, **waste_code_id (FK)**
- **Candidate keys:** {waste_stream_id}, {code}
- **FDs:** waste_stream_id → all; code → all; waste_code_id → {description, is_hazardous} — but those columns live in `waste_code`, not here. The FK is just a pointer.
- **3NF** ✅ the FK column `waste_code_id` is a prime-for-foreign-table but a **non-prime pointer** here. No transitive FD inside this table.

### 1.4 `smart_bin`

- **Attributes:** bin_id, bin_code, zone_id (FK), waste_stream_id (FK), location_lat, location_lng, capacity_liters, empty_depth_cm, full_depth_cm, alert_threshold_pct, current_fill_pct, last_reading_at, status, installed_date
- **Candidate keys:** {bin_id}, {bin_code}
- **3NF** ✅ Watch-list: `current_fill_pct` is a cached snapshot of the latest `bin_sensor_reading.fill_pct`. Technically a controlled cross-relation redundancy — see §5b (not an intra-relation 3NF FD violation).

### 1.5 `truck`

- **Attributes:** truck_id, plate_number, vin, truck_type, max_payload_kg, tare_weight_kg, compaction_ratio, has_sealed_body, status, last_tare_verified_at
- **Candidate keys:** {truck_id}, {plate_number}. `vin` is nullable, and a candidate key cannot contain NULL (Lecture 4, entity integrity) — it carries a *filtered* unique index only, so it is **not** a candidate key and `vin` is **not** a prime attribute.
- **3NF** ✅ compaction_ratio is a physical property, not derivable from truck_type (two trucks of the same type can have different compactors).

### 1.6 `employee`

- **Attributes:** employee_id, employee_code, first_name, last_name, phone, email, role_discriminator, hire_date, salary_egp, user_account_id (FK)
- **Candidate keys:** {employee_id}, {employee_code}
- **3NF** ✅ Note: `first_name` + `last_name` form a composite logical attribute (`full_name`); we decomposed the composite in the Chen ERD into atomic columns, satisfying 1NF. No FD `first_name → last_name` holds in general.

### 1.7 `fuel_log`

- **Attributes:** fuel_log_id, truck_id (FK), driver_id (FK → driver), fueled_at, odometer_km, liters_dispensed, unit_price_egp, **total_cost_egp (DERIVED)**, fuel_card_ref
- **Candidate keys:** {fuel_log_id}
- **FDs:** fuel_log_id → all; **{liters_dispensed, unit_price_egp} → total_cost_egp** ⚠️
- **3NF strict reading:** the second FD is a `nonprime → nonprime` → **violates 3NF**.
- **Resolution:** total_cost_egp is a **PERSISTED computed column** in SQL Server:

  ```sql
  total_cost_egp AS CAST(liters_dispensed * unit_price_egp AS DECIMAL(12,2)) PERSISTED
  ```

  The column cannot be written independently, so the update anomaly 3NF guards against cannot occur. This is a documented, deliberate departure from strict 3NF — argued in full in §5, which does **not** claim any lecture permits it.

### 1.8 `vehicle_maintenance_order`

- **Attributes:** maintenance_order_id, truck_id (FK), mechanic_id (FK), maintenance_type, reported_at, started_at, completed_at, status, labor_cost_egp, parts_cost_egp, notes
- **Candidate keys:** {maintenance_order_id}
- **3NF** ✅ labor_cost and parts_cost are independent; total_cost is NOT stored (would be the next derived attribute — omitted here to keep the strict count low).

### 1.9 `collection_route`

- **Attributes:** route_id, route_code, route_name, zone_id (FK), waste_stream_id (FK), estimated_distance_km, estimated_duration_min
- **Candidate keys:** {route_id}, {route_code}
- **3NF** ✅ estimated_duration is not functionally determined by estimated_distance (traffic, bin density differ).

### 1.10 `collection_schedule`

- **Attributes:** schedule_id, route_id (FK), day_of_week, shift_start, shift_end, frequency, effective_from, effective_to
- **Candidate keys:** {schedule_id}
- **3NF** ✅ shift_end is not derivable from shift_start (shifts vary in length).

### 1.11 `collection_trip`

- **Attributes:** trip_id, route_id (FK), schedule_id (FK, nullable for ad-hoc trips), truck_id (FK), driver_id (FK → driver), trip_date, started_at, completed_at, trip_status, total_collected_kg
- **Candidate keys:** {trip_id}
- **3NF** ✅ total_collected_kg is populated at trip close from `SUM(intake_load.net_weight_kg WHERE trip_id = …)`; it is a **materialized cross-relation aggregate** (see §5b, not an intra-relation 3NF FD violation).

### 1.12 `recycling_center`

- **Attributes:** center_id, center_code, name, address, zone_id (FK), center_type, daily_capacity_tons, max_contamination_pct
- **Candidate keys:** {center_id}, {center_code}
- **3NF** ✅ daily_capacity depends on physical center, not on center_type alone.

### 1.13 `intake_load`

- **Attributes:** intake_load_id, trip_id (FK), center_id (FK), inspector_id (FK → facility_inspector), batch_id (FK, nullable), gross_weight_kg, tare_weight_kg, **net_weight_kg (DERIVED)**, rejected_weight_kg, **accepted_weight_kg (DERIVED)**, contamination_pct, has_prohibitive_item, inspection_decision, weighed_at
- **Candidate keys:** {intake_load_id}
- **FDs:** intake_load_id → all; **{gross_weight_kg, tare_weight_kg} → net_weight_kg**; **{gross_weight_kg, tare_weight_kg, rejected_weight_kg} → accepted_weight_kg** ⚠️
- **3NF strict reading:** two derived-attribute violations.
- **Resolution:** both are `PERSISTED` computed columns; same justification as §1.7. See §5.

### 1.14 `processing_batch`

- **Attributes:** batch_id, center_id (FK), inspector_id (FK → facility_inspector), batch_status, opened_at, completed_at
- **3NF** ✅ nothing to flag.

### 1.15 `citizen`

- **Attributes:** citizen_id, first_name, last_name, phone, email, street, city, zone_id (FK), user_account_id (FK), registration_date
- **Candidate keys:** {citizen_id} (`national_id` omitted for PII minimization; `phone` is nullable and non-unique because phone numbers are recycled across individuals; `email` is nullable filtered-unique, not a candidate key)
- **3NF** ✅ address is decomposed into `street`, `city` (atomic). `city` is not functionally determined by `zone_id` in general (zone boundaries can cross city lines in Egypt — we keep them independent). If your lecture assumes `zone → city` holds, declare it and split — we assume it does not.

### 1.16 `service_request`

- **Attributes:** request_id, request_code, citizen_id (FK), zone_id (FK), bin_id (FK, nullable), category, priority, description, photo_url, submitted_at, **sla_due_at (DERIVED)**, assigned_employee_id (FK, nullable), status, resolved_at, resolution_notes, duplicate_of_request_id (FK, nullable), **is_sla_met (DERIVED)**, is_escalated, csat_score
- **FDs:** request_id → all; **{submitted_at, priority} → sla_due_at**; **{sla_due_at, resolved_at} → is_sla_met** ⚠️
- **Resolution:** both are `PERSISTED` computed columns; see §5.

### 1.17 `role`, `user_account`, `audit_log`

- All single-column surrogate PK, single-value columns, no transitive FDs among non-key attributes. **3NF** ✅.
- `audit_log.before_json` / `after_json` hold an opaque serialised snapshot. 1NF asks that a value be atomic *with respect to the schema that stores it* — this schema never joins, filters or projects on a field inside those documents, so the value is atomic here. (If a report ever needed `after_json.status`, that would be a genuine 1NF break and the field would have to be extracted.)

---

## 2. Weak entities (4 tables with identifying composite PK)

### 2.1 `bin_sensor_reading`

- **PK:** {bin_id, reading_at} — composite, bin_id is also FK to `smart_bin` (identifying)
- **Attributes:** bin_id, reading_at, measured_distance_cm, fill_pct, temperature_c, battery_pct, is_tilted, rssi_dbm, received_at
- **Prime:** bin_id, reading_at · **Non-prime:** measured_distance_cm, fill_pct, temperature_c, battery_pct, is_tilted, rssi_dbm, received_at
- **FDs:** {bin_id, reading_at} → all non-prime
- **2NF check:** does any non-prime depend on `bin_id` alone, or on `reading_at` alone? NO — every sensor reading is tied to the specific (bin, timestamp) tuple; one bin has many readings, one timestamp has many bins' readings. **2NF ✅**
- **3NF check:** no `nonprime → nonprime` FD. `fill_pct` is NOT functionally determined by `measured_distance_cm` alone — the computation `fill_pct = (empty_depth - measured) / (empty - full)` requires `smart_bin`'s calibration columns, which live in another table. So the FD does not hold within this table. **3NF ✅**

### 2.2 `processed_material_output`

- **PK:** {batch_id, output_line_no}
- **Attributes:** batch_id, output_line_no, material_grade, disposition_type, output_weight_kg, purity_pct, sale_price_egp
- **2NF ✅** no attribute depends on `batch_id` alone (grade varies per line) nor on `output_line_no` alone (meaningless without the batch).
- **3NF ✅** purity_pct and sale_price_egp are independent measurements per output line.

### 2.3 `request_status_history`

- **PK:** {request_id, history_seq_no}
- **Attributes:** request_id, history_seq_no, status_from, status_to, changed_at, actor_user_id (FK), note
- **2NF ✅** every non-prime describes the specific state transition, not the request alone nor the seq_no alone.
- **3NF ✅** no `nonprime → nonprime` FD; `status_to`, `changed_at`, `actor_user_id`, and `note` each depend on the full `{request_id, history_seq_no}` key.

### 2.4 `otp_verification`

- **PK:** {user_account_id, otp_seq_no}
- **Attributes:** user_account_id, otp_seq_no, purpose, code_hash, expires_at, consumed_at, attempt_count
- **2NF ✅ · 3NF ✅** — all non-prime attributes describe this specific OTP instance.

---

## 3. Associative (junction) tables for M:N relationships (3 tables)

### 3.1 `truck_stream_compatibility`

- **PK:** {truck_id, waste_stream_id} — both FK
- **Attributes:** truck_id, waste_stream_id
- **Pure junction.** No non-prime attributes → vacuously in BCNF (and therefore 3NF).

### 3.2 `route_bin_stop`

- **PK:** {route_id, bin_id}
- **Candidate keys:** {route_id, bin_id} and {route_id, stop_sequence} — the second is a declared alternate key (stop order is unique within a route), so `stop_sequence` and `bin_id` are **both prime**.
- **Non-prime:** estimated_service_min, arm_side
- **2NF ✅** neither non-prime depends on `route_id` alone (service time and arm side differ per bin) nor on `bin_id` alone (the same bin is serviced differently on a different route — different approach direction, hence a different `arm_side`).
- **3NF ✅** no `nonprime → nonprime` FD: `arm_side` is a function of the bin's kerbside geometry *on this route*, not of `estimated_service_min`, and vice versa.

### 3.3 `trip_bin_pickup`

- **PK:** {trip_id, bin_id}
- **Non-prime:** pickup_sequence, picked_at, pre_fill_pct, lifted_weight_kg, outcome, exception_reason, proof_photo_url
- **2NF ✅** every non-prime is specific to the (trip, bin) pickup event: `picked_at` is not determined by the trip alone (bins are serviced in sequence through the shift) nor by the bin alone (the same bin is picked on many trips).
- **3NF ✅** no `nonprime → nonprime` FD. The one candidate worth examining is `outcome → exception_reason`: SRS FR-12 requires a reason when `outcome ∈ {BLOCKED, NOT_OUT, MISSED}`, but that is an *existence* (NOT NULL) constraint, not a functional dependency — two `BLOCKED` pickups carry different reason text, so `outcome` does not determine `exception_reason`. Enforced by `CHECK`, not by decomposition.
- **Note:** `lifted_weight_kg` is *not* derivable from `pre_fill_pct` — fill percentage is a volume measure from an ultrasonic depth sensor and weight comes from the lift arm's load cell; the conversion needs `waste_stream.bulk_density_kg_m3`, which lives in another relation. No FD inside this table.

---

## 4. EER subtype tables (2 tables with inherited PK)

### 4.1 `driver`

- **PK:** {employee_id} — also FK to `employee` (ISA disjoint specialization)
- **Attributes:** employee_id, license_number, license_class, license_expiry_date, is_hazmat_certified, medical_cert_expiry_date
- **Candidate keys:** {employee_id}, {license_number}
- **1NF ✅ 2NF ✅** (trivial, single-column PK)
- **3NF ✅** — license_class does NOT functionally determine license_expiry_date (two class PROF_2 drivers have different expiry dates). is_hazmat_certified is independent of license_class in Egyptian regulations (requires separate endorsement).

**Design justification (anticipating grilling):** Why not flatten into `employee` with nullable columns?
- Would create ~6 NULL columns for 85% of employees (non-drivers).
- NULL violates Codd's rule for consistent interpretation.
- **Provenance, stated honestly:** EER specialization is **not covered by Lectures 1–6**. Lecture 3 stops at entities, attributes, relationships, degree, participation and weak entities; Lecture 5's mapping algorithm has no specialization step. The construct and its shared-PK mapping come from **Elmasri & Navathe Ch. 4 (EER model) and Ch. 9.2 (Option 8A, multiple relations for subclasses)**, which is the course textbook cited on every lecture title slide. We flag it as beyond-syllabus rather than attributing it to a lecture.
- It costs nothing in normal-form terms: each subtype table has a single-column PK, so 2NF is trivial and 3NF needs only the check below.

### 4.2 `facility_inspector`

- **PK:** {employee_id} — FK to `employee`
- **Attributes:** employee_id, center_id (FK), certification_code, cert_expiry_date
- **3NF ✅** — same reasoning as driver.

---

## 5. Stored derived attributes — where they are, and what normal form actually says

### 5.1 The five in-row derived columns

These five columns are computable from other columns **in the same row of the same table**:

| Table | Derived column | Formula |
| --- | --- | --- |
| `fuel_log` | `total_cost_egp` | `liters_dispensed * unit_price_egp` |
| `intake_load` | `net_weight_kg` | `gross_weight_kg - tare_weight_kg` |
| `intake_load` | `accepted_weight_kg` | `gross_weight_kg - tare_weight_kg - rejected_weight_kg` |
| `service_request` | `sla_due_at` | `DATEADD(hour, <4 / 24 / 48 / 120 by priority>, submitted_at)` |
| `service_request` | `is_sla_met` | `CASE WHEN resolved_at IS NULL THEN NULL WHEN resolved_at <= <inlined sla_due_at> THEN 1 ELSE 0 END` |

### 5.2 What the lectures actually say

Two separate lecture concepts are in play, and it matters which is which:

- **Derived attributes are a Lecture 3 concept.** Lecture 3, *Types of Attributes*: *"**Derived Attribute:** Its value is calculated from other attributes. Example: Age derived from Date of Birth."* Lecture 3 gives the ER notation (dashed oval) and nothing about storage.
- **Lecture 6 does not discuss derived attributes at all.** Its scope is: informal design guidelines, redundancy and update/insert/delete anomalies, NULL values in tuples, functional dependencies, and 1NF/2NF/3NF based on primary keys. **There is no statement in Lecture 6 permitting or forbidding the storage of a derived value.** We therefore do not claim one. The defence below is argued from the 3NF definition itself, which is what Lecture 6 does give us.

### 5.3 The strict 3NF reading — stated honestly

3NF (Lecture 6): for every non-trivial FD `X → A`, either `X` is a superkey or `A` is prime.

Each derived column creates an FD whose determinant is not a superkey and whose dependent is not prime:

```sql
{liters_dispensed, unit_price_egp}            → total_cost_egp
{gross_weight_kg, tare_weight_kg}             → net_weight_kg
{gross_weight_kg, tare_weight_kg,
 rejected_weight_kg}                          → accepted_weight_kg
{submitted_at, priority}                      → sla_due_at
{resolved_at, sla_due_at}                     → is_sla_met
```

**So on the strict definition, storing these columns violates 3NF.** We state that plainly rather than argue around it. A textbook-pure 3NF schema drops all five and recomputes them in each `SELECT` (or in a view).

### 5.4 Why we keep them anyway

The reason 3NF forbids a `nonprime → nonprime` FD is that the redundancy permits the three anomalies Lecture 6 names. We keep the columns **only because the DBMS removes the mechanism by which those anomalies occur**, not because the FD disappears:

| Lecture-6 anomaly | Can it occur here? |
| --- | --- |
| **Update anomaly** — one copy changed, the other not | **No.** The columns are SQL Server `PERSISTED` computed columns. They cannot be named in an `INSERT` column list or assigned in an `UPDATE`; attempting it raises error 271. The determinant is the only writable copy, so the two can never disagree. |
| **Insertion anomaly** — a derived value inserted without its determinants | **No.** All determinants are in the same row and `NOT NULL`, so the row cannot exist without them. |
| **Deletion anomaly** — losing the derived fact independently | **No.** Deleting the value requires deleting the row. |

The redundancy is therefore **physical (storage) rather than logical**: logically the column *is* the expression, re-evaluated by the engine. This is a deliberate, documented trade of strict 3NF for read performance on the KPI reports in `SRS.md` §6 — not an oversight.

**Honest summary for the viva:** *"Five columns are stored derived values. On the strict 3NF definition that is a violation, and we can name the FD for each one. We keep them as PERSISTED computed columns because that makes all three update anomalies physically impossible, and we show them as dashed ovals in the Chen ERD so the derivation is visible. If you want strict 3NF, drop the five columns and compute them in a view (e.g. `dbo.vw_derived_metrics`) instead — no other table changes."*

> **Implementation constraint (`SRS.md` §5 BR-05):** a persisted computed column must be written **without referencing another computed column**. `accepted_weight_kg` therefore spells out `gross - tare - rejected` rather than `net - rejected`, and `is_sla_met` must likewise inline the whole `sla_due_at` expression (returning `NULL` while `resolved_at IS NULL` so open tickets are not counted as missed):
>
> ```sql
> is_sla_met AS CAST(
>   CASE WHEN resolved_at IS NULL THEN NULL
>        WHEN resolved_at <= DATEADD(hour,
>          CASE priority WHEN 'P1_URGENT' THEN 4 WHEN 'P2_HIGH' THEN 24
>                        WHEN 'P3_STANDARD' THEN 48 ELSE 120 END,
>          submitted_at) THEN 1 ELSE 0 END AS BIT) PERSISTED
> ```
>
> `PERSISTED` additionally requires the expression to be deterministic, which rules out wrapping the SLA table in a scalar UDF — the `CASE` must be inline, as above.

---

## 5b. Snapshot caches — a different thing, and *not* a normal-form question

Three further columns are often mistaken for the above, and a TA may well ask about them:

| Table | Column | What it caches |
| --- | --- | --- |
| `smart_bin` | `current_fill_pct` | `fill_pct` of the latest `bin_sensor_reading` for this bin |
| `smart_bin` | `last_reading_at` | `MAX(reading_at)` over `bin_sensor_reading` for this bin |
| `collection_trip` | `total_collected_kg` | `SUM(intake_load.net_weight_kg)` for this trip |

**These are not 3NF violations, and the distinction is exact.** Normal forms are defined over the FDs *of a single relation*. The determinant of each value above lives in a **different relation**, so there is no FD within `smart_bin` or `collection_trip` to violate anything — `smart_bin` has no column, or set of columns, that determines `current_fill_pct`.

What they are is **controlled cross-relation redundancy**: a materialised aggregate, sanctioned by `SRS.md` §5 BR-06 and maintained by trigger alongside the append-only detail rows (`SRS.md` §5 BR-07). The risk is staleness, not an update anomaly, and the mitigation is the trigger plus a reconciliation query — not decomposition. Decomposing would be meaningless here: the detail tables already exist and are already the source of truth.

So the correct answer to *"isn't `current_fill_pct` derived too?"* is: **yes, but not from anything in its own table, so 3NF has nothing to say about it.** That is a stronger position than the one in §5, not a weaker one.

---

## 6. Summary matrix

| # | Table | PK type | 1NF | 2NF | 3NF | Notes |
| --- | --- | --- | :-: | :-: | :-: | --- |
| 1 | waste_code | surrogate | ✅ | ✅ | ✅ | |
| 2 | zone | surrogate | ✅ | ✅ | ✅ | |
| 3 | waste_stream | surrogate | ✅ | ✅ | ✅ | |
| 4 | smart_bin | surrogate | ✅ | ✅ | ✅ | `current_fill_pct`, `last_reading_at` = cross-relation caches (§5b), not FD violations |
| 5 | bin_sensor_reading | composite weak | ✅ | ✅ | ✅ | |
| 6 | truck | surrogate | ✅ | ✅ | ✅ | `vin` nullable -> not a candidate key |
| 7 | truck_stream_compatibility | composite junction | ✅ | ✅ | ✅ | no non-prime attribute -> vacuously BCNF |
| 8 | employee | surrogate | ✅ | ✅ | ✅ | |
| 9 | driver | inherited PK | ✅ | ✅ | ✅ | EER subtype (Elmasri Ch. 4) |
| 10 | facility_inspector | inherited PK | ✅ | ✅ | ✅ | EER subtype |
| 11 | fuel_log | surrogate | ✅ | ✅ | ⚠️ | **3NF\***  `total_cost_egp` stored derived -- see §5 |
| 12 | vehicle_maintenance_order | surrogate | ✅ | ✅ | ✅ | `total_cost` deliberately NOT stored |
| 13 | collection_route | surrogate | ✅ | ✅ | ✅ | |
| 14 | route_bin_stop | composite junction | ✅ | ✅ | ✅ | AK {route_id, stop_sequence} |
| 15 | collection_schedule | surrogate | ✅ | ✅ | ✅ | |
| 16 | collection_trip | surrogate | ✅ | ✅ | ✅ | `total_collected_kg` = cross-relation cache (§5b) |
| 17 | trip_bin_pickup | composite junction | ✅ | ✅ | ✅ | `outcome -> exception_reason` is a CHECK, not an FD |
| 18 | recycling_center | surrogate | ✅ | ✅ | ✅ | |
| 19 | intake_load | surrogate | ✅ | ✅ | ⚠️ | **3NF\***  `net_weight_kg`, `accepted_weight_kg` stored derived -- see §5 |
| 20 | processing_batch | surrogate | ✅ | ✅ | ✅ | |
| 21 | processed_material_output | composite weak | ✅ | ✅ | ✅ | |
| 22 | citizen | surrogate | ✅ | ✅ | ✅ | `city` not determined by `zone_id` -- see §1.15 |
| 23 | service_request | surrogate | ✅ | ✅ | ⚠️ | **3NF\***  `sla_due_at`, `is_sla_met` stored derived -- see §5 |
| 24 | request_status_history | composite weak | ✅ | ✅ | ✅ | |
| 25 | role | surrogate | ✅ | ✅ | ✅ | |
| 26 | user_account | surrogate | ✅ | ✅ | ✅ | |
| 27 | otp_verification | composite weak | ✅ | ✅ | ✅ | |
| 28 | audit_log | surrogate | ✅ | ✅ | ✅ | `before_json`/`after_json` atomic w.r.t. this schema -- see §1.17 |

**Tables proved: 28** — 19 strong + 4 weak + 3 associative + 2 EER subtype = 28, matching `12_entity_catalog_28.md`.

**Overall verdict.** All 28 tables satisfy **1NF** and **2NF** unconditionally.

**25 of 28 tables satisfy 3NF unconditionally.** The three marked `3NF*` — `fuel_log`, `intake_load`, `service_request` — carry five stored derived columns which, on the strict Lecture-6 definition, *are* 3NF violations; §5 names the offending FD for each, explains why we keep them as `PERSISTED` computed columns, and gives the one-line route back to strict 3NF. We claim no lecture exemption for them.

The three snapshot caches (`smart_bin.current_fill_pct`, `smart_bin.last_reading_at`, `collection_trip.total_collected_kg`) are **not** 3NF violations: their determinants live in other relations, so no intra-relation FD exists. See §5b.

---

## 7. BEFORE / AFTER — real decomposition of our own schema

Our 28-entity schema is in 3NF *by design* — we applied the FD rules while choosing entities, so no "fat table" ever reached the DDL. To make the normalization work visible and gradeable, we built a deliberately denormalized **BEFORE** version of the same system (19 entities, 14 named violations) and set it beside the actual **AFTER** version.

| Artefact | File |
| --- | --- |
| BEFORE diagram (19 entities, violations highlighted) | `../erd/svg/09_erd_before_normalization.svg` (and `pdf/`) |
| AFTER diagram (28 entities, 3NF) | `../erd/svg/08_erd_full_poster.svg` (and `pdf/`) |
| All-fixes grid, 14 BEFORE→AFTER strips | `../erd/svg/10_normalization_fixes_1to7.svg`, `11_normalization_fixes_8to14.svg` |
| UNF→1NF→2NF→3NF method walkthrough | `../erd/svg/12_normalization_method.svg` (and `pdf/`) |

### 7.1 Violations in the BEFORE schema, with their fixes

| # | BEFORE table | BEFORE problem column(s) | Violation | AFTER fix |
| --- | --- | --- | --- | --- |
| 1 | `smart_bin` | `readings_json` (nested time-series blob) | **1NF** — non-atomic | Extracted weak entity `bin_sensor_reading`, PK `{bin_id, reading_at}` |
| 2 | `truck` | `allowed_stream_codes` = `"GEN,REC,ORG"` | **1NF** — multivalued in a CSV string | Extracted M:N junction `truck_stream_compatibility` |
| 3 | `collection_route` | `bin_ids_sequence` = `"12,17,23,41"` | **1NF** — multivalued ordered list | Extracted M:N junction `route_bin_stop` with `stop_sequence` |
| 4 | `collection_trip` | `pickup_1_bin_id`, `pickup_1_weight`, … `pickup_20_*` | **UNF** — repeating group, fixed-size hack | Extracted M:N junction `trip_bin_pickup` |
| **5** | **`trip_bin_pickup`** *(the naive extraction from Fix 4)* | **`trip_date`, `truck_plate`** depend on `trip_id` alone; **`bin_code`, `bin_zone_id`** depend on `bin_id` alone | **2NF** — partial dependency on part of the composite PK `{trip_id, bin_id}` | Dropped all four; they are reached by JOIN to `collection_trip` and `smart_bin`. See §7.1a |
| 6 | `collection_trip` | `truck_plate`, `truck_max_payload` | **3NF** — transitive `trip_id → truck_id → truck_plate` | Dropped — JOIN to `truck` |
| 7 | `processing_batch` | `output_1_grade` … `output_5_weight` | **UNF** — repeating group | Extracted weak entity `processed_material_output`, PK `{batch_id, output_line_no}` |
| 8 | `citizen` | `phones` = `"010…,011…"` | **1NF** — multivalued in a CSV string | Atomized to a single `phone` column. **The ERD shows a single oval, not a double oval** — see §7.1b |
| 9 | `employee` | 5 nullable driver columns + 2 nullable inspector columns | **NULL anomaly** — 85–95% NULL; 3NF-safe but breaks Codd's rule on consistent interpretation | EER disjoint specialization → `driver`, `facility_inspector` sharing the PK |
| 10 | `service_request` | `previous_status` (one slot only) | **Data loss** — not a normal-form break, but no audit trail is reconstructable | Extracted weak entity `request_status_history`, PK `{request_id, history_seq_no}` |
| 11 | `service_request` | `sla_due_at`, `is_sla_met` as plain writable columns | **3NF** — derived from `submitted_at`, `priority`, `resolved_at` | **Column retained** as a `PERSISTED` computed column. The FD still exists; what is removed is the ability to write an inconsistent value. **Not a strict-3NF fix** — see §5.3 |
| 12 | `fuel_log` | `total_cost_egp` as a plain writable column | **3NF** — derived from `liters_dispensed × unit_price_egp` | **Column retained** as `PERSISTED`. Same caveat as #11 |
| 13 | `intake_load` | `net_weight_kg`, `accepted_weight_kg` as plain writable columns | **3NF** — derived | **Column retained** as `PERSISTED`. Same caveat as #11 |
| 14 | `user_account` | `last_otp_hash`, `last_otp_expires`, `otp_attempt_count` | **Data loss** — latest OTP only; rate-limit forensics impossible | Extracted weak entity `otp_verification`, PK `{user_account_id, otp_seq_no}` |

> **Fixes 11–13 are labelled honestly.** They identify a real 3NF violation and then *keep the column*. A `PERSISTED` computed column is still stored and still redundantly determined — the dependency is unchanged, only the write path is closed. Calling this "now in 3NF" would be false; we call it a documented departure and show the route back in §5.4. Strips 11–13 are drawn in a **separate colour** in sheet 11 (`11_normalization_fixes_8to14`) for exactly this reason.

#### 7.1a Fix 5 in full — the 2NF step

This is the only fix where 2NF, specifically, is the binding constraint, so it is worth writing out. After Fix 4 extracts the repeating group, a careless extraction copies the parent descriptors along with it:

```sql
TRIP_BIN_PICKUP(trip_id, bin_id,          <- composite PK
                picked_at, lifted_weight_kg, outcome,
                trip_date, truck_plate,    <- depend on trip_id ONLY
                bin_code, bin_zone_id)     <- depend on bin_id  ONLY
```

FDs present:

```sql
{trip_id, bin_id} -> picked_at, lifted_weight_kg, outcome     (full  - fine)
{trip_id}         -> trip_date, truck_plate                   (PARTIAL - 2NF violation)
{bin_id}          -> bin_code, bin_zone_id                    (PARTIAL - 2NF violation)
```

`trip_date`, `truck_plate`, `bin_code`, `bin_zone_id` are non-prime and each depends on a **proper subset** of the candidate key — the exact condition 2NF forbids. The anomalies are concrete: re-dating a trip means updating one row per bin on that trip (update anomaly), and a bin's `bin_code` cannot be recorded until it appears on some trip (insertion anomaly).

**Decomposition:** project the partial dependencies back onto the relations that already own them — `collection_trip(trip_id, trip_date, truck_id)` and `smart_bin(bin_id, bin_code, zone_id)` — and keep only the fully-dependent attributes in the junction. Lossless, because `trip_id` and `bin_id` remain as FKs. This yields the `trip_bin_pickup` in §3.3, which is in 2NF and 3NF.

#### 7.1b Fix 8 and the multivalued-attribute rule

Lecture 5 Step 6 is mandatory: *"Multivalued Attributes: require the creation of a separate table… the primary key is usually a combination of the foreign key and the multivalued attribute."* There is no "conceptual only" exemption.

We therefore took the decision explicitly: **`citizen.phone` is single-valued.** One contact number per citizen, as in the reference schema (`SRS.md` §8 #19). The Chen ERD draws it as a **plain oval**, Step 6 of the mapping yields **zero** relations, and the claim "no multivalued attributes in this schema" is true of every artefact. The earlier draft drew a double oval while mapping it to one column — that contradiction is resolved in favour of the reference.

*(Had we kept it multivalued, the obligatory consequence would have been a `citizen_phone(citizen_id, phone)` relation with PK `{citizen_id, phone}` — 29 relations, and Fix 8 would read "extract table" rather than "atomize".)*

### 7.2 Violation tally

| Normal form / defect class | Count | Fixes |
| --- | :-: | --- |
| **1NF** (non-atomic or multivalued) | 4 | 1, 2, 3, 8 |
| **UNF → 1NF** (repeating group) | 2 | 4, 7 |
| **2NF** (partial dependency) | 1 | 5 |
| **3NF** (transitive dependency) | 1 | 6 |
| **3NF** (stored derived value — retained, see §5) | 3 | 11, 12, 13 |
| **NULL anomaly** (not a normal-form break) | 1 | 9 |
| **Data loss** (not a normal-form break) | 2 | 10, 14 |
| **TOTAL** | **14** | |

Normal-form violations proper: 4 + 2 + 1 + 1 + 3 = **11**. The other 3 are design defects that normalization vocabulary does not cover, and we label them as such rather than inflating the normal-form count.

### 7.3 Entity count impact

| | Entities | Normal-form violations |
| --- | :-: | --- |
| BEFORE | 19 | 11 |
| AFTER | 28 | 0 strict, **3 documented departures** (§5) |

**+9 entities.** Each one is traceable to a specific fix:

| New entity | Introduced by |
| --- | --- |
| `bin_sensor_reading` | Fix 1 (1NF) |
| `truck_stream_compatibility` | Fix 2 (1NF) |
| `route_bin_stop` | Fix 3 (1NF) |
| `trip_bin_pickup` | Fix 4 (UNF) |
| `processed_material_output` | Fix 7 (UNF) |
| `driver` | Fix 9 (NULL anomaly) |
| `facility_inspector` | Fix 9 (NULL anomaly) |
| `request_status_history` | Fix 10 (data loss) |
| `otp_verification` | Fix 14 (data loss) |

That is the answer to *"why so many entities?"*: **every one of the nine fixes a specific, named violation in the denormalized draft.** None is padding. Note also that fixes 5, 6, 11, 12 and 13 add **no** entities at all — normalization is not synonymous with adding tables, and we can show both kinds of fix.

### 7.4 Grading guide

Walking BEFORE → AFTER, each row of §7.1 can be checked:

1. Can the violation be found in the BEFORE diagram? (Red / orange / blue highlighting makes it visible.)
2. Can the fix be traced to a specific entity or column change in AFTER?
3. Can we name the normal form violated, and the one achieved?

For rows 1–10 and 14 the answer is an unqualified yes. For rows 11–13 the answer is *"3NF violated, violation retained deliberately, mechanism of harm removed, strict fix documented"* — which is the honest answer, and the one we will give.
