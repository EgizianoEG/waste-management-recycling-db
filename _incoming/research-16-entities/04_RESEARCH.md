# 04 — Real-World Research on Waste-Management Data Models

Purpose: sanity-check our 13-entity draft (CITIZEN, ZONE, BIN, WASTE_TYPE,
COLLECTION_REQUEST, EMPLOYEE, TRUCK, ROUTE, COLLECTION_EVENT,
RECYCLING_CENTER, MATERIAL_INTAKE, COMPLAINT, FEE_PAYMENT) against how
real municipal, governmental, and commercial systems model the domain.

---

## 1. Sources actually read

1. **UK MHCLG / Communities Waste Service Standards — Data Models**
   <https://communitiesuk.github.io/waste-service-standards/models>
   Government-maintained reference model for UK council waste services.
   Core entities: *Waste container*, *Waste container type*, *Round*
   (= scheduled route), *Task*, *Bulky item collection request*, *Case*,
   *Waste event*, *Event type*, *Material*, *Site*, *Place*, *Address*,
   *Feature*, *Waste service*.

2. **Microsoft Cloud for Sustainability — Waste Data Model**
   <https://learn.microsoft.com/en-us/training/modules/sustainability-water-waste-overview/waste-data-model>
   Enterprise schema. Splits the domain into *quantity* entities
   (Facility, Waste Processing Unit, Waste Disposed, Recycled/Reused
   Waste, Upstream Raw-Material Supplier) and *quality* entities
   (sampling procedure, testing method, measured properties for
   hazardous / radioactive characterisation).

3. **US EPA e-Manifest — Data Element Dictionary & fact sheets**
   <https://rcrainfo.epa.gov/rcrainfo-help/application/publicHelp/dataelementdictionary/ded-emanifestmodule.htm>
   <https://www.epa.gov/e-manifest/frequent-questions-about-e-manifest>
   Federal hazardous-waste tracking. Mandatory fields on every
   manifest: Manifest Tracking Number, Generator EPA ID, Transporter
   line number + EPA ID + name, Designated Facility EPA ID, Shipped
   Date, Received Date, EPA hazardous-waste flag, waste codes,
   container count/type, quantity, unit of measure, DOT shipping
   description, signatures.

4. **Mettler-Toledo — "Improve Operational Efficiency, Waste Industry"**
   <https://www.mt.com/content/dam/non-indexed/po/tandl/Presentations/Improve%20Operational%20Efficiency%20-%20Waste%20Industry.pdf>
   Industry white paper describing weighbridge workflow: *ticket*
   captures gross / tare / net weight, vehicle, driver, customer,
   material, timestamp, site; the ticket is the billing anchor.

5. **Odoo "pways_waste_management" / "dev_waste_management" app docs**
   <https://apps.odoo.com/apps/modules/18.0/pways_waste_management>
   Commercial ERP module. Explicit objects: *Customer/Contract*,
   *Service Agreement*, *Container Rental*, *Weighbridge Ticket*,
   *Invoice* driven by net weight, *Waste Stream*, *Compliance
   Manifest*.

6. **GitHub survey (sanjaytharagesh31/Waste-Management-System;
   royungar/datawarehouse_waste_management_project;
   anthonywong611/WasteCollectionDW; imlakshay08/waste-management-system)**
   <https://github.com/sanjaytharagesh31/Waste-Management-System>
   Student/OSS projects. Common operational tables: User/Citizen,
   Complaint, Vehicle, Driver, Collection, Area/Ward, Bin, Schedule.
   Warehouse projects add Fact_Collection, Dim_Date, Dim_Material,
   Dim_Facility — confirming our operational entities but hinting at
   analytics we deliberately skip.

---

## 2. Entities / attributes we are MISSING that real systems always have

- **Weighbridge Ticket (WEIGH_TICKET).** Universal in MT, Odoo, AMCS,
  Routeware. Captures `gross_kg`, `tare_kg`, `net_kg`, `weighed_at`,
  `scale_id`, linked to TRUCK, RECYCLING_CENTER (or transfer station),
  WASTE_TYPE and COLLECTION_EVENT. Our MATERIAL_INTAKE conflates this
  with the "accepted-for-processing" record; real systems separate
  **the weighing event** from the **intake/sorting result** because
  one truckload can split into several material lots.

- **Contract / Service Agreement (SERVICE_CONTRACT).** Between the
  municipality (or hauler) and the CITIZEN/property. Holds
  `start_date`, `end_date`, `service_level`, `bin_quota`, pickup
  frequency, tariff code. Our CITIZEN → FEE_PAYMENT skips the
  contract layer, so we can't model price changes, bin rentals, or
  multi-property owners.

- **Hazardous-Waste Manifest (HAZMAT_MANIFEST).** Required whenever
  WASTE_TYPE is classified hazardous (EPA, EU WFD, Basel). Fields:
  `tracking_no` (UQ), `generator_id`, `transporter_id`, `tsdf_id`
  (destination), `ewc_code`, `un_number`, `packing_group`,
  `shipped_date`, `received_date`, signatures. For a university
  project a reduced version is fine, but *some* manifest entity is
  expected if we claim realism.

- **Waste / EWC Code catalogue.** Our WASTE_TYPE is likely a free
  enum. Every regulated system references a code list — EU List of
  Waste (6-digit EWC/LoW) or EPA waste codes (F/K/P/U, D001-D043).
  Add `code` (UQ) and `hazardous_flag` columns.

