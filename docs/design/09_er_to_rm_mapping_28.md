# ER → Relational Mapping — 28-Entity Schema

**Project:** Waste Management & Recycling System (E-JUST CNC 314 · Fall 2026)
**Source:** `../erd/svg/08_erd_full_poster.svg` (the AFTER / 3NF ERD) + `12_entity_catalog_28.md`
**Rationale for every decision below:** `DESIGN_RATIONALE.md`
**Algorithm:** Elmasri & Navathe *Fundamentals of Database Systems* Ch. 9 — 7-step ER→Relational mapping, as presented in Lecture 5
**Target normal form:** 3NF (proof in `10_normalization_proof_28.md`)

---

## 0. The Lecture-5 algorithm (reminder)

| Step | Input | Output |
| --- | --- | --- |
| **1** | each strong (regular) entity type | one relation; PK = entity's key attribute; all simple attributes become columns |
| **2** | each weak entity type *W* owned by *E* | one relation; PK = (partial key of W) ∪ (PK of E); add FK to E |
| **3** | each binary 1:1 relationship *R* between *E₁* and *E₂* | put FK on one side — preferably the one with total participation; or merge into one relation if both totals |
| **4** | each binary 1:N relationship *R* between *E₁* (1) and *E₂* (N) | put FK on the N side, referencing E₁'s PK; add relationship attributes to the same N-side relation |
| **5** | each binary M:N relationship *R* between *E₁* and *E₂* | create a new relation; PK = (PK of E₁) ∪ (PK of E₂); add FKs to both; include relationship attributes |
| **6** | each multivalued attribute *M* of entity *E* | create a new relation; PK = (PK of E) ∪ M; FK to E |
| **7** | each n-ary (n ≥ 3) relationship *R* | create a new relation; PK = combination of participating entities' PKs; add FKs to each participant |

Notation used below:
- `R(a1, **a2**, _a3_, a4)` — relation R, PK = `a1`, candidate/alternate key = `a2` (bold), FK = `a3` (italic)
- All attributes are atomic (1NF).
- Surrogate PKs use `INT IDENTITY(1,1)` in SQL Server; shown here as `_id`.

---

## STEP 1 — Strong entity types → 19 relations

Each regular entity in the ER diagram becomes one relation, with the simple attributes of the entity as columns, and the entity's key as the PK. Composite attributes (e.g. `full_name → first_name + last_name`) are flattened into their component columns per Lecture 5's rule. Multivalued attributes are NOT handled here — they are Step 6. This schema has none; `citizen.phone` is single-valued by decision, see Step 6.

### 1.1 `ROLE`

```sql
ROLE(role_id, role_code, description)
  PK: {role_id}
  AK: {role_code}
```

### 1.2 `USER_ACCOUNT` (FK to ROLE added in Step 4)

```sql
USER_ACCOUNT(user_account_id, username, email, password_hash, password_salt,
             is_active, failed_login_count, locked_until, last_login_at)
  PK: {user_account_id}
  AK: {username}, {email}
```

### 1.3 `EMPLOYEE`

Composite attribute `full_name` → flattened to `first_name`, `last_name`.

```sql
EMPLOYEE(employee_id, employee_code,
         first_name, last_name, phone, email,
         role_discriminator, hire_date, salary_egp)
  PK: {employee_id}
  AK: {employee_code}
```

### 1.4 `CITIZEN`

Composite attributes `full_name` and `address` flattened.

```sql
CITIZEN(citizen_id,
        first_name, last_name, phone, email,
        street, city,
        registration_date)
  PK: {citizen_id}
  -- No natural AK: national_id omitted for PII minimization; phone is nullable/non-unique (recycled numbers);
  -- email is nullable filtered-unique (not a candidate key). Sentinel citizen_id = 0 holds anonymous/dispatched reports.
```

### 1.5 `WASTE_CODE`

```sql
WASTE_CODE(waste_code_id, code, description, is_hazardous)
  PK: {waste_code_id}
  AK: {code}
```

### 1.6 `ZONE`

```sql
ZONE(zone_id, code, name, district, area_km2, population)
  PK: {zone_id}
  AK: {code}
```

### 1.7 `WASTE_STREAM`

```sql
WASTE_STREAM(waste_stream_id, code, name, bulk_density_kg_m3,
             is_divertible, is_hazmat_required)
  PK: {waste_stream_id}
  AK: {code}
  (FK waste_code_id added in Step 4)
```

### 1.8 `SMART_BIN`

