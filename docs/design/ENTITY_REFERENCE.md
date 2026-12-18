# Entity Reference — why every entity, attribute, relationship and foreign key is what it is

**Companion to `DESIGN_RATIONALE.md`.** That document explains the *method* and the contested design decisions. This one goes item by item: all **28 entities**, all **42 relationships** and all **45 foreign keys**.

Structure (columns, keys, nullability, cardinality, participation) is generated from `12_entity_catalog_28.md`, so it cannot drift from the data dictionary. The reasoning is written by hand. `tools/diagram-build/generators/rationalegen.py` fails the build if any entity, relationship or non-key column lacks an explanation.

**How participation is read throughout:** a relationship is **total** on the child side exactly when its foreign key is `NOT NULL`, and **partial** when the FK is nullable. On the parent side it is partial unless every parent must have at least one child — true once in this schema (R36). So each 'why is this line double?' question resolves to a `NOT NULL`, not an opinion.

---

## Contents

**M1 — Geography & Smart Bins:** [1. `waste_code`](#1-waste_code) · [2. `zone`](#2-zone) · [3. `waste_stream`](#3-waste_stream) · [4. `smart_bin`](#4-smart_bin) · [5. `bin_sensor_reading`](#5-bin_sensor_reading)

**M2 — Fleet & Workforce:** [6. `truck`](#6-truck) · [7. `truck_stream_compatibility`](#7-truck_stream_compatibility) · [8. `employee`](#8-employee) · [9. `driver`](#9-driver) · [10. `facility_inspector`](#10-facility_inspector) · [11. `fuel_log`](#11-fuel_log) · [12. `vehicle_maintenance_order`](#12-vehicle_maintenance_order)

**M3 — Scheduling, Routes & Collection:** [13. `collection_route`](#13-collection_route) · [14. `route_bin_stop`](#14-route_bin_stop) · [15. `collection_schedule`](#15-collection_schedule) · [16. `collection_trip`](#16-collection_trip) · [17. `trip_bin_pickup`](#17-trip_bin_pickup)

**M4 — Recycling Operations:** [18. `recycling_center`](#18-recycling_center) · [19. `intake_load`](#19-intake_load) · [20. `processing_batch`](#20-processing_batch) · [21. `processed_material_output`](#21-processed_material_output)

**M5 — Citizens & Service Requests:** [22. `citizen`](#22-citizen) · [23. `service_request`](#23-service_request) · [24. `request_status_history`](#24-request_status_history)

**M6 — Auth, OTP, Audit & Security:** [25. `role`](#25-role) · [26. `user_account`](#26-user_account) · [27. `otp_verification`](#27-otp_verification) · [28. `audit_log`](#28-audit_log)

---

## 1. `waste_code`

*strong entity* · module M1 · Regulatory classification catalogue — the official List-of-Waste code for a stream.

**Requirement it serves.** FR-01 and FR-08. Hazardous handling (`is_hazmat_required`, `is_hazmat_certified`, truck type `ENCLOSED_HAZMAT`) needs a legally-defined code to key off, not a free-text label.

**Why it is its own entity.** Separate from `waste_stream` because the two change for different reasons and at different rates. `waste_stream` is *our* operational category (what goes in which bin); `waste_code` is *external* regulation we do not control. Folding the code into `waste_stream` would mean re-editing operational rows whenever the EU list is amended, and would block one stream mapping to a code shared with others.

**Key choice.** Surrogate `waste_code_id` because the external `code` is a string we do not own and could in principle be re-issued. `code` is an alternate key — it is genuinely unique and is what a regulator would quote.

### Attributes

**Identity** — `code` *(AK)*

The six-digit List-of-Waste code, e.g. `20 01 01`. Hazardous entries carry a trailing asterisk.

**Classification** — `description`, `is_hazardous`

`description` is the official wording. `is_hazardous` mirrors the asterisk — stored rather than parsed out of `code` at query time because every hazmat check reads it.

### Relationships

**R1 · waste_code `classifies` waste_stream** — 1:N · participation partial / total

A stream must be legally classified before it can be collected, so every stream carries exactly one code; one code covers many streams (several of our operational categories map to the same EU entry).

---

## 2. `zone`

*strong entity* · module M1 · Municipal service district — the geographic unit everything else is reported by.

**Requirement it serves.** Spec #6: *"schedules waste collection by zone"* and *"zone-wise waste statistics"*. FR-01.

**Why it is its own entity.** A first-class entity, not a string on `citizen` and `smart_bin`, because the per-capita KPI divides collected weight by `population`. A denormalized zone name would have no population to divide by, and renaming a district would need a sweep across every table that mentions it.

**Key choice.** Surrogate `zone_id`; `code` (e.g. `ALX-DWN`) is the alternate key because operations staff quote it.

### Attributes

**Identity** — `code` *(AK)*, `name`, `district`

`district` is held here and nowhere else. An earlier design also put `district` on `citizen`, which made zone the second source of truth for it and allowed the two to disagree.

**Reporting denominators** — `area_km2` *(null)*, `population` *(null)*

Both nullable: a newly created zone may not have census figures yet, and the KPIs guard with `NULLIF(...,0)` anyway. `population` is what makes the per-capita KPI in SRS §6.1 computable.

### Relationships

**R2 · zone `houses` citizen** — 1:N · participation partial / total

Service is organised by zone, so every citizen belongs to one. A zone has many residents.

**R3 · zone `contains` smart_bin** — 1:N · participation partial / total

A bin stands in exactly one place, so one zone; a zone holds many bins.

**R4 · zone `served_by` collection_route** — 1:N · participation partial / total

BR-03 locks a route to a single zone — crossing zones would break zone-wise reporting. A zone needs several routes, one per waste stream.

**R5 · zone `sites` recycling_center** — 1:N · participation partial / total

A centre has one physical location. A zone may host several centres, or none.

**R32 · zone `scopes` service_request** — 1:N · participation partial / total

A request is scoped to one zone for routing and reporting. Stored rather than derived through `citizen.zone_id` because a resident can report a problem outside their own zone — the complaint belongs where the bin is, not where the complainant lives. That is why this is **not** a transitive dependency.

---

## 3. `waste_stream`

*strong entity* · module M1 · Operational waste category — general, recyclable, organic, bulky, hazardous.

**Requirement it serves.** FR-01. Also BR-03: a route is locked to one stream, which is what lets `intake_load` omit its own stream column.

**Why it is its own entity.** Separate from `waste_code` (see above) and from `smart_bin` because a stream is referenced by bins, routes and truck compatibility alike. Its properties — bulk density, whether it is divertible, whether it needs hazmat handling — are facts about the material, not about any one bin.

**Key choice.** Surrogate; `code` (`GEN`, `REC`, `ORG`, `BULKY`, `HAZ`) is the alternate key.

### Attributes

**Identity** — `code` *(AK)*, `name`

The five categories named in FR-01.

**Physical property** — `bulk_density_kg_m3` *(null)*

Converts bin volume to an expected weight. Nullable because it is not known for every stream.

**Operational flags** — `is_divertible`, `is_hazmat_required`

`is_divertible` drives the diversion-rate KPI — it marks whether this stream counts toward landfill diversion. `is_hazmat_required` drives driver eligibility in FR-08 and truck selection.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `waste_code_id` | `waste_code` | NOT NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R1 · waste_code `classifies` waste_stream** — 1:N · participation partial / total

A stream must be legally classified before it can be collected, so every stream carries exactly one code; one code covers many streams (several of our operational categories map to the same EU entry).

**R6 · waste_stream `flows_into` smart_bin** — 1:N · participation partial / total

FR-02: a bin accepts exactly one stream — that is what makes contamination meaningful. A stream flows into many bins.

**R7 · waste_stream `routed_by` collection_route** — 1:N · participation partial / total

BR-03 again: one route, one stream. This is what lets `intake_load` omit a stream column without losing the information.

**R9 · truck `compatible_with` waste_stream** — M:N · participation partial / partial

M:N by nature — a truck handles several streams, a stream is handled by several trucks. Partial on both sides: a new truck may have no compatibilities recorded, and a stream may have no fleet yet.

---

## 4. `smart_bin`

*strong entity* · module M1 · A physical container in the street, with the sensor calibration needed to turn a distance reading into a fill percentage.

**Requirement it serves.** Spec #6 *"tracks bin fill levels"*; FR-02, FR-03, FR-04.

**Why it is its own entity.** The central physical asset. Its two FKs fix what it is (`waste_stream_id`) and where it is (`zone_id`) — both NOT NULL, because a bin with no stream could not be routed and a bin with no zone could not be reported on.

**Key choice.** Surrogate `bin_id`; `bin_code` (e.g. `BIN-DWN-0001`) is the alternate key — it is what is stencilled on the bin and what a field crew reads out.

### Attributes

**Identity** — `bin_code` *(AK)*

Human-readable asset tag.

**Location** — `location_lat`, `location_lng`

`DECIMAL(9,6)` — 6 decimal places is ~11 cm, the GIS standard. Needed for route ordering and for dispatching against a citizen complaint. No unique index on coordinates (co-located bins of different streams share a station); uniqueness relies on `bin_code`, with a plain non-unique index for map queries.

**Capacity and calibration** — `capacity_liters`, `empty_depth_cm`, `full_depth_cm`

These three are what make an ultrasonic reading meaningful. The sensor measures distance to the waste surface; fill % = (empty − measured) / (empty − full). Without per-bin calibration the same raw reading means different things in different bins. FR-02 requires `empty > full >= 3.0`.

**Alerting** — `alert_threshold_pct`, `status`

`alert_threshold_pct` defaults to 80 per FR-02 but is per-bin, because a bin outside a hospital warrants a lower trigger. `status` is an enum via CHECK rather than a lookup table, per BR-02.

**Snapshot cache** — `current_fill_pct`, `last_reading_at` *(null)*

Denormalized copies of the latest reading, sanctioned by BR-06. **Not** a 3NF violation: their determinant lives in `bin_sensor_reading`, a different relation, so no intra-relation FD exists. Kept because the dispatcher map reads them on every refresh and the alternative is a correlated subquery per bin.

**Lifecycle** — `installed_date` *(null)*

Nullable — bins migrated from the legacy paper register have no known install date.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `zone_id` | `zone` | NOT NULL | NO ACTION (default) | ordinary reference |
| `waste_stream_id` | `waste_stream` | NOT NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R3 · zone `contains` smart_bin** — 1:N · participation partial / total

A bin stands in exactly one place, so one zone; a zone holds many bins.

**R6 · waste_stream `flows_into` smart_bin** — 1:N · participation partial / total

FR-02: a bin accepts exactly one stream — that is what makes contamination meaningful. A stream flows into many bins.

**R8 · smart_bin `reports` bin_sensor_reading** — 1:N identifying (weak) · participation partial / total

Identifying. A reading cannot exist without its bin; a bin emits many readings over its life. Partial on the bin side because a newly installed bin has none yet.

**R17 · collection_route `has_stop` smart_bin** — M:N (with attributes) · participation partial / partial

M:N with attributes. A bin sits on several routes; a route visits many bins; and `stop_sequence`, `estimated_service_min` and `arm_side` belong to the *pairing*, not to either entity.

**R23 · collection_trip `picks_up` smart_bin** — M:N (with attributes) · participation partial / partial

M:N with attributes — the richest relationship in the schema. A trip visits many bins; a bin is visited on many trips; and the outcome, time, weight and evidence belong to the pairing.

**R33 · smart_bin `target_of` service_request** — 1:N · participation partial / partial

Partial — `bin_id` is nullable because not every complaint concerns a specific bin (illegal dumping, a missed street). `ON DELETE SET NULL`: a bin can be retired while its complaint history must survive.

---

## 5. `bin_sensor_reading`

*weak entity* · module M1 · Append-only telemetry: one row per sensor transmission.

**Requirement it serves.** FR-03 and FR-04.

**Why it is its own entity.** **Weak entity.** A reading has no identity of its own — a timestamp identifies a reading only *for a given bin*. Extracting it is normalization Fix 1: the denormalized design held a `readings_json` blob on `smart_bin`, which is a 1NF break and makes 'all bins over 80% last Tuesday' unanswerable in SQL.

**Key choice.** Composite `{bin_id, reading_at}`. `reading_at` is the **partial key** (dashed underline; printed with an asterisk because Graphviz cannot draw a dashed underline). `bin_id` is both PK component and the identifying FK (`ON DELETE NO ACTION` per BR-07).

### Attributes

**Raw measurement** — `measured_distance_cm`, `fill_pct`

Both stored. `fill_pct` is *not* redundant with `measured_distance_cm`: deriving it needs the bin's calibration columns, which live in another relation, so there is no FD inside this table. Storing the clamped result also preserves what the device actually reported if a bin is later recalibrated.

**Device health** — `temperature_c` *(null)*, `battery_pct` *(null)*, `is_tilted`, `rssi_dbm` *(null)*

These drive FR-04's automatic `MAINTENANCE` flag: temperature >= 60 °C suggests a fire, battery < 15% predicts an outage, tilt means the bin has been knocked over. All nullable except tilt because older sensor models do not report them.

**Ingest audit** — `received_at`

Distinct from `reading_at`. A sensor buffers when the network is down, so a reading taken at 06:00 may arrive at 14:00; the gap is how FR-04's offline check is computed.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `bin_id` | `smart_bin` | NOT NULL | NO ACTION | identifying — part of the composite PK |

### Relationships

**R8 · smart_bin `reports` bin_sensor_reading** — 1:N identifying (weak) · participation partial / total

Identifying. A reading cannot exist without its bin; a bin emits many readings over its life. Partial on the bin side because a newly installed bin has none yet.

---

## 6. `truck`

*strong entity* · module M2 · Collection vehicle asset.

**Requirement it serves.** Spec #6 *"optimizes collection routes for trucks and drivers"*; FR-05, FR-06.

**Why it is its own entity.** Separate from `collection_trip` because a truck outlives any trip and carries capability facts — payload, body type, compaction — that constrain which trips it may take.

**Key choice.** Surrogate `truck_id`; `plate_number` is the alternate key. **`vin` is not a candidate key**: it is nullable (older vehicles predate VIN recording) and a candidate key cannot contain NULL (Lecture 4). It carries a filtered unique index only.

### Attributes

**Identity** — `plate_number` *(AK)*, `vin` *(unique, nullable)*

Plate is operational; VIN is the manufacturer identifier.

**Capability** — `truck_type`, `max_payload_kg`, `compaction_ratio` *(null)*, `has_sealed_body`

These decide eligibility. `max_payload_kg` is the denominator of the payload-utilisation KPI. `has_sealed_body` gates hazardous streams. `compaction_ratio` is nullable and is *not* derivable from `truck_type` — two compactors of the same type can have different compactors fitted, which is why it is a column and not a lookup on type.

**Weighbridge input** — `tare_weight_kg`, `last_tare_verified_at` *(null)*

`tare_weight_kg` is the empty weight used when a trip is weighed in. It drifts as equipment is added, so `last_tare_verified_at` records when it was last checked — without it, a stale tare silently corrupts every net weight for that truck.

**Lifecycle** — `status`

Enum via CHECK (BR-02). FR-06 blocks the transition to `MAINTENANCE` or `RETIRED` while an `IN_PROGRESS` trip references the truck.

### Relationships

**R9 · truck `compatible_with` waste_stream** — M:N · participation partial / partial

M:N by nature — a truck handles several streams, a stream is handled by several trucks. Partial on both sides: a new truck may have no compatibilities recorded, and a stream may have no fleet yet.

**R13 · truck `fueled_by` fuel_log** — 1:N · participation partial / total

Every fuel transaction is for one truck. Partial on the truck side — a newly acquired truck has not refuelled yet.

**R15 · truck `serviced_by` vehicle_maintenance_order** — 1:N · participation partial / total

Every work order is against one truck. Partial on the truck side — a well-maintained truck may have no orders.

**R21 · truck `assigned_to` collection_trip** — 1:N · participation partial / total

A trip uses one truck. Total on the trip side: dispatching without a vehicle is meaningless.

---

## 7. `truck_stream_compatibility`

*associative (M:N junction)* · module M2 · Which trucks may carry which waste streams.

**Requirement it serves.** FR-05.

**Why it is its own entity.** **Associative entity from an M:N relationship.** One truck handles several streams and one stream is handled by many trucks, so neither side can hold the other's key. This is normalization Fix 2: the denormalized design held `allowed_stream_codes = "GEN,REC,ORG"` as a CSV string on `truck`, a 1NF break that makes 'which trucks can take organics' a string search.

**Key choice.** Composite `{truck_id, waste_stream_id}` — the union of both participants' keys, per Lecture 5 Step 5.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `truck_id` | `truck` | NOT NULL | CASCADE | identifying — part of the composite PK |
| `waste_stream_id` | `waste_stream` | NOT NULL | CASCADE | identifying — part of the composite PK |

### The relationship this table realises

**R9 · truck `compatible_with` waste_stream** — M:N

M:N by nature — a truck handles several streams, a stream is handled by several trucks. Partial on both sides: a new truck may have no compatibilities recorded, and a stream may have no fleet yet.

This table does not appear on the ERD as a box. At the conceptual level it **is** the diamond above; Lecture-5 Step 5 turns that diamond into this relation, with PK `{truck_id, waste_stream_id}` — the union of both participants' keys — and the relationship's own attributes carried here.

---

## 8. `employee`

*strong entity* · module M2 · Supertype for all municipal staff.

**Requirement it serves.** FR-07.

**Why it is its own entity.** One table for the facts every employee has, with role-specific facts pushed into subtypes. Keeping driver and inspector columns here would leave ~85% and ~95% of rows NULL respectively.

**Key choice.** Surrogate `employee_id`. Alternate key: `employee_code` (HR payroll). `national_id` is intentionally omitted for PII minimization (`SRS.md` §5 BR-08). `email` is unique but **nullable**, so it is a filtered unique constraint, not a candidate key.

### Attributes

**Identity** — `employee_code` *(AK)*

HR payroll identifier (`UNIQUE` among active rows). `national_id` is omitted because no FR/RPT requires it and splitting it into a 1:1 PII table in the same database would break BR-01.

**Name** — `first_name`, `last_name`

The composite attribute `full_name` is shown decomposed in the ERD and flattened to two atomic columns in the schema, per Lecture 5's composite-attribute rule.

**Contact** — `phone` *(null)*, `email` *(unique, nullable)*

Both nullable — field staff may have neither on file.

**Employment** — `role_discriminator`, `hire_date`, `salary_egp` *(null)*

`role_discriminator` names which subtype (if any) applies and covers roles that need no subtype — `DISPATCHER`, `MECHANIC`, `ADMIN` — because those carry no role-specific attributes and BR-01 forbids a 1:1 split without one.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `user_account_id` | `user_account` | NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R10 · employee `ISA` driver** — EER disjoint specialization · participation partial / total

Disjoint specialization. Partial on the employee side (most employees are not drivers), total on the driver side (every driver is an employee).

**R11 · employee `ISA` facility_inspector** — EER disjoint specialization · participation partial / total

Same pattern as R10 for inspectors.

**R16 · employee `performs` vehicle_maintenance_order** — 1:N · participation partial / partial

Partial on **both** sides: a work order is raised before a mechanic is assigned, so `mechanic_id` is nullable. Targets `employee` rather than a subtype because there is no `mechanic` subtype — mechanics carry no role-specific attributes, and BR-01 forbids a 1:1 split without them.

**R34 · employee `assigned` service_request** — 1:N · participation partial / partial

Partial — a request is unassigned when first filed. Targets `employee`, not a subtype, because any employee may be assigned.

**R40 · employee `has_login` user_account** — 1:1 · participation partial / partial

1:1, optional on both sides. An employee may have no portal login; an account exists before it is attached. A UNIQUE constraint on the FK is what makes it 1:1 rather than 1:N.

---

## 9. `driver`

*EER disjoint subtype* · module M2 · Disjoint subtype of `employee` holding licensing and certification.

**Requirement it serves.** FR-07, FR-08.

**Why it is its own entity.** Five columns that are meaningless for a non-driver. Flattening them into `employee` means ~85% NULLs, which breaks Codd's rule on consistent interpretation of NULL. BR-01 permits a 1:1 split precisely for a genuine subtype. This is normalization Fix 9.

**Key choice.** `employee_id` is **both** the PK and an FK to `employee` — the shared-PK mapping (Elmasri Ch. 9.2 Option 8A). `ON DELETE CASCADE`: a driver record cannot outlive the employee. `license_number` is an alternate key.

### Attributes

**Licence** — `license_number` *(AK)*, `license_class`, `license_expiry_date`

`license_class` is `PROF_1/2/3`, the Egyptian professional classes — verified: a driver holds 3rd class for three years, then 2nd, then 1st, and 1st covers all vehicle types. `license_expiry_date` is what FR-08 checks before dispatch. Note `license_class` does **not** determine `license_expiry_date` — two PROF_2 drivers expire on different dates — so there is no transitive dependency here.

**Endorsements** — `is_hazmat_certified`, `medical_cert_expiry_date` *(null)*

`is_hazmat_certified` is a separate endorsement in Egyptian regulation, independent of class, so it is its own column rather than inferred from `license_class`. FR-08 blocks assigning a driver without it to a route whose stream has `is_hazmat_required = 1`.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `employee_id` | `employee` | NOT NULL | CASCADE | identifying — part of the composite PK |

### Relationships

**R10 · employee `ISA` driver** — EER disjoint specialization · participation partial / total

Disjoint specialization. Partial on the employee side (most employees are not drivers), total on the driver side (every driver is an employee).

**R14 · driver `refuels` fuel_log** — 1:N · participation partial / total

Someone must be accountable for each fill, and FR-07 makes that a driver. The FK targets the `driver` **subtype**, not `employee`, so the role is enforced declaratively.

**R22 · driver `drives` collection_trip** — 1:N · participation partial / total

A trip has one driver. Targets the `driver` subtype so only a licensed driver can be booked.

---

## 10. `facility_inspector`

*EER disjoint subtype* · module M2 · Disjoint subtype of `employee`, certified to sign off intake and batches at one centre.

**Requirement it serves.** FR-07, FR-15, FR-16.

**Why it is its own entity.** Same reasoning as `driver` — ~95% NULLs if flattened. Also gives the role a place to hang its centre assignment, which an undifferentiated `employee` could not carry meaningfully.

**Key choice.** Shared PK `employee_id`, FK to `employee`, `ON DELETE CASCADE`.

### Attributes

**Certification** — `certification_code`, `cert_expiry_date`

Both NOT NULL — an inspector without a current certificate is not an inspector.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `employee_id` | `employee` | NOT NULL | CASCADE | identifying — part of the composite PK |
| `center_id` | `recycling_center` | NOT NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R11 · employee `ISA` facility_inspector** — EER disjoint specialization · participation partial / total

Same pattern as R10 for inspectors.

**R12 · recycling_center `staffed_by` facility_inspector** — 1:N · participation partial / total

FR-07 certifies an inspector *for* a centre, so the FK is NOT NULL and the inspector side is total. A centre has several inspectors.

**R26 · facility_inspector `inspects` intake_load** — 1:N · participation partial / total

FR-15 requires an inspector's decision on every load, so NOT NULL. Targets the `facility_inspector` subtype.

**R28 · facility_inspector `supervises` processing_batch** — 1:N · participation partial / total

FR-16 makes an inspector accountable for each batch. Subtype-targeted, as R26.

---

## 11. `fuel_log`

*strong entity* · module M2 · One row per refuelling transaction.

**Requirement it serves.** Spec #6's *"collection efficiency"* reporting. Fuel per tonne and per km is the standard efficiency denominator.

**Why it is its own entity.** An addition beyond the reference's 25. Separate from `collection_trip` because refuelling does not align with trips — a truck may fill once for three trips, or mid-trip.

**Key choice.** Surrogate. No natural key: the same truck can refuel twice in a day, and `fuel_card_ref` is nullable (cash purchases exist).

### Attributes

**Transaction** — `fueled_at`, `odometer_km`, `liters_dispensed`, `unit_price_egp`, `fuel_card_ref` *(null)*

`odometer_km` is what makes consumption computable across consecutive fills. `unit_price_egp` is `DECIMAL(8,3)` because pump pricing carries three decimals.

**Derived total** — `total_cost_egp` *(derived)*

**A documented 3NF departure.** `{liters_dispensed, unit_price_egp} → total_cost_egp` is a nonprime→nonprime FD. Kept as a `PERSISTED` computed column so it cannot be written independently (error 271), which removes the update anomaly 3NF guards against. See `DESIGN_RATIONALE.md` §6.4.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `truck_id` | `truck` | NOT NULL | NO ACTION (default) | ordinary reference |
| `driver_id` | `driver` | NOT NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R13 · truck `fueled_by` fuel_log** — 1:N · participation partial / total

Every fuel transaction is for one truck. Partial on the truck side — a newly acquired truck has not refuelled yet.

**R14 · driver `refuels` fuel_log** — 1:N · participation partial / total

Someone must be accountable for each fill, and FR-07 makes that a driver. The FK targets the `driver` **subtype**, not `employee`, so the role is enforced declaratively.

---

## 12. `vehicle_maintenance_order`

*strong entity* · module M2 · Workshop work order — preventive maintenance, repair or inspection.

**Requirement it serves.** FR-06, which blocks a truck entering `MAINTENANCE` mid-trip and therefore presupposes maintenance records exist.

**Why it is its own entity.** An addition beyond the reference's 25. Separate from `truck.status` because status is a single current value while maintenance is a history with cost, duration and cause.

**Key choice.** Surrogate `maintenance_order_id`.

### Attributes

**Classification** — `maintenance_type`, `status`

Both enums via CHECK (BR-02).

**Timeline** — `reported_at`, `started_at` *(null)*, `completed_at` *(null)*

Three timestamps, not one, because downtime is `completed − started` while responsiveness is `started − reported`. `ck_wo_dates` enforces `completed >= started >= reported`.

**Cost** — `labor_cost_egp` *(null)*, `parts_cost_egp` *(null)*

Held separately because they are budgeted separately. A `total_cost` column is deliberately **not** stored — it would be a sixth derived column for no reporting gain.

**Free text** — `notes` *(null)*

Nullable; the only unstructured field in the module.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `truck_id` | `truck` | NOT NULL | NO ACTION (default) | ordinary reference |
| `mechanic_id` | `employee` | NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R15 · truck `serviced_by` vehicle_maintenance_order** — 1:N · participation partial / total

Every work order is against one truck. Partial on the truck side — a well-maintained truck may have no orders.

**R16 · employee `performs` vehicle_maintenance_order** — 1:N · participation partial / partial

Partial on **both** sides: a work order is raised before a mechanic is assigned, so `mechanic_id` is nullable. Targets `employee` rather than a subtype because there is no `mechanic` subtype — mechanics carry no role-specific attributes, and BR-01 forbids a 1:1 split without them.

---

## 13. `collection_route`

*strong entity* · module M3 · A planned route template: one zone, one waste stream, an ordered list of bin stops.

**Requirement it serves.** FR-09.

**Why it is its own entity.** Separate from `collection_trip` because a route is a reusable plan and a trip is one execution of it. Merging them would duplicate the whole stop list on every run.

**Key choice.** Surrogate `route_id`; `route_code` (e.g. `R-DWN-A`) is the alternate key.

### Attributes

**Identity** — `route_code` *(AK)*, `route_name`

Code for dispatch, name for humans.

**Estimates** — `estimated_distance_km` *(null)*, `estimated_duration_min` *(null)*

Planning figures, compared against actuals for the efficiency KPI. `estimated_duration_min` is **not** functionally determined by `estimated_distance_km` — traffic and bin density differ — so both are stored and neither is a transitive dependency.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `zone_id` | `zone` | NOT NULL | NO ACTION (default) | ordinary reference |
| `waste_stream_id` | `waste_stream` | NOT NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R4 · zone `served_by` collection_route** — 1:N · participation partial / total

BR-03 locks a route to a single zone — crossing zones would break zone-wise reporting. A zone needs several routes, one per waste stream.

**R7 · waste_stream `routed_by` collection_route** — 1:N · participation partial / total

BR-03 again: one route, one stream. This is what lets `intake_load` omit a stream column without losing the information.

**R17 · collection_route `has_stop` smart_bin** — M:N (with attributes) · participation partial / partial

M:N with attributes. A bin sits on several routes; a route visits many bins; and `stop_sequence`, `estimated_service_min` and `arm_side` belong to the *pairing*, not to either entity.

**R18 · collection_route `scheduled_as` collection_schedule** — 1:N · participation partial / total

A schedule times exactly one route. A route may have several schedules — weekday and weekend patterns, or a seasonal change.

**R20 · collection_route `executed_by` collection_trip** — 1:N · participation partial / total

Every trip executes exactly one route — total on the trip side. A route is run many times.

---

## 14. `route_bin_stop`

*associative (M:N junction)* · module M3 · The ordered planned stops on a route.

**Requirement it serves.** FR-09.

**Why it is its own entity.** **Associative entity with its own attributes.** A bin appears on several routes and a route visits many bins. Normalization Fix 3: the denormalized design held `bin_ids_sequence = "12,17,23,41"` on `collection_route`, a 1NF break.

**Key choice.** Composite `{route_id, bin_id}`, plus a second candidate key `{route_id, stop_sequence}` — stop order is unique within a route. **Both `bin_id` and `stop_sequence` are therefore prime**, which is what the 2NF argument in the proof turns on.

### Attributes

**Ordering** — `stop_sequence` *(AK)*

Depends on *both* halves of the key: bin X is stop 3 on route A and stop 7 on route B. That full dependency is why it satisfies 2NF.

**Service detail** — `estimated_service_min` *(null)*, `arm_side`

`arm_side` ('L'/'R') is which side the lifting arm must reach — a property of this bin *on this route*, since approaching from the other direction flips it. Another attribute that is only meaningful on the relationship, not on either entity.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `route_id` | `collection_route` | NOT NULL | CASCADE | identifying — part of the composite PK |
| `bin_id` | `smart_bin` | NOT NULL | CASCADE | identifying — part of the composite PK |

### The relationship this table realises

**R17 · collection_route `has_stop` smart_bin** — M:N (with attributes)

M:N with attributes. A bin sits on several routes; a route visits many bins; and `stop_sequence`, `estimated_service_min` and `arm_side` belong to the *pairing*, not to either entity.

This table does not appear on the ERD as a box. At the conceptual level it **is** the diamond above; Lecture-5 Step 5 turns that diamond into this relation, with PK `{route_id, bin_id}` — the union of both participants' keys — and the relationship's own attributes carried here.

---

## 15. `collection_schedule`

*strong entity* · module M3 · Recurring timetable for a route.

**Requirement it serves.** FR-10.

**Why it is its own entity.** Separate from both route and trip. A route may have several schedules (weekday and weekend patterns), and a schedule is a rule while a trip is an event. Collapsing it into `collection_route` would allow only one cadence per route.

**Key choice.** Surrogate `schedule_id`; natural alternate key `{route_id, day_of_week, effective_from}`.

### Attributes

**Cadence** — `day_of_week`, `frequency`

`day_of_week` is 1..7 with 1 = Sunday, matching SQL Server's default `DATEFIRST` of 7.

**Shift window** — `shift_start`, `shift_end`

`shift_end` is stored rather than derived from a duration because shifts vary in length; `ck_sched_shift` enforces `end > start`.

**Validity** — `effective_from`, `effective_to` *(null)*

A schedule is superseded rather than deleted, so history stays reconstructable. `effective_to` nullable means open-ended.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `route_id` | `collection_route` | NOT NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R18 · collection_route `scheduled_as` collection_schedule** — 1:N · participation partial / total

A schedule times exactly one route. A route may have several schedules — weekday and weekend patterns, or a seasonal change.

**R19 · collection_schedule `generates` collection_trip** — 1:N · participation partial / partial

Partial on the trip side, and that is the whole point: `schedule_id` is nullable so FR-13's ad-hoc recovery trips can exist outside the timetable.

---

## 16. `collection_trip`

*strong entity* · module M3 · One actual execution of a route by a truck and driver.

**Requirement it serves.** FR-11, FR-13.

**Why it is its own entity.** The event entity that everything operational hangs off. It reifies what would otherwise be a ternary relationship between route, truck and driver — see `DESIGN_RATIONALE.md` on Step 7.

**Key choice.** Surrogate `trip_id`.

### Attributes

**When** — `trip_date`, `started_at` *(null)*, `completed_at` *(null)*

`trip_date` is the operational day (what reports group by); the timestamps are actual start and finish, both nullable until they happen.

**State** — `trip_status`

Enum via CHECK. `ABORTED` and `DISRUPTED` are distinct so the efficiency KPI can exclude trips that failed for external reasons.

**Snapshot cache** — `total_collected_kg` *(null)*

`SUM(intake_load.net_weight_kg)` for this trip, under BR-06. **Not** a 3NF violation — the determinant is in another relation, so no intra-relation FD exists. See §6.5 of the rationale.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `route_id` | `collection_route` | NOT NULL | NO ACTION (default) | ordinary reference |
| `schedule_id` | `collection_schedule` | NULL | NO ACTION (default) | ordinary reference |
| `truck_id` | `truck` | NOT NULL | NO ACTION (default) | ordinary reference |
| `driver_id` | `driver` | NOT NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R19 · collection_schedule `generates` collection_trip** — 1:N · participation partial / partial

Partial on the trip side, and that is the whole point: `schedule_id` is nullable so FR-13's ad-hoc recovery trips can exist outside the timetable.

**R20 · collection_route `executed_by` collection_trip** — 1:N · participation partial / total

Every trip executes exactly one route — total on the trip side. A route is run many times.

**R21 · truck `assigned_to` collection_trip** — 1:N · participation partial / total

A trip uses one truck. Total on the trip side: dispatching without a vehicle is meaningless.

**R22 · driver `drives` collection_trip** — 1:N · participation partial / total

A trip has one driver. Targets the `driver` subtype so only a licensed driver can be booked.

**R23 · collection_trip `picks_up` smart_bin** — M:N (with attributes) · participation partial / partial

M:N with attributes — the richest relationship in the schema. A trip visits many bins; a bin is visited on many trips; and the outcome, time, weight and evidence belong to the pairing.

**R24 · collection_trip `delivers` intake_load** — 1:N · participation partial / total

A trip delivers its load and is weighed. Total on the intake side: FR-15 raises a ticket *for an arriving trip*, and every zone KPI resolves weight through `trip → route → zone`, which breaks on NULL. Partial on the trip side — a trip may be aborted before reaching a centre.

---

## 17. `trip_bin_pickup`

*associative (M:N junction)* · module M3 · What actually happened at each bin on a trip.

**Requirement it serves.** FR-12. Also RPT-03 (route completion rate) and RPT-07 (missed-pickup rate), both of which read `outcome`.

**Why it is its own entity.** **Associative entity with the richest attribute set in the schema.** Normalization Fix 4: the denormalized design held `pickup_1_bin_id … pickup_20_*` as a repeating group on `collection_trip` — an unnormalized form that caps a trip at 20 bins and makes aggregation impossible. Fix 5 then removes the partial dependencies a careless extraction leaves behind.

**Key choice.** Composite `{trip_id, bin_id}`.

### Attributes

**Sequence and time** — `pickup_sequence`, `picked_at`

Actual order and time, against the planned `stop_sequence` in `route_bin_stop`. The gap between planned and actual is what RPT-04's `EXCEPT` comparison surfaces.

**Measurement** — `pre_fill_pct` *(null)*, `lifted_weight_kg` *(null)*

`lifted_weight_kg` is **not** derivable from `pre_fill_pct`: fill is a volume reading from an ultrasonic sensor, weight comes from the lift-arm load cell, and converting between them needs `waste_stream.bulk_density_kg_m3` from another relation. Both nullable — older trucks have no on-board scale.

**Outcome** — `outcome`, `exception_reason` *(null)*, `proof_photo_url` *(null)*

The five outcomes are FR-12 verbatim. `outcome → exception_reason` is **not** a functional dependency — two `BLOCKED` pickups carry different reason text — it is an *existence* constraint enforced by CHECK. That distinction is what keeps this table in 3NF.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `trip_id` | `collection_trip` | NOT NULL | NO ACTION | identifying — part of the composite PK |
| `bin_id` | `smart_bin` | NOT NULL | NO ACTION | identifying — part of the composite PK |

### The relationship this table realises

**R23 · collection_trip `picks_up` smart_bin** — M:N (with attributes)

M:N with attributes — the richest relationship in the schema. A trip visits many bins; a bin is visited on many trips; and the outcome, time, weight and evidence belong to the pairing.

This table does not appear on the ERD as a box. At the conceptual level it **is** the diamond above; Lecture-5 Step 5 turns that diamond into this relation, with PK `{trip_id, bin_id}` — the union of both participants' keys — and the relationship's own attributes carried here.

---

## 18. `recycling_center`

*strong entity* · module M4 · A processing facility: clean MRF, single-stream MRF, composting plant or transfer station.

**Requirement it serves.** FR-14.

**Why it is its own entity.** Separate from `zone` because several centres can sit in one zone and a centre has capacity and contamination limits that a zone does not.

**Key choice.** Surrogate `center_id`; `center_code` is the alternate key.

### Attributes

**Identity** — `center_code` *(AK)*, `name`, `address` *(null)*

`address` is free text and nullable — the operational location is `zone_id`, and the postal address is only for correspondence.

**Capability** — `center_type`, `daily_capacity_tons` *(null)*, `max_contamination_pct`

The four types are FR-14's. `max_contamination_pct` is **per centre**, not a global constant, because a clean MRF tolerates far less than a transfer station — and FR-15 compares each intake load against the receiving centre's own limit.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `zone_id` | `zone` | NOT NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R5 · zone `sites` recycling_center** — 1:N · participation partial / total

A centre has one physical location. A zone may host several centres, or none.

**R12 · recycling_center `staffed_by` facility_inspector** — 1:N · participation partial / total

FR-07 certifies an inspector *for* a centre, so the FK is NOT NULL and the inspector side is total. A centre has several inspectors.

**R25 · recycling_center `receives` intake_load** — 1:N · participation partial / total

Every ticket is raised at one centre.

**R27 · recycling_center `runs` processing_batch** — 1:N · participation partial / total

A batch runs at one centre.

---

## 19. `intake_load`

*strong entity* · module M4 · A weighbridge ticket: one truck arriving at one centre, weighed and inspected.

**Requirement it serves.** FR-15.

**Why it is its own entity.** The bridge between collection and processing, and the source of nearly every weight-based KPI.

**Key choice.** Surrogate `intake_load_id` — named to match the reference's `SRS.md` §8.

### Attributes

**Weights** — `gross_weight_kg`, `tare_weight_kg`, `net_weight_kg` *(derived)*, `rejected_weight_kg`, `accepted_weight_kg` *(derived)*

`gross` and `tare` are measured; `net` and `accepted` are **derived and a documented 3NF departure** (§6.4). `accepted_weight_kg` is written as `gross − tare − rejected` rather than `net − rejected` because BR-05 forbids a persisted computed column referencing another computed column.

**Inspection** — `contamination_pct` *(null)*, `has_prohibitive_item`, `inspection_decision`

FR-15: if `has_prohibitive_item = 1` or contamination exceeds the centre's limit, the decision is forced to `FULL_REJECT`, `rejected_weight_kg` is set to net, and `batch_id` stays NULL. Note the schema deliberately carries **no** `waste_stream_id` here — BR-03 fixes the stream through `trip → route → stream`, so storing it again would be a transitive dependency.

**Timing** — `weighed_at`

When the ticket was raised, distinct from the trip's own timestamps.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `trip_id` | `collection_trip` | NOT NULL | NO ACTION (default) | ordinary reference |
| `center_id` | `recycling_center` | NOT NULL | NO ACTION (default) | ordinary reference |
| `inspector_id` | `facility_inspector` | NOT NULL | NO ACTION (default) | ordinary reference |
| `batch_id` | `processing_batch` | NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R24 · collection_trip `delivers` intake_load** — 1:N · participation partial / total

A trip delivers its load and is weighed. Total on the intake side: FR-15 raises a ticket *for an arriving trip*, and every zone KPI resolves weight through `trip → route → zone`, which breaks on NULL. Partial on the trip side — a trip may be aborted before reaching a centre.

**R25 · recycling_center `receives` intake_load** — 1:N · participation partial / total

Every ticket is raised at one centre.

**R26 · facility_inspector `inspects` intake_load** — 1:N · participation partial / total

FR-15 requires an inspector's decision on every load, so NOT NULL. Targets the `facility_inspector` subtype.

**R30 · processing_batch `groups` intake_load** — 1:N · participation partial / partial

Partial on **both** sides: `batch_id` is nullable because FR-15 leaves a fully rejected load unbatched, and an open batch may not yet have loads assigned.

---

## 20. `processing_batch`

*strong entity* · module M4 · A sorting production run at one centre, grouping accepted intake loads.

**Requirement it serves.** FR-16.

**Why it is its own entity.** Separate from `intake_load` because a batch groups many loads, and separate from `processed_material_output` because one batch yields several output grades. Without it there is no place to express the mass balance that FR-17 checks.

**Key choice.** Surrogate `batch_id`.

### Attributes

**State** — `batch_status`

`OPEN → SORTING → COMPLETED`, per FR-16.

**Timeline** — `opened_at`, `completed_at` *(null)*

`completed_at` nullable until the batch closes; `ck_batch_dates` enforces ordering.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `center_id` | `recycling_center` | NOT NULL | NO ACTION (default) | ordinary reference |
| `inspector_id` | `facility_inspector` | NOT NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R27 · recycling_center `runs` processing_batch** — 1:N · participation partial / total

A batch runs at one centre.

**R28 · facility_inspector `supervises` processing_batch** — 1:N · participation partial / total

FR-16 makes an inspector accountable for each batch. Subtype-targeted, as R26.

**R29 · processing_batch `split_into` processed_material_output** — 1:N identifying (weak) · participation partial / total

Identifying. An output line cannot exist without its batch. Partial on the batch side — a freshly `OPEN` batch has no output lines yet, which is why that side is a single line.

**R30 · processing_batch `groups` intake_load** — 1:N · participation partial / partial

Partial on **both** sides: `batch_id` is nullable because FR-15 leaves a fully rejected load unbatched, and an open batch may not yet have loads assigned.

---

## 21. `processed_material_output`

*weak entity* · module M4 · One sorted output line from a batch — a commodity grade, compost, or landfill residue.

**Requirement it serves.** FR-17.

**Why it is its own entity.** **Weak entity.** 'Line 3' has no meaning without its batch. Normalization Fix 7: the denormalized design held `output_1_grade … output_5_weight` as a repeating group on `processing_batch`, capping a batch at five outputs.

**Key choice.** Composite `{batch_id, output_line_no}`; `output_line_no` is the partial key. `ON DELETE NO ACTION` (BR-07).

### Attributes

**Material** — `material_grade`, `disposition_type`

`disposition_type` is what the recycling-rate and diversion KPIs split on: `RECYCLED_SALE` and `COMPOSTING` count as diverted, `LANDFILL_RESIDUE` does not.

**Quantity and quality** — `output_weight_kg`, `purity_pct` *(null)*, `sale_price_egp` *(null)*

`output_weight_kg` is what FR-17's mass-balance check sums against accepted intake. `sale_price_egp` is nullable and is NULL for residue, which has no sale value.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `batch_id` | `processing_batch` | NOT NULL | NO ACTION | identifying — part of the composite PK |

### Relationships

**R29 · processing_batch `split_into` processed_material_output** — 1:N identifying (weak) · participation partial / total

Identifying. An output line cannot exist without its batch. Partial on the batch side — a freshly `OPEN` batch has no output lines yet, which is why that side is a single line.

---

## 22. `citizen`

*strong entity* · module M5 · A registered resident who can file service requests.

**Requirement it serves.** Spec #6 *"handles citizen complaints and service requests"*; FR-18.

**Why it is its own entity.** Separate from `user_account` because not every citizen self-registers for the portal — field agents record complaints on behalf of residents who never create a login. That is why the link is a nullable 1:1 rather than a merge.

**Key choice.** Surrogate `citizen_id` (sole candidate key). `national_id` is omitted for PII minimization (`SRS.md` §5 BR-08), `phone` is nullable and non-unique because phone numbers are recycled across people over time, and `email` is nullable-unique (not a candidate key). A reserved sentinel row (`citizen_id = 0`) handles anonymous/dispatched reports.

### Attributes

**Identity** — `first_name`, `last_name`

The composite attribute `full_name` decomposed into atomic columns per Lecture 5.

**Contact** — `phone` *(null)*, `email` *(unique, nullable)*

**`phone` is single-valued.** The earlier design drew it as a multivalued double oval while mapping it to one column — a contradiction with Lecture 5 Step 6, which would oblige a `citizen_phone` relation. Resolved in favour of one number, matching the reference schema.

**Address** — `street` *(null)*, `city` *(null)*

The composite attribute `address` decomposed into atomic columns per Lecture 5. `city` is deliberately **not** treated as determined by `zone_id` — zone boundaries can cross city lines — so there is no transitive dependency to remove.

**Registration** — `registration_date`

When the resident entered the system.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `zone_id` | `zone` | NOT NULL | NO ACTION (default) | ordinary reference |
| `user_account_id` | `user_account` | NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R2 · zone `houses` citizen** — 1:N · participation partial / total

Service is organised by zone, so every citizen belongs to one. A zone has many residents.

**R31 · citizen `files` service_request** — 1:N · participation partial / total

Every request is filed by an identified citizen — anonymous reporting is out of scope.

**R41 · citizen `has_login` user_account** — 1:1 · participation partial / partial

Same pattern as R40 for citizens — and the reason `citizen` and `user_account` are separate entities at all.

---

## 23. `service_request`

*strong entity* · module M5 · A citizen complaint or service ticket, with an SLA lane and duplicate linking.

**Requirement it serves.** FR-18, FR-19, FR-20.

**Why it is its own entity.** The widest entity in the schema (18 columns) because a ticket genuinely carries that much: who, where, what, when, priority, assignment, resolution and satisfaction.

**Key choice.** Surrogate `request_id`; `request_code` (e.g. `SR-2026-000123`) is the alternate key — it is what the citizen is told to quote.

### Attributes

**Identity** — `request_code` *(AK)*

Human-quotable ticket reference.

**Classification** — `category`, `priority`

The six categories and four priority lanes are FR-18's. Priority determines the SLA window: P1 = 4 h, P2 = 24 h, P3 = 48 h, P4 = 120 h.

**Content** — `description` *(null)*, `photo_url` *(null)*

Both nullable — a phoned-in complaint has neither.

**SLA** — `submitted_at`, `sla_due_at` *(derived)*, `is_sla_met` *(derived, null)*, `is_escalated`

`sla_due_at` and `is_sla_met` are **derived and a documented 3NF departure** (§6.4). `is_sla_met` must inline the whole `sla_due_at` expression rather than reference it, per BR-05, and returns `NULL` while `resolved_at IS NULL`. `is_escalated` defaults to 0 and is flagged by `dbo.sp_escalate_overdue_requests` (FR-21, RPT-06).

**Workflow** — `status`, `resolved_at` *(null)*, `resolution_notes` *(null)*

`status` is the *current* value only; the full transition history is the weak entity `request_status_history`, extracted as normalization Fix 10. `resolution_notes` is required on closure by FR-20, enforced by trigger rather than CHECK because it is conditional on status.

**Feedback** — `csat_score` *(null)*

1–5, nullable — most citizens never respond.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `citizen_id` | `citizen` | NOT NULL | NO ACTION (default) | ordinary reference |
| `zone_id` | `zone` | NOT NULL | NO ACTION (default) | ordinary reference |
| `bin_id` | `smart_bin` | NULL | SET NULL | ordinary reference |
| `assigned_employee_id` | `employee` | NULL | NO ACTION (default) | ordinary reference |
| `duplicate_of_request_id` | `service_request` | NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R31 · citizen `files` service_request** — 1:N · participation partial / total

Every request is filed by an identified citizen — anonymous reporting is out of scope.

**R32 · zone `scopes` service_request** — 1:N · participation partial / total

A request is scoped to one zone for routing and reporting. Stored rather than derived through `citizen.zone_id` because a resident can report a problem outside their own zone — the complaint belongs where the bin is, not where the complainant lives. That is why this is **not** a transitive dependency.

**R33 · smart_bin `target_of` service_request** — 1:N · participation partial / partial

Partial — `bin_id` is nullable because not every complaint concerns a specific bin (illegal dumping, a missed street). `ON DELETE SET NULL`: a bin can be retired while its complaint history must survive.

**R34 · employee `assigned` service_request** — 1:N · participation partial / partial

Partial — a request is unassigned when first filed. Targets `employee`, not a subtype, because any employee may be assigned.

**R35 · service_request `duplicate_of` service_request** — unary (recursive) 1:N · roles: *original* / *duplicate* · participation partial / partial

**Unary (recursive).** One canonical request absorbs many duplicates, per FR-19. Roles are *original* and *duplicate*, labelled on the arcs as Lecture 3 requires. Nullable, since most requests are not duplicates.

**R36 · service_request `logged_by` request_status_history** — 1:N identifying (weak) · participation total / total

Identifying, and the **only relationship in the schema that is total on both sides**: FR-21 appends a history row on every transition including creation, so no request exists without at least one.

---

## 24. `request_status_history`

*weak entity* · module M5 · Immutable audit trail of every status transition on a request.

**Requirement it serves.** FR-20 and FR-21.

**Why it is its own entity.** **Weak entity.** Normalization Fix 10: the denormalized design held a single `previous_status` column, which keeps only one step of history. This is a *data-loss* defect rather than a normal-form violation, and is labelled as such.

**Key choice.** Composite `{request_id, history_seq_no}`; `history_seq_no` is the partial key. `ON DELETE NO ACTION` (BR-07).

### Attributes

**Transition** — `status_from` *(null)*, `status_to`, `changed_at`

`status_from` is nullable — the first row records creation, which has no prior state.

**Note** — `note` *(null)*

Optional free text explaining the transition.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `request_id` | `service_request` | NOT NULL | NO ACTION | identifying — part of the composite PK |
| `actor_user_id` | `user_account` | NOT NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R36 · service_request `logged_by` request_status_history** — 1:N identifying (weak) · participation total / total

Identifying, and the **only relationship in the schema that is total on both sides**: FR-21 appends a history row on every transition including creation, so no request exists without at least one.

**R37 · user_account `actor_of` request_status_history** — 1:N · participation partial / total

Every transition is attributable to an actor. NOT NULL — an unattributed audit entry defeats the purpose.

---

## 25. `role`

*strong entity* · module M6 · Application RBAC role catalogue.

**Requirement it serves.** The bonus requirement *"Apply user control to your DB"*, and `SRS.md` §3.1's role matrix.

**Why it is its own entity.** A small lookup, and the one place BR-02's 'no trivial lookup tables' rule does **not** apply — because roles are administered at runtime (an admin adds a role) rather than being a fixed enumeration known at design time, which is the test BR-02 actually draws.

**Key choice.** Surrogate `role_id`; `role_code` (e.g. `APP_ADMIN`) is the alternate key.

### Attributes

**Definition** — `role_code` *(AK)*, `description`

Code for the application, description for the admin UI.

### Relationships

**R38 · role `held_by` user_account** — 1:N · participation partial / total

Every account holds exactly one role. A role is held by many accounts.

---

## 26. `user_account`

*strong entity* · module M6 · Authentication identity, shared by staff and citizens.

**Requirement it serves.** FR-22; `SRS.md` §3.1.

**Why it is its own entity.** One account table rather than separate staff and citizen logins, so the lockout, OTP and audit mechanisms are written once. The link to a person is a nullable 1:1 from each side, because an account may exist before it is attached and a person may exist with no account.

**Key choice.** Surrogate; `username` and `email` are both alternate keys — both NOT NULL and unique here, unlike the nullable `email` on `employee` and `citizen`.

### Attributes

**Identity** — `username` *(AK)*, `email` *(AK)*

Either may be used to sign in.

**Credentials** — `password_hash`, `password_salt`

Salted hash, never the password. Held in two columns rather than one encoded string so the hash algorithm can be migrated without re-parsing.

**Lockout state** — `is_active`, `failed_login_count`, `locked_until` *(null)*

FR-22: lock for 15 minutes after 10 consecutive failures. `failed_login_count` is a counter reset on success — mutable state, deliberately not history, because the forensic record is `audit_log`.

**Activity** — `last_login_at` *(null)*

Nullable until first sign-in.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `role_id` | `role` | NOT NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R37 · user_account `actor_of` request_status_history** — 1:N · participation partial / total

Every transition is attributable to an actor. NOT NULL — an unattributed audit entry defeats the purpose.

**R38 · role `held_by` user_account** — 1:N · participation partial / total

Every account holds exactly one role. A role is held by many accounts.

**R39 · user_account `challenged_by` otp_verification** — 1:N identifying (weak) · participation partial / total

Identifying. Partial on the account side — only accounts that use OTP sign-in have challenges.

**R40 · employee `has_login` user_account** — 1:1 · participation partial / partial

1:1, optional on both sides. An employee may have no portal login; an account exists before it is attached. A UNIQUE constraint on the FK is what makes it 1:1 rather than 1:N.

**R41 · citizen `has_login` user_account** — 1:1 · participation partial / partial

Same pattern as R40 for citizens — and the reason `citizen` and `user_account` are separate entities at all.

**R42 · user_account `acts_in` audit_log** — 1:N · participation partial / partial

Partial — `user_account_id` is nullable because system-initiated changes have no human actor.

---

## 27. `otp_verification`

*weak entity* · module M6 · A single-use one-time-password challenge.

**Requirement it serves.** FR-23.

**Why it is its own entity.** **Weak entity.** Normalization Fix 14: the denormalized design held `last_otp_hash`, `last_otp_expires` and `otp_attempt_count` on `user_account`, which keeps only the most recent challenge and makes rate-limit forensics impossible. Another *data-loss* defect rather than a normal-form one.

**Key choice.** Composite `{user_account_id, otp_seq_no}`; `otp_seq_no` is the partial key. `ON DELETE CASCADE` (ephemeral 5-minute security challenges, not long-term audit history).

### Attributes

**Challenge** — `purpose`, `code_hash`

The code is hashed, like a password — an OTP in plaintext is a credential in plaintext.

**Lifecycle** — `expires_at`, `consumed_at` *(null)*, `attempt_count`

FR-23: 5-minute TTL, maximum 5 attempts, single use. `consumed_at` NULL means unused, which is what makes 'invalidate prior unused OTPs' expressible as an UPDATE.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `user_account_id` | `user_account` | NOT NULL | CASCADE | identifying — part of the composite PK |

### Relationships

**R39 · user_account `challenged_by` otp_verification** — 1:N identifying (weak) · participation partial / total

Identifying. Partial on the account side — only accounts that use OTP sign-in have challenges.

---

## 28. `audit_log`

*strong entity* · module M6 · Append-only record of privileged data changes.

**Requirement it serves.** FR-24; NFR-02.

**Why it is its own entity.** Separate from every domain table because it must survive their deletes and be writable by a trigger that knows nothing about the table it is auditing — hence the polymorphic `table_name` / `record_pk` pair rather than 28 typed FKs.

**Key choice.** Surrogate `audit_log_id`, `BIGINT` rather than `INT` because this is the highest-volume table in the schema.

### Attributes

**Target** — `table_name`, `record_pk`, `action`

Deliberately polymorphic. `record_pk` is `NVARCHAR` so it can hold a composite key as text. This is the one place the schema trades referential integrity for generality, and it is a conscious trade: a typed FK per table would mean 28 nullable columns, 27 of them NULL on every row.

**Payload** — `before_json` *(null)*, `after_json` *(null)*

Serialized snapshots. 1NF asks that a value be atomic *with respect to the schema that stores it* — this schema never joins, filters or projects on a field inside those documents, so the value is atomic here. If a report ever needed `after_json.status`, that would be a genuine 1NF break and the field would have to be extracted.

**When** — `logged_at`

Append-only; never updated.

### Foreign keys on this table

| Column | References | Null? | On delete | Role |
| --- | --- | --- | --- | --- |
| `user_account_id` | `user_account` | NULL | NO ACTION (default) | ordinary reference |

### Relationships

**R42 · user_account `acts_in` audit_log** — 1:N · participation partial / partial

Partial — `user_account_id` is nullable because system-initiated changes have no human actor.

---