- **Address / Property as its own entity.** UK model, Odoo and MS all
  separate *Site/Place/Address* from the *Citizen*. One citizen can
  own several properties and one property can have several residents,
  so BIN should hang off an ADDRESS/PROPERTY, not directly off
  CITIZEN.

- **Schedule / Round.** UK "Round" = repeating weekly service. Our
  ROUTE is static geometry; we lack a *schedule* row that binds
  `route_id × truck_id × crew × day_of_week × shift`. This is the
  table that generates COLLECTION_EVENT rows.

- **Shift / Crew assignment.** EMPLOYEE → TRUCK is usually mediated
  by an ASSIGNMENT/SHIFT table (driver + loader(s), start/end times,
  odometer-in/out). Lets us answer "who was on the truck when the
  complaint was filed?".

- **Maintenance / Incident log for TRUCK.** Real fleets have
  `vehicle_maintenance` (service date, km, cost, workshop) and
  `incident` (accident, breakdown). Nice-to-have, not must.

- **Bin fill-level / sensor reading** (SMART_BIN_READING). Any
  "smart bin" project (Enevo, Bigbelly) has a time-series of
  `fill_pct`, `battery_pct`, `temperature`, `read_at`. We don't need
  it if the project is deliberately low-tech, but mentioning it
  justifies the BIN entity having a `sensor_id` attribute.

---

## 3. Attributes we have but real systems don't bother with

Without the current DDL in hand I can only flag common student-project
over-modelling that these references suggest trimming:

- **CITIZEN.age / CITIZEN.gender / CITIZEN.occupation** — none of
  UK, MS, Odoo or EPA data models carry this; it's PII with no
  operational use. Keep name, national_id, phone, email, address_id.
- **BIN.colour / BIN.material** — real systems store only
  `container_type_id` → a lookup; colour is a property of the type,
  not the individual bin.
- **TRUCK.brand / TRUCK.model / TRUCK.year** — fleet systems track
  `vehicle_type_id` + `plate` + `capacity_kg`; brand/model live in a
  type table.
- **ROUTE.length_km hard-coded** — usually derived, not stored.
- **COMPLAINT.severity as a free field** — industry systems use a
  closed *event_type* / *case_category* lookup (UK "Event type").
- **FEE_PAYMENT.method** as a long string — normalise to a lookup.

Rule of thumb from the sources: if an attribute could belong to a
"type" lookup (container_type, vehicle_type, waste_type, event_type,
payment_method), move it there and keep only the foreign key on the
transactional row.

---

## 4. Relationships we got wrong or oversimplified

- **BIN ↔ CITIZEN direct.** Should be **BIN → ADDRESS/PROPERTY →
  CITIZEN** (many-to-many via a residency table if needed). This is
  consistent across UK, Odoo, and every municipal open-data feed.

- **ROUTE ↔ COLLECTION_EVENT direct.** Needs an intermediate
  **ROUND / SCHEDULE** (route × truck × date × crew). Otherwise we
  can't say "the same route ran twice this week with different
  crews."

- **TRUCK ↔ EMPLOYEE 1-1.** Real systems use **SHIFT_ASSIGNMENT**
  (truck, employee, role, from_ts, to_ts). A driver uses different
  trucks on different days.

- **MATERIAL_INTAKE directly weighing.** Separate the **physical
  weighing event (WEIGH_TICKET)** from the **accepted material lot
  (MATERIAL_INTAKE / LOT)**. One ticket can yield multiple lots
  after sorting; one lot can be shipped out again (outbound ticket).

- **FEE_PAYMENT ↔ CITIZEN direct.** Should go through
  SERVICE_CONTRACT or INVOICE. Odoo and every billing-grade system
  separate *invoice* (what was billed, per period) from *payment*
  (what was paid, when, by which channel).

- **COMPLAINT isolated.** In UK model, a *Case* can reference a
  *Waste event*, a *Task*, a *Site*, and a *Round* simultaneously.
  Our COMPLAINT probably links only to CITIZEN; add optional FKs to
  BIN, COLLECTION_EVENT, ZONE.

---

## 5. Recommended additions

| # | Item | Tag |
|---|------|-----|
| 1 | **WEIGH_TICKET** (gross/tare/net, scale, ts) between TRUCK and MATERIAL_INTAKE | must-have for realism |
| 2 | **WASTE_CODE** lookup (EWC / EPA code + hazardous flag) referenced by WASTE_TYPE | must-have for realism |
| 3 | **ADDRESS / PROPERTY** entity; move BIN FK off CITIZEN onto PROPERTY | must-have for realism |
| 4 | **SERVICE_CONTRACT** (citizen × property × tariff × period) feeding FEE_PAYMENT | must-have for realism |
| 5 | **SCHEDULE / ROUND** (route × truck × crew × date) generating COLLECTION_EVENT | must-have for realism |
| 6 | **SHIFT_ASSIGNMENT** (truck × employee × role × from/to) | nice-to-have |
| 7 | **HAZMAT_MANIFEST** for hazardous waste types | nice-to-have |
| 8 | **BIN_SENSOR_READING** time-series (fill %, battery) | nice-to-have |
| 9 | **TRUCK_MAINTENANCE** log | nice-to-have |
| 10 | Normalise COMPLAINT.category, FEE_PAYMENT.method, BIN.type into lookup tables | nice-to-have |

If we adopt items 1–5 the schema grows from 13 to ~18 entities and
~75 attributes — still within the ~60-attribute budget if we prune
the cosmetic columns listed in §3, and the model stops looking like a
coursework toy and starts looking like something a council could
actually operate.