```sql
SMART_BIN(bin_id, bin_code,
          location_lat, location_lng,
          capacity_liters, empty_depth_cm, full_depth_cm, alert_threshold_pct,
          current_fill_pct, last_reading_at, status, installed_date)
  PK: {bin_id}
  AK: {bin_code}
  (FKs zone_id, waste_stream_id added in Step 4)
```

### 1.9 `TRUCK`

```sql
TRUCK(truck_id, plate_number, vin,
      truck_type, max_payload_kg, tare_weight_kg,
      compaction_ratio, has_sealed_body, status, last_tare_verified_at)
  PK: {truck_id}
  AK: {plate_number}   -- vin is nullable, so it carries a filtered unique index only (not a candidate key)
```

### 1.10 `RECYCLING_CENTER`

```sql
RECYCLING_CENTER(center_id, center_code, name, address,
                 center_type, daily_capacity_tons, max_contamination_pct)
  PK: {center_id}
  AK: {center_code}
  (FK zone_id added in Step 4)
```

### 1.11 `COLLECTION_ROUTE`

```sql
COLLECTION_ROUTE(route_id, route_code, route_name,
                 estimated_distance_km, estimated_duration_min)
  PK: {route_id}
  AK: {route_code}
  (FKs zone_id, waste_stream_id added in Step 4)
```

### 1.12 `COLLECTION_SCHEDULE`

```sql
COLLECTION_SCHEDULE(schedule_id,
                    day_of_week, shift_start, shift_end,
                    frequency, effective_from, effective_to)
  PK: {schedule_id}
  (FK route_id added in Step 4)
```

### 1.13 `COLLECTION_TRIP`

```sql
COLLECTION_TRIP(trip_id,
                trip_date, started_at, completed_at,
                trip_status, total_collected_kg)
  PK: {trip_id}
  (FKs route_id, schedule_id, truck_id, driver_id added in Step 4)
```

### 1.14 `INTAKE_LOAD`

Two derived attributes (`net_weight_kg`, `accepted_weight_kg`) are PERSISTED computed columns — Step 1 lists them because they *are* stored, with DBMS-enforced consistency (defended in normalization proof §5).

```sql
INTAKE_LOAD(intake_load_id,
            gross_weight_kg, tare_weight_kg,
            net_weight_kg,            -- PERSISTED (derived)
            rejected_weight_kg,
            accepted_weight_kg,       -- PERSISTED (derived)
            contamination_pct, has_prohibitive_item,
            inspection_decision, weighed_at)
  PK: {intake_load_id}
  (FKs trip_id, center_id, inspector_id, batch_id added in Step 4)
```

### 1.15 `PROCESSING_BATCH`

```sql
PROCESSING_BATCH(batch_id, batch_status, opened_at, completed_at)
  PK: {batch_id}
  (FKs center_id, inspector_id added in Step 4)
```

### 1.16 `FUEL_LOG`

```sql
FUEL_LOG(fuel_log_id,
         fueled_at, odometer_km, liters_dispensed, unit_price_egp,
         total_cost_egp,          -- PERSISTED (derived)
         fuel_card_ref)
  PK: {fuel_log_id}
  (FKs truck_id, driver_id added in Step 4)
```

### 1.17 `VEHICLE_MAINTENANCE_ORDER`

```sql
VEHICLE_MAINTENANCE_ORDER(maintenance_order_id,
                          maintenance_type, reported_at, started_at, completed_at,
                          status, labor_cost_egp, parts_cost_egp, notes)
  PK: {maintenance_order_id}
  (FKs truck_id, mechanic_id added in Step 4)
```

### 1.18 `SERVICE_REQUEST`

Self-referencing FK `duplicate_of_request_id` is a 1:N recursive relationship, handled in Step 4.

```sql
SERVICE_REQUEST(request_id, request_code,
                category, priority, description, photo_url,
                submitted_at,
                sla_due_at,              -- PERSISTED (derived)
                status, resolved_at, resolution_notes,
                is_sla_met,              -- PERSISTED (derived, NULL while open)
                is_escalated,
                csat_score)
  PK: {request_id}
  AK: {request_code}
  (FKs citizen_id, zone_id, bin_id, assigned_employee_id, duplicate_of_request_id added in Step 4)
```

### 1.19 `AUDIT_LOG`

```sql
AUDIT_LOG(audit_log_id,
          table_name, record_pk, action, before_json, after_json, logged_at)
  PK: {audit_log_id}
  (FK user_account_id added in Step 4)
```

---

## STEP 2 — Weak entity types → 4 relations

