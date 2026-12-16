# Entities in Readable Form
Plain-English write-up of the 16 entities for Waste Management & Recycling System (v2.1). Use this as the narrative that accompanies the ERD in the R#2 deliverable, and as a script for the Week-14 discussion.

Legend: **PK** = primary key, **FK** = foreign key, **UQ** = unique / alternate key.

---

## 1. ZONE — a neighbourhood the municipality services
A ZONE is a geographic area (a neighbourhood) that the municipality covers. Each zone has a name, the parent district it belongs to, its area in square kilometres, and an estimate of its population. Zones are the anchor for everything spatial: citizens live in a zone, bins sit in a zone, and collection routes are drawn through a zone.

- **PK** zone_id
- Attributes: zone_name, district, area_km2, population

---

## 2. CITIZEN — a registered resident of the municipality
A CITIZEN is a resident the system knows about. They are identified by their 14-digit Egyptian national ID, carry contact details (phone, email), and a split address (street, city) so queries can filter cleanly. Each citizen belongs to exactly one zone — the zone is where they file complaints, request pickups, and pay fees from.

- **PK** citizen_id · **UQ** national_id
- **FK** zone_id → ZONE
- Attributes: first_name, last_name, phone, email, street, city, registration_date

---

## 3. WASTE_CODE — the official regulatory classification
A WASTE_CODE is the legal/regulatory label (e.g. an EWC or EPA code) that groups wastes for reporting. It is kept in its own lookup table so that renaming or re-classifying a code touches exactly one row. The `hazardous_flag` flags whether the code covers hazardous waste.

- **PK** waste_code_id · **UQ** code
- Attributes: description, hazardous_flag

---

## 4. WASTE_TYPE — the project-level kind of waste
A WASTE_TYPE is how the operational system talks about waste (organic, plastic, paper, glass, metal, hazardous…). Each type is tied to exactly one regulatory WASTE_CODE, carries a flag for whether it is recyclable, and stores a per-kg processing cost used in reports.

- **PK** waste_type_id · **UQ** type_name
- **FK** waste_code_id → WASTE_CODE
- Attributes: is_recyclable, processing_cost_per_kg

---

## 5. BIN — a physical smart bin in the field
A BIN is one container placed on the street. It is geolocated by (lat, lng), has a capacity in litres, a bin type (compactor, recycling, …), an install date, and a status (Active / Full / Broken / Removed) that the supervisor uses as a fill-level signal. Every bin sits in exactly one zone.

- **PK** bin_id · **UQ** (location_lat, location_lng)
- **FK** zone_id → ZONE
- Attributes: capacity_liters, bin_type, install_date, status

---

## 6. EMPLOYEE — any person on the municipality payroll
An EMPLOYEE is any staff member — Driver, Supervisor, Operator, or Admin — stored in one table with a role discriminator rather than in four sub-tables, because all four roles share the same core attributes (national ID, name, hire date, salary, phone). The trigger `trg_sched_driver_role` makes sure that only employees with role = 'Driver' can be put on a SCHEDULE as a driver.

- **PK** employee_id · **UQ** national_id
- Attributes: first_name, last_name, role ∈ {Driver, Supervisor, Operator, Admin}, hire_date, salary, phone

---

## 7. TRUCK — a collection vehicle
A TRUCK is one vehicle the municipality owns. Identified by its plate number, with a load capacity in kilograms, a truck type (compactor, flatbed, …) and a status (Active / Maintenance / Retired). Trucks are attached to work through SCHEDULE, not directly to events.

- **PK** truck_id · **UQ** plate_number
- Attributes: capacity_kg, truck_type, status

---

## 8. ROUTE — a planned path through a zone
A ROUTE is a named driving path (list of streets, in practice) through a single zone, with an approximate distance in km. A route is a *template* — it is reused by many schedules over time.

- **PK** route_id
- **FK** zone_id → ZONE
- Attributes: route_name, distance_km

---

## 9. SCHEDULE — the plan: who drives what route when
A SCHEDULE is the recurring plan tying together a route, a truck, and a driver on a given day of the week and shift (Morning / Evening / Night), valid from `effective_from` until an optional `effective_to`. SCHEDULE is the junction that lets the system reassign a truck or driver without re-writing history: when something changes, a new schedule row supersedes the old one. UNIQUE constraints guarantee no truck and no driver can be double-booked on the same slot.

- **PK** schedule_id
- **FK** route_id → ROUTE, truck_id → TRUCK, driver_id → EMPLOYEE
- **UQ** (truck_id, day_of_week, shift, effective_from) · (driver_id, day_of_week, shift, effective_from)
- Attributes: day_of_week (1=Sun..7=Sat), shift, effective_from, effective_to

---

## 10. COLLECTION_EVENT — one actual run that happened
A COLLECTION_EVENT is the record that a particular schedule ran on a particular date, with its actual start and end timestamps and the total weight collected (filled in when the run closes). Ad-hoc / emergency pickups are allowed: `schedule_id` is nullable, so a run that was not on any schedule can still be logged.