Each weak entity becomes a relation whose PK is the **partial key** of the weak entity combined with the PK of its identifying (owner) entity, plus an FK to that owner.

### 2.1 `BIN_SENSOR_READING` — owner: `SMART_BIN`, partial key: `reading_at`

```sql
BIN_SENSOR_READING(bin_id, reading_at,
                   measured_distance_cm, fill_pct, temperature_c,
                   battery_pct, is_tilted, rssi_dbm, received_at)
  PK: {bin_id, reading_at}
  FK: bin_id → SMART_BIN(bin_id)  ON DELETE NO ACTION
```

### 2.2 `PROCESSED_MATERIAL_OUTPUT` — owner: `PROCESSING_BATCH`, partial key: `output_line_no`

```sql
PROCESSED_MATERIAL_OUTPUT(batch_id, output_line_no,
                          material_grade, disposition_type,
                          output_weight_kg, purity_pct, sale_price_egp)
  PK: {batch_id, output_line_no}
  FK: batch_id → PROCESSING_BATCH(batch_id)  ON DELETE NO ACTION
```

### 2.3 `REQUEST_STATUS_HISTORY` — owner: `SERVICE_REQUEST`, partial key: `history_seq_no`

```sql
REQUEST_STATUS_HISTORY(request_id, history_seq_no,
                       status_from, status_to, changed_at, note)
  PK: {request_id, history_seq_no}
  FK: request_id → SERVICE_REQUEST(request_id)  ON DELETE NO ACTION
  (FK actor_user_id added in Step 4)
```

### 2.4 `OTP_VERIFICATION` — owner: `USER_ACCOUNT`, partial key: `otp_seq_no`

```sql
OTP_VERIFICATION(user_account_id, otp_seq_no,
                 purpose, code_hash, expires_at, consumed_at, attempt_count)
  PK: {user_account_id, otp_seq_no}
  FK: user_account_id → USER_ACCOUNT(user_account_id)  ON DELETE CASCADE
```

**Note on `ON DELETE`:** Operational and audit weak entities (`BIN_SENSOR_READING`, `PROCESSED_MATERIAL_OUTPUT`, `REQUEST_STATUS_HISTORY`) use `ON DELETE NO ACTION` because master tables use soft deletes (`deleted_at`), logs are immutable (`SRS.md` §5 BR-07), and `NO ACTION` prevents accidental history wipeout and SQL Server multiple-cascade-path errors. `OTP_VERIFICATION` keeps `ON DELETE CASCADE` because OTP rows are ephemeral 5-minute security challenges rather than long-term audit history.

---

## STEP 3 — Binary 1:1 relationships → 4 cases

The rule: put the FK in the relation whose side has **total** participation (so the FK can be `NOT NULL`). If both partial, FK goes on the side where NULLs are less common.

### 3.1 `EMPLOYEE ↔ USER_ACCOUNT` (partial on both; most employees eventually get a login)

FK placed on `EMPLOYEE` (nullable). Because SQL Server treats two `NULL`s as equal in a plain `UNIQUE` constraint, uniqueness is enforced with a **filtered unique index** (`WHERE user_account_id IS NOT NULL AND deleted_at IS NULL`).

```sql
ALTER TABLE EMPLOYEE
  ADD user_account_id INT NULL,
      FK (user_account_id) → USER_ACCOUNT(user_account_id);
CREATE UNIQUE INDEX uq_employee_user_account
  ON EMPLOYEE(user_account_id) WHERE user_account_id IS NOT NULL AND deleted_at IS NULL;
```

### 3.2 `CITIZEN ↔ USER_ACCOUNT` (partial on both; some citizens self-register, others are added by field agents)

Same pattern (consistent nullable 1:1 link with filtered unique index):

```sql
ALTER TABLE CITIZEN
  ADD user_account_id INT NULL,
      FK (user_account_id) → USER_ACCOUNT(user_account_id);
CREATE UNIQUE INDEX uq_citizen_user_account
  ON CITIZEN(user_account_id) WHERE user_account_id IS NOT NULL AND deleted_at IS NULL;
```

### 3.3 `EMPLOYEE ↔ DRIVER` (EER disjoint specialization, total-on-subtype)

`DRIVER` is a subtype of `EMPLOYEE` with disjoint specialization and partial participation (not every employee is a driver). Lecture 5 (and EER guidance) says use the **shared-PK** mapping: subtype table has PK = PK of supertype, which is also FK to supertype.

```sql
DRIVER(employee_id, license_number,
       license_class, license_expiry_date,
       is_hazmat_certified, medical_cert_expiry_date)
  PK: {employee_id}
  AK: {license_number}
  FK: employee_id → EMPLOYEE(employee_id)  ON DELETE CASCADE
```

### 3.4 `EMPLOYEE ↔ FACILITY_INSPECTOR` (same pattern)

```sql
FACILITY_INSPECTOR(employee_id, certification_code, cert_expiry_date)
  PK: {employee_id}
  FK: employee_id → EMPLOYEE(employee_id)  ON DELETE CASCADE
  (FK center_id added in Step 4 — NOT NULL)
```

**EER justification** (anticipating the professor's grilling): the alternative — one big `EMPLOYEE` table with nullable license and cert columns — creates 85–95% NULLs for non-drivers / non-inspectors. The shared-PK split is the Elmasri-recommended mapping for disjoint, partial specialization.

---

## STEP 4 — Binary 1:N relationships → 31 FK placements

For each 1:N relationship, the FK goes on the **N side**, referencing the 1 side's PK. Relationship attributes (if any) also live on the N side's relation. We group them by the "1" side for readability.

### 4.1 From `ZONE` (1) to many

```sql
ALTER TABLE SMART_BIN         ADD zone_id         FK → ZONE(zone_id)  NOT NULL;
ALTER TABLE COLLECTION_ROUTE  ADD zone_id         FK → ZONE(zone_id)  NOT NULL;
ALTER TABLE RECYCLING_CENTER  ADD zone_id         FK → ZONE(zone_id)  NOT NULL;
ALTER TABLE CITIZEN           ADD zone_id         FK → ZONE(zone_id)  NOT NULL;
ALTER TABLE SERVICE_REQUEST   ADD zone_id         FK → ZONE(zone_id)  NOT NULL;
```

### 4.2 From `WASTE_CODE` (1) to many

```sql
ALTER TABLE WASTE_STREAM      ADD waste_code_id   FK → WASTE_CODE(waste_code_id)  NOT NULL;
```

### 4.3 From `WASTE_STREAM` (1) to many

```sql
ALTER TABLE SMART_BIN         ADD waste_stream_id FK → WASTE_STREAM(waste_stream_id)  NOT NULL;
ALTER TABLE COLLECTION_ROUTE  ADD waste_stream_id FK → WASTE_STREAM(waste_stream_id)  NOT NULL;
```

### 4.4 From `SMART_BIN` (1) to many

```sql
ALTER TABLE SERVICE_REQUEST   ADD bin_id          FK → SMART_BIN(bin_id)  NULL  ON DELETE SET NULL;   -- not every request is about a bin
```

### 4.5 From `ROLE` (1) to many

```sql
ALTER TABLE USER_ACCOUNT      ADD role_id         FK → ROLE(role_id)  NOT NULL;
```

### 4.6 From `TRUCK` (1) to many

```sql
ALTER TABLE COLLECTION_TRIP          ADD truck_id   FK → TRUCK(truck_id)  NOT NULL;
ALTER TABLE FUEL_LOG                 ADD truck_id   FK → TRUCK(truck_id)  NOT NULL;
ALTER TABLE VEHICLE_MAINTENANCE_ORDER ADD truck_id  FK → TRUCK(truck_id)  NOT NULL;
```

### 4.7 From `EMPLOYEE` (1) to many — role-specialized FKs

```sql
ALTER TABLE COLLECTION_TRIP           ADD driver_id              FK → DRIVER(employee_id)              NOT NULL;
ALTER TABLE FUEL_LOG                  ADD driver_id              FK → DRIVER(employee_id)              NOT NULL;
ALTER TABLE INTAKE_LOAD               ADD inspector_id           FK → FACILITY_INSPECTOR(employee_id)  NOT NULL;
ALTER TABLE PROCESSING_BATCH          ADD inspector_id           FK → FACILITY_INSPECTOR(employee_id)  NOT NULL;
ALTER TABLE VEHICLE_MAINTENANCE_ORDER ADD mechanic_id            FK → EMPLOYEE(employee_id)            NULL;
ALTER TABLE SERVICE_REQUEST           ADD assigned_employee_id   FK → EMPLOYEE(employee_id)            NULL;
```

> **Why the first four point at the subtype, not the supertype.** A role must be enforced: only a `DRIVER` may drive a trip, only a `FACILITY_INSPECTOR` may sign off an intake load. Referencing `EMPLOYEE(employee_id)` would let any employee be booked as the driver, recoverable only by a trigger. Referencing `DRIVER(employee_id)` makes the rule **declarative** — the row simply cannot exist unless that employee is subtyped as a driver — and costs nothing, because `DRIVER.employee_id` is both the subtype PK and an FK onto `EMPLOYEE`, so referential integrity to the supertype still holds transitively. It also matches the reference's report `RPT-07`, which joins the `driver` subtype directly.
>
> `mechanic_id` and `assigned_employee_id` stay on `EMPLOYEE` deliberately: there is no `mechanic` subtype (mechanics carry no role-specific attributes, so `role_discriminator` is sufficient — `SRS.md` §5 BR-01 forbids splitting a 1:1 table without a genuine subtype; enforcing `role_discriminator = 'MECHANIC'` requires a trigger or service-layer check, since SQL Server `CHECK` constraints cannot query another table), and a service request may be assigned to any employee.

### 4.8 From `FACILITY_INSPECTOR` (via `RECYCLING_CENTER`) assignment

```sql
ALTER TABLE FACILITY_INSPECTOR ADD center_id FK → RECYCLING_CENTER(center_id)  NOT NULL;   -- SRS FR-07: an inspector is certified FOR a center
```

### 4.9 From `COLLECTION_ROUTE` (1) to many

```sql
ALTER TABLE COLLECTION_SCHEDULE ADD route_id FK → COLLECTION_ROUTE(route_id)  NOT NULL;
ALTER TABLE COLLECTION_TRIP     ADD route_id FK → COLLECTION_ROUTE(route_id)  NOT NULL;
```

### 4.10 From `COLLECTION_SCHEDULE` (1) to many (nullable — ad-hoc trips)

```sql
ALTER TABLE COLLECTION_TRIP     ADD schedule_id FK → COLLECTION_SCHEDULE(schedule_id)  NULL;
```

### 4.11 From `COLLECTION_TRIP` (1) to many

```sql
ALTER TABLE INTAKE_LOAD         ADD trip_id FK → COLLECTION_TRIP(trip_id)  NOT NULL;   -- SRS FR-15: a ticket is raised for an ARRIVING TRIP; the zone KPIs in SRS 6.1 resolve waste through trip -> route -> zone, which breaks on NULL
```

### 4.12 From `RECYCLING_CENTER` (1) to many

```sql
ALTER TABLE INTAKE_LOAD         ADD center_id FK → RECYCLING_CENTER(center_id)  NOT NULL;
ALTER TABLE PROCESSING_BATCH    ADD center_id FK → RECYCLING_CENTER(center_id)  NOT NULL;
```

### 4.13 From `PROCESSING_BATCH` (1) to many (nullable — intake may be unassigned)

```sql
ALTER TABLE INTAKE_LOAD         ADD batch_id FK → PROCESSING_BATCH(batch_id)  NULL;
```

### 4.14 From `CITIZEN` (1) to many

```sql
ALTER TABLE SERVICE_REQUEST     ADD citizen_id FK → CITIZEN(citizen_id)  NOT NULL;   -- sentinel citizen_id = 0 for anonymous/dispatched reports
```

### 4.15 From `SERVICE_REQUEST` (1) to many — **recursive 1:N** (duplicate_of)

```sql
ALTER TABLE SERVICE_REQUEST     ADD duplicate_of_request_id FK → SERVICE_REQUEST(request_id)  NULL;
```

This is a self-referencing 1:N: one "canonical" request can have many duplicates; a duplicate points to its canonical.

### 4.16 From `USER_ACCOUNT` (1) to many

```sql
ALTER TABLE REQUEST_STATUS_HISTORY  ADD actor_user_id    FK → USER_ACCOUNT(user_account_id)  NOT NULL;
ALTER TABLE AUDIT_LOG               ADD user_account_id  FK → USER_ACCOUNT(user_account_id)  NULL;    -- NULL = system action
```

**Count by sub-section:** §4.1 → 5 · §4.2 → 1 · §4.3 → 2 · §4.4 → 1 · §4.5 → 1 · §4.6 → 3 · §4.7 → 6 · §4.8 → 1 · §4.9 → 2 · §4.10 → 1 · §4.11 → 1 · §4.12 → 2 · §4.13 → 1 · §4.14 → 1 · §4.15 → 1 · §4.16 → 2
= **31 FK placements in Step 4** (30 binary 1:N + 1 recursive, §4.15).

These 31 are *not* the whole FK count. Reconciling against `12_entity_catalog_28.md`:

| Step | FK constraints added | Where they live |
| --- | :-: | --- |
| Step 2 (weak entities) | 4 | owner FK inside the composite PK |
| Step 3 (1:1 + EER subtypes) | 4 | `EMPLOYEE`/`CITIZEN`.`user_account_id`, `DRIVER`/`FACILITY_INSPECTOR`.`employee_id` |
| Step 4 (1:N + recursive) | 31 | the list above |
| Step 5 (M:N junctions) | 6 | two per junction × 3 junctions |
| **TOTAL** | **45** | matches the catalog's 45 declared FK columns |

The relationship count is **42**, lower than 45, because each M:N junction realises *one* relationship with *two* FKs.

---

## STEP 5 — Binary M:N relationships → 3 junction relations

For each M:N relationship, create a new relation whose PK is the union of the two participants' PKs, with an FK to each. Relationship attributes live inside this junction.

### 5.1 `TRUCK ⟷ WASTE_STREAM` (which trucks can carry which streams)

```sql
TRUCK_STREAM_COMPATIBILITY(truck_id, waste_stream_id)
  PK: {truck_id, waste_stream_id}
  FK: truck_id        → TRUCK(truck_id)              ON DELETE CASCADE
  FK: waste_stream_id → WASTE_STREAM(waste_stream_id) ON DELETE CASCADE
```

### 5.2 `COLLECTION_ROUTE ⟷ SMART_BIN` (which bins are on which routes, in what order)

```sql
ROUTE_BIN_STOP(route_id, bin_id, stop_sequence, estimated_service_min, arm_side)
  PK: {route_id, bin_id}
  AK: {route_id, stop_sequence}              -- stop order is unique within a route
  FK: route_id → COLLECTION_ROUTE(route_id)  ON DELETE CASCADE
  FK: bin_id   → SMART_BIN(bin_id)           ON DELETE CASCADE
  CHECK: arm_side IN ('L','R')
  TRIGGER: per SRS FR-09 the bin's zone_id AND waste_stream_id must both match the route's
```

### 5.3 `COLLECTION_TRIP ⟷ SMART_BIN` (which bins were picked up on which trip)

```sql
TRIP_BIN_PICKUP(trip_id, bin_id,
                pickup_sequence, picked_at, pre_fill_pct, lifted_weight_kg,
                outcome, exception_reason, proof_photo_url)
  PK: {trip_id, bin_id}
  FK: trip_id → COLLECTION_TRIP(trip_id)   ON DELETE NO ACTION
  FK: bin_id  → SMART_BIN(bin_id)          ON DELETE NO ACTION
  CHECK: outcome IN ('COLLECTED','SKIPPED_LOW_FILL','BLOCKED','NOT_OUT','MISSED')      -- SRS FR-12
  CHECK: outcome NOT IN ('BLOCKED','NOT_OUT','MISSED')
         OR (exception_reason IS NOT NULL AND proof_photo_url IS NOT NULL)             -- SRS FR-12
```

No `picked_by_driver_id`: the crew is already identified by `COLLECTION_TRIP.driver_id`, and a second driver FK here would be a transitive duplicate of it (`trip_id -> driver_id`). Carrying it would re-introduce the 3NF defect that Fix 6 removes from `COLLECTION_TRIP`. Attributes are per the frozen catalog and `SRS.md` FR-12.

---

## STEP 6 — Multivalued attributes → 0 relations

The rule is mandatory and admits no exceptions: *"Multivalued Attributes: require the creation of a separate table to store the multiple values. This table includes a foreign key to the original entity and the multivalued attribute as another column. The primary key is usually a combination of the foreign key and the multivalued attribute."* (Lecture 5, *Mapping Attributes*.)

**This schema declares no multivalued attribute, so Step 6 produces nothing.** That statement is true of the ERD as well as the schema — the Chen ERD draws no double oval anywhere. Three facts that *look* multivalued are each something else:

| Concept | What it actually is |
| --- | --- |
| `citizen.phone` | **Single-valued by design decision.** One contact number per citizen, matching the reference schema (`SRS.md` §8 #19). An earlier draft drew a double oval here while mapping it to one column; that was a contradiction and the oval has been removed. Keeping it multivalued would have obliged a `citizen_phone(citizen_id, phone)` relation — a 29th relation — under the rule quoted above. |
| truck's compatible waste streams | **An M:N relationship**, not an attribute of `TRUCK`: a waste stream is an independent entity with its own key and attributes. → Step 5 (§5.1) |
| route's bin sequence | **An M:N relationship** between two entities, carrying its own attributes (`stop_sequence`, `arm_side`). → Step 5 (§5.2) |

The distinction matters: a multivalued *attribute* has values from a simple domain (phone numbers, skills, colours); when the repeated thing is itself an entity with a key, it is a relationship, and Step 5 applies instead of Step 6.

→ **0 new relations needed in Step 6.**

---

## STEP 7 — N-ary (n ≥ 3) relationships → 0 relations

All our relationships are binary (degree 2). Candidates examined and rejected:

| Candidate | Why not n-ary |
| --- | --- |
| "a driver drives a truck on a trip" | decomposed into 2 binary FKs on `COLLECTION_TRIP` (`truck_id`, `driver_id`) — the trip entity reifies the ternary |
| "an inspector inspects an intake load at a center" | decomposed into 2 binary FKs on `INTAKE_LOAD` (`inspector_id`, `center_id`) — the intake_load reifies it |
| "a trip picks up a bin at a time with a weight" | reified as `TRIP_BIN_PICKUP` (binary M:N with attributes) |

→ **0 new relations needed in Step 7.**

---

## 8. Final relational schema — 28 relations

| # | Relation | PK | Produced by |
| --- | --- | --- | --- |
| 1 | ROLE | role_id | Step 1 (strong) |
| 2 | USER_ACCOUNT | user_account_id | Step 1 |
| 3 | EMPLOYEE | employee_id | Step 1 |
| 4 | DRIVER | employee_id | Step 3 (EER subtype, shared PK) |
| 5 | FACILITY_INSPECTOR | employee_id | Step 3 (EER subtype, shared PK) |
| 6 | CITIZEN | citizen_id | Step 1 |
| 7 | WASTE_CODE | waste_code_id | Step 1 |
| 8 | ZONE | zone_id | Step 1 |
| 9 | WASTE_STREAM | waste_stream_id | Step 1 |
| 10 | SMART_BIN | bin_id | Step 1 |
| 11 | BIN_SENSOR_READING | (bin_id, reading_at) | Step 2 (weak) |
| 12 | TRUCK | truck_id | Step 1 |
| 13 | TRUCK_STREAM_COMPATIBILITY | (truck_id, waste_stream_id) | Step 5 (M:N) |
| 14 | RECYCLING_CENTER | center_id | Step 1 |
| 15 | COLLECTION_ROUTE | route_id | Step 1 |
| 16 | ROUTE_BIN_STOP | (route_id, bin_id) | Step 5 (M:N, with attributes) |
| 17 | COLLECTION_SCHEDULE | schedule_id | Step 1 |
| 18 | COLLECTION_TRIP | trip_id | Step 1 |
| 19 | TRIP_BIN_PICKUP | (trip_id, bin_id) | Step 5 (M:N, with attributes) |
| 20 | INTAKE_LOAD | intake_load_id | Step 1 |
| 21 | PROCESSING_BATCH | batch_id | Step 1 |
| 22 | PROCESSED_MATERIAL_OUTPUT | (batch_id, output_line_no) | Step 2 (weak) |
| 23 | FUEL_LOG | fuel_log_id | Step 1 |
| 24 | VEHICLE_MAINTENANCE_ORDER | maintenance_order_id | Step 1 |
| 25 | SERVICE_REQUEST | request_id | Step 1 |
| 26 | REQUEST_STATUS_HISTORY | (request_id, history_seq_no) | Step 2 (weak) |
| 27 | OTP_VERIFICATION | (user_account_id, otp_seq_no) | Step 2 (weak) |
| 28 | AUDIT_LOG | audit_log_id | Step 1 |

**Breakdown by source step:**

| Step | New relations | FK constraints added |
| --- | :-: | :-: |
| 1 — strong entities | 19 | 0 |
| 2 — weak entities | 4 | 4 (owner FK, inside the composite PK) |
| 3 — 1:1 and EER subtypes | 2 (DRIVER, FACILITY_INSPECTOR) | 4 |
| 4 — 1:N and recursive | 0 | 31 |
| 5 — M:N | 3 | 6 |
| 6 — multivalued attributes | 0 | 0 |
| 7 — n-ary relationships | 0 | 0 |
| **TOTAL** | **28** | **45** |

**28 relations** = 19 + 4 + 2 + 3, matching `12_entity_catalog_28.md` and the AFTER Chen ERD (which shows 25 boxes + 3 M:N diamonds — the diamonds become relations 13, 16 and 19 above at Step 5).

---

## 9. Integrity constraints summary

### 9.1 Entity integrity

Every relation has a declared PK (NOT NULL, UNIQUE). Surrogate PKs use `INT IDENTITY(1,1)` (`BIGINT IDENTITY(1,1)` on `AUDIT_LOG`); composite PKs on weak and junction relations are enforced by the PK constraint itself.

### 9.2 Referential integrity (45 FKs)

| Delete rule | Count | When used | Rationale |
| --- | :-: | --- | --- |
| `CASCADE` | 7 | `otp_verification` (1), EER subtypes `driver`/`facility_inspector` (2), config junctions `truck_stream_compatibility`/`route_bin_stop` (4) | ephemeral security challenges (5-min TTL), subtype identity, and configuration pairs; no multiple-cascade-path conflicts |
| `NO ACTION` (explicit) | 5 | `bin_sensor_reading`, `processed_material_output`, `request_status_history`, `trip_bin_pickup` (both FKs) | master tables use soft deletes (`deleted_at`), logs are immutable (`SRS.md` §5 BR-07), and `NO ACTION` prevents accidental history wipeout |
| `SET NULL` | 1 | `service_request.bin_id` | allow bin removal while preserving citizen complaint history |
| `NO ACTION` (default) | 32 | ordinary parent-child FKs | prevent accidental deletion of referenced master data |

### 9.3 Domain constraints (enforced by CHECK)

A few explicit checks required by the business rules:
- `smart_bin.alert_threshold_pct BETWEEN 0 AND 100` (DEFAULT 80, per SRS FR-02)
- `smart_bin.empty_depth_cm > full_depth_cm >= 3.0` (SRS FR-02 calibration rule)
- `intake_load.gross_weight_kg > tare_weight_kg >= 0` (SRS FR-15)
- `trip_bin_pickup.outcome IN ('COLLECTED','SKIPPED_LOW_FILL','BLOCKED','NOT_OUT','MISSED')` (SRS FR-12)
- `recycling_center.center_type IN ('MRF_CLEAN','MRF_SINGLE_STREAM','COMPOST','TRANSFER')` (SRS FR-14)
- `processed_material_output.disposition_type IN ('RECYCLED_SALE','COMPOSTING','LANDFILL_RESIDUE')` (SRS FR-17)
- `intake_load.contamination_pct BETWEEN 0 AND 100`
- `service_request.priority IN ('P1_URGENT','P2_HIGH','P3_STANDARD','P4_LOW')` — the four SLA lanes of `SRS.md` FR-18 (4 h / 24 h / 48 h / 120 h)
- `service_request.csat_score BETWEEN 1 AND 5` (nullable)
- `fuel_log.liters_dispensed > 0 AND unit_price_egp > 0`
- `collection_trip.completed_at >= started_at` (when both not null)

### 9.4 Derived attribute integrity

Five columns are `PERSISTED` computed columns (see normalization proof §5). Because SQL Server forbids a computed column from referencing another computed column (`SRS.md` §5 BR-05), every expression references base columns directly:
- `intake_load.net_weight_kg = gross_weight_kg - tare_weight_kg`
- `intake_load.accepted_weight_kg = gross_weight_kg - tare_weight_kg - rejected_weight_kg`
- `fuel_log.total_cost_egp = CAST(liters_dispensed * unit_price_egp AS DECIMAL(12,2))`
- `service_request.sla_due_at = DATEADD(hour, CASE priority WHEN 'P1_URGENT' THEN 4 WHEN 'P2_HIGH' THEN 24 WHEN 'P3_STANDARD' THEN 48 ELSE 120 END, submitted_at)`
- `service_request.is_sla_met = CAST(CASE WHEN resolved_at IS NULL THEN NULL WHEN resolved_at <= <same sla_due_at expression inlined> THEN 1 ELSE 0 END AS BIT)` (returns `NULL` while open)

These cannot be independently written; the DBMS guarantees the FD, satisfying 3NF in practice.

---

## 10. Conclusion

The ERD (`../erd/svg/01`–`08`, printable copies in `../erd/pdf/`) maps cleanly to exactly **28 relations** via the 7-step Lecture-5 algorithm. All relations are in 3NF (with 3 documented `PERSISTED` computed-column exceptions proven in `10_normalization_proof_28.md`). The mapping preserves every ER-level constraint: cardinalities become FK placement choices, total participations become `NOT NULL` on FKs, weak entities become composite PKs with `CASCADE` delete, M:N relationships become junction tables, and EER disjoint specialization becomes shared-PK subtype tables.

The final schema is ready for DDL generation (SQL Server T-SQL) by the implementation team.