- **PK** event_id
- **FK** schedule_id → SCHEDULE (nullable, for ad-hoc runs)
- Attributes: actual_date, actual_start, actual_end, total_weight_kg

---

## 11. COLLECTION_REQUEST — a citizen asking for a pickup
A COLLECTION_REQUEST is a single pickup ticket filed by a citizen. It names the waste type, an optional pickup address that overrides the citizen's home address, an estimated weight, and a status (Open / Scheduled / Done / Cancelled). Once a run fulfills the request, `event_id` is filled in so the reports can trace citizen → request → event.

- **PK** request_id
- **FK** citizen_id → CITIZEN, waste_type_id → WASTE_TYPE, event_id → COLLECTION_EVENT (nullable, SET NULL on event delete)
- Attributes: request_date, pickup_address, estimated_weight_kg, status

---

## 12. RECYCLING_CENTER — a facility that receives collected waste
A RECYCLING_CENTER is where trucks go after a run to drop off their load. It has a name, an address, and a daily capacity in tons. Every WEIGH_TICKET belongs to exactly one centre.

- **PK** center_id
- Attributes: center_name, address, capacity_tons

---

## 13. WEIGH_TICKET — the weighbridge record for one arrival
A WEIGH_TICKET is produced every time a truck drives onto a recycling-center weighbridge. It stores the timestamp, the gross weight (loaded) and tare weight (empty), the scale ID, and the links back to the collection event and the receiving centre. The net weight is **derived** (gross − tare) and exposed by the view `V_TICKET_NET` — it is not stored, to avoid the "stored derived" anti-pattern.

- **PK** ticket_id
- **FK** event_id → COLLECTION_EVENT, center_id → RECYCLING_CENTER
- Attributes: weighed_at, gross_kg, tare_kg, scale_id
- Derived (view): net_kg = gross_kg − tare_kg

---

## 14. MATERIAL_INTAKE — one sorted lot after the weigh
A MATERIAL_INTAKE is a sorted lot that came out of a single weigh ticket after the centre separated it by waste type. One ticket produces one or more intake rows (plastic X kg, paper Y kg, …). Each lot stores the dated weight, the actual revenue the centre received for it (a stored measurement, not derived), and links to the ticket and the waste type. The invariant *Σ intake weights per ticket ≤ ticket net* is application-enforced (Oracle CHECK cannot aggregate across rows).

- **PK** intake_id
- **FK** ticket_id → WEIGH_TICKET (CASCADE), waste_type_id → WASTE_TYPE
- Attributes: weight_kg, intake_date, actual_revenue_received

---

## 15. COMPLAINT — a citizen reporting a problem
A COMPLAINT is a case opened by a citizen, typically against a specific BIN (overflowing, broken, missed). It carries a free-text description, a status life-cycle (Open / InProgress / Resolved / Rejected), and a resolution date if closed. The `bin_id` is nullable + SET NULL on delete, so removing a decommissioned bin preserves the history of complaints that were once filed against it.

- **PK** complaint_id
- **FK** citizen_id → CITIZEN, bin_id → BIN (SET NULL)
- Attributes: complaint_date, description, status, resolution_date

---

## 16. FEE_PAYMENT — a citizen's waste-fee payment
A FEE_PAYMENT is one receipt: a citizen paid `amount_egp` on a given date, by a given method (Cash / Card / Mobile / Bank), for a given billing period (e.g. '2026-Q4'). Historical rows are kept untouched; a new period means a new row.

- **PK** payment_id
- **FK** citizen_id → CITIZEN
- Attributes: amount_egp, payment_date, payment_method, billing_period

---

## Relationship summary (verb form)

- A **ZONE** *houses* many CITIZENs, *contains* many BINs, and is *served by* many ROUTEs.
- A **WASTE_CODE** *classifies* many WASTE_TYPEs.
- A **CITIZEN** *files* COLLECTION_REQUESTs, *lodges* COMPLAINTs, and *pays* FEE_PAYMENTs.
- A **SCHEDULE** ties together one ROUTE, one TRUCK, and one EMPLOYEE (driver), and *generates* many COLLECTION_EVENTs.
- A **COLLECTION_EVENT** *fulfills* COLLECTION_REQUESTs and *produces* WEIGH_TICKETs.
- A **RECYCLING_CENTER** *receives* WEIGH_TICKETs.
- A **WEIGH_TICKET** *splits into* many MATERIAL_INTAKE lots.
- A **WASTE_TYPE** *categorizes* COLLECTION_REQUESTs and is *tracked in* MATERIAL_INTAKE lots.
- A **BIN** is the *target of* COMPLAINTs.

Reading the schema as one sentence: *A citizen in a zone files a request for a waste type; a supervisor plans a schedule (route + truck + driver) that generates a collection event; the event fulfills the request and produces weigh tickets at a recycling centre; each ticket splits into sorted material intake lots by waste type, for which actual revenue is recorded.*
