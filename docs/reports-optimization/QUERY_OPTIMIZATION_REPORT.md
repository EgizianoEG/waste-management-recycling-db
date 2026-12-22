# Query Processing, Relational Algebra, and Optimization Report (R#4)

- **Course:** CNC314 Database Systems (Fall 2026)
- **Project:** Waste Management & Recycling System (`WasteManagementDB`)
- **DBMS Engine:** Microsoft SQL Server (T-SQL)
- **Scope:** Reporting DQL Suite (`RPT-01` through `RPT-10` in `database/06_reports_dql/`)
- **Schema and Indexes Reference:** `database/01_schema_ddl/`, `database/02_constraints_indexes/04_indexes.sql`

---

## Table of Contents

1. [Scope, SQL Construct Coverage, and Database Scale](#1-scope-sql-construct-coverage-and-database-scale)
2. [Relational Algebra Notation and Optimization Methodology](#2-relational-algebra-notation-and-optimization-methodology)
3. [Detailed Query Optimization Case Studies](#3-detailed-query-optimization-case-studies)
   - [3.1 RPT-01: Zone-Wise Waste Generation and Per-Capita Statistics](#31-rpt-01-zone-wise-waste-generation-and-per-capita-statistics)
   - [3.2 RPT-02: Facility Net Recycling, Diversion, and Residue Scorecard](#32-rpt-02-facility-net-recycling-diversion-and-residue-scorecard)
   - [3.3 RPT-04: Planned vs. Actual Bin Pickup Gap Audit](#33-rpt-04-planned-vs-actual-bin-pickup-gap-audit)
   - [3.4 RPT-06: Unified Critical Exception Feed](#34-rpt-06-unified-critical-exception-feed)
   - [3.5 RPT-08: Eligible Hazardous-Certified Fleet with Zero Rejections](#35-rpt-08-eligible-hazardous-certified-fleet-with-zero-rejections)
4. [Complete Report Catalog: SQL, Relational Algebra, and Verified Outputs (RPT-01 to RPT-10)](#4-complete-report-catalog-sql-relational-algebra-and-verified-outputs-rpt-01-to-rpt-10)
5. [Optimization Summary Across All Ten Reports](#5-optimization-summary-across-all-ten-reports)
6. [Conclusion and References](#6-conclusion-and-references)

---

## 1. Scope, SQL Construct Coverage, and Database Scale

This report documents the ten analytical DQL reporting queries (`RPT-01` through `RPT-10`) implemented for `WasteManagementDB`. For every query, the report provides the complete SQL statement, its corresponding Relational Algebra expression, its verified execution output on the seeded database, and its query optimization analysis following Elmasri & Navathe (Chapters 18 and 19).

### 1.1 SQL Construct Coverage Matrix

The ten reports cover all required SQL DQL constructs: aggregates, set operators, filtering conditions, subqueries, and multi-table joins.

| Report | Title | Aggregates & Grouping | Set Operators | Conditions & Subqueries | Join Types |
| --- | --- | --- | --- | --- | --- |
| `RPT-01` | Zone-Wise Waste Generation & Per-Capita | `COUNT(DISTINCT)`, `SUM`, `GROUP BY`, `HAVING` | None | `IS NULL`, `> 0`, `NULLIF` | 4-table `INNER JOIN` |
| `RPT-02` | Facility Net Recycling & Diversion Scorecard | `COUNT(DISTINCT)`, `SUM`, `GROUP BY`, `HAVING` | None | `WHERE`, `CASE`, scalar subquery, `COALESCE`, CTEs | `INNER JOIN`, 2x `LEFT OUTER JOIN` |
| `RPT-03` | Route Collection Efficiency & Payload | `COUNT(DISTINCT)`, `SUM`, `GROUP BY`, `HAVING` | None | `WHERE`, `CASE`, `<>`, CTE | 5-table `INNER JOIN`, `LEFT OUTER JOIN` |
| `RPT-04` | Planned vs. Actual Bin Pickup Gap Audit | None | `EXCEPT` | `WHERE` (and `NOT EXISTS` in optimized form) | 4-table `INNER JOIN` (two branches) |
| `RPT-05` | Hotspot Zones (Contamination & Complaints) | `SUM`, `COUNT`, `GROUP BY`, `HAVING` | `INTERSECT` | `WHERE`, `> 20.0`, `>= 25` | 4-table `INNER JOIN`, 2-table `INNER JOIN` |
| `RPT-06` | Unified Critical Exception Feed | `MAX` (in correlated subquery) | `UNION` (`UNION ALL` in optimized form) | `WHERE`, `IN`, `OR`, `EXISTS`, correlated `MAX` | 2-table `INNER JOIN` (two branches) |
| `RPT-07` | Underperforming Trucks & Drivers vs. Fleet | `COUNT`, `SUM`, `GROUP BY`, `HAVING` | None | `CASE`, `IN`, nested aggregate subquery | 5-table `INNER JOIN` (subtype join) |
| `RPT-08` | Eligible Hazardous-Certified Fleet | None | None | `WHERE`, `IN`, `EXISTS`, `NOT EXISTS`, date filter | `INNER JOIN`, `CROSS JOIN` |
| `RPT-09` | Citizen 311 SLA Compliance & Bottlenecks | `COUNT`, `SUM`, `AVG`, `MAX`, `GROUP BY`, `HAVING` | None | `CASE`, `IS NOT NULL`, CTE | `INNER JOIN`, `LEFT OUTER JOIN` |
| `RPT-10` | Security, OTP Anomaly & Audit Summary | `COUNT`, `SUM`, `MAX`, `GROUP BY`, `HAVING` | None | `WHERE`, `CASE`, `COALESCE`, 2x CTEs | `INNER JOIN`, 2x `LEFT OUTER JOIN` |

### 1.2 Database Scale: Live Seeded Catalog vs. Projected 1-Year Production Volume

Query optimization decisions depend on data volume. The table below contrasts the actual catalog row and data-page counts measured in the local seeded `WasteManagementDB` instance (queried from `sys.tables`, `sys.partitions`, and `sys.allocation_units`) against a 1-year municipal production projection. The 1-year figures are planning estimates used to evaluate scalability, whereas the seeded figures are direct measurements.

| Table Name | Seeded Rows (Measured) | Seeded Data Pages (Measured) | Projected 1-Year Rows (Estimate) | Role in Reporting Workload |
| --- | ---: | ---: | ---: | --- |
| `zone` | 4 | 2 | 40 | Small master dimension |
| `collection_route` | 5 | 2 | 320 | Small operational dimension |
| `waste_stream` | 5 | 2 | 10 | Small lookup table |
| `waste_code` | 5 | 2 | 30 | Small regulatory lookup table |
| `recycling_center` | 3 | 2 | 12 | Small facility dimension |
| `truck` | 9 | 2 | 250 | Small fleet dimension |
| `employee` | 8 | 2 | 600 | Staff supertype |
| `driver` | 3 | 2 | 400 | Staff subtype |
| `smart_bin` | 26 | 2 | 12,000 | Medium asset table |
| `route_bin_stop` | 6 | 2 | 18,000 | Route-to-bin junction table |
| `processing_batch` | 7 | 2 | 6,000 | Facility batch header |
| `collection_trip` | 23 | 2 | 78,000 | High-growth operational fact |
| `intake_load` | 16 | 2 | 95,000 | High-growth weighbridge fact |
| `processed_material_output` | 16 | 2 | 24,000 | Facility sorting output fact |
| `service_request` | 41 | 4 | 45,000 | Citizen 311 request fact |
| `request_status_history` | 81 | 4 | 180,000 | Status audit trail |
| `trip_bin_pickup` | 44 | 2 | 2,800,000 | Highest-volume operational fact |
| `bin_sensor_reading` | 63 | 2 | 15,000,000 | Highest-volume telemetry fact |
| `otp_verification` | 12 | 2 | 120,000 | Authentication challenge log |
| `audit_log` | 207 | 6 | 1,200,000 | System-wide audit trail |

---

## 2. Relational Algebra Notation and Optimization Methodology

### 2.1 Relational Algebra Notation

Every Relational Algebra expression in this report uses standard Elmasri & Navathe notation.

| Symbol | Meaning |
| --- | --- |
| $\sigma_{p}(R)$ | Selection: rows of relation $R$ satisfying predicate $p$ |
| $\pi_{A}(R)$ | Projection: columns $A$ retained from relation $R$ |
| $R \bowtie_{c} S$ | Inner equi-join (theta-join) on condition $c$ |
| $R \mathbin{\text{⟕}}_{c} S$ | Left outer join on condition $c$ |
| $R \times S$ | Cartesian product |
| $R \ltimes_{c} S$ | Left semi-join (equivalent to `EXISTS`) |
| $R \triangleright_{c} S$ | Left anti-join (equivalent to `NOT EXISTS`) |
| $R - S$, $R \cap S$, $R \cup S$ | Set difference (`EXCEPT`), intersection (`INTERSECT`), and union (`UNION`) |
| ${}_{G}\mathcal{F}_{A}(R)$ | Grouping by attributes $G$ with aggregate functions $A$ |
| $\tau_{O}(R)$ | Sorting by order specification $O$ |
| $\rho_{X}(R)$ | Renaming relation $R$ (or a derived CTE) to alias $X$ |

### 2.2 Relation Symbol Legend

Short relation aliases appear inside algebraic expressions to keep formulas readable. Each alias maps directly to its table in `dbo`:

| Alias | Table (`dbo.*`) | Alias | Table (`dbo.*`) |
| --- | --- | --- | --- |
| $Z$ | `zone` | $SB$ | `smart_bin` |
| $CR$ | `collection_route` | $RBS$ | `route_bin_stop` |
| $CT$ | `collection_trip` | $TBP$ | `trip_bin_pickup` |
| $IL$ | `intake_load` | $BSR$ | `bin_sensor_reading` |
| $RC$ | `recycling_center` | $SR$ | `service_request` |
| $PB$ | `processing_batch` | $RSH$ | `request_status_history` |
| $PMO$ | `processed_material_output` | $UA$ | `user_account` |
| $WS$ | `waste_stream` | $R$ | `role` |
| $WC$ | `waste_code` | $OV$ | `otp_verification` |
| $T$ | `truck` | $AL$ | `audit_log` |
| $TSC$ | `truck_stream_compatibility` | $D$ | `driver` |
| $E$ | `employee` | | |

### 2.3 Elmasri & Navathe Chapters 18–19 Method Summary

1. **Heuristic Algebraic Transformation (Chapter 19.1):**
   - Split conjunctive selections ($\sigma_{c_1 \land c_2}$) into individual selections so each predicate can be pushed as close to its base table as possible.
   - Push selections down the query tree before joins and aggregations to shrink intermediate row counts.
   - Reorder joins so the most restrictive relations (smallest post-selection cardinality) are joined first, avoiding unnecessary Cartesian products.
   - Push projections down the tree, keeping only join keys, grouping keys, and output columns to reduce tuple width and memory footprint.
   - Pre-aggregate child fact tables before joining sibling 1:N branches (`RPT-02`, `RPT-09`, `RPT-10`) to prevent $N \times M$ fan-out.
   - Replace correlated subqueries and redundant duplicate-eliminating set operators with single-pass CTEs, semi-joins, anti-joins, or `UNION ALL` when branch outputs are provably disjoint.
2. **Physical Access Paths and Indexes (Chapter 18):**
   - **Selection algorithms:** Table scan (`S1`) for small tables or non-sargable predicates; B+-tree primary/secondary index seek (`S3`, `S4`, `S6`) when a sargable equality or range predicate matches the leading index key.
   - **Join algorithms:** Nested-Loop Join (`J1`) when the outer input is small and the inner table has an index on the join key; Hash Join (`J4`) or Sort-Merge Join (`J3`) when both inputs are large.
   - **Existing reporting indexes in `database/02_constraints_indexes/04_indexes.sql`:**
     - `ix_smart_bin_zone_stream_status` on `smart_bin (zone_id, waste_stream_id, status) INCLUDE (bin_code, current_fill_pct, last_reading_at) WHERE deleted_at IS NULL`
     - `ix_collection_trip_route_status_date` on `collection_trip (route_id, trip_status, trip_date) INCLUDE (truck_id, driver_id, total_collected_kg)`
     - `ix_intake_load_center_batch` on `intake_load (center_id, batch_id) INCLUDE (trip_id, net_weight_kg, rejected_weight_kg, accepted_weight_kg, contamination_pct, inspection_decision)`
     - `ix_intake_load_trip_id` on `intake_load (trip_id) INCLUDE (net_weight_kg, accepted_weight_kg, rejected_weight_kg)`
     - `ix_service_request_status_sla` on `service_request (status, is_escalated, sla_due_at) INCLUDE (zone_id, priority, category, submitted_at, resolved_at, is_sla_met)`
     - `ix_audit_log_user_logged_at` on `audit_log (user_account_id, logged_at) INCLUDE (table_name, action, record_pk)`
   - **Verification on SQL Server:** Every worked rewrite was tested against `WasteManagementDB` using `SET STATISTICS IO ON` and `SET SHOWPLAN_TEXT ON` to verify both logical page reads and physical plan operators.

---

## 3. Detailed Query Optimization Case Studies

Five queries (`RPT-01`, `RPT-02`, `RPT-04`, `RPT-06`, and `RPT-08`) illustrate the primary optimization patterns in this system: predicate pushdown from `HAVING` to `WHERE`, fan-out prevention via pre-aggregation, `EXCEPT` to `NOT EXISTS` anti-join conversion, correlated `MAX` decorrelation with `UNION ALL`, and sargable date predicates paired with covering index design.

---

### 3.1 RPT-01: Zone-Wise Waste Generation and Per-Capita Statistics

**Problem Identified:**
In `database/06_reports_dql/rpt_01.sql`, the soft-delete filter `z.deleted_at IS NULL` is placed inside the `HAVING` clause instead of `WHERE`, which also forces `z.deleted_at` to be included in the `GROUP BY` key list. In canonical Relational Algebra, soft-deleted zones pass through all three inner joins and the aggregation before being discarded.

**Canonical Relational Algebra (Before):**
$$
\tau_{\text{total\_collected\_kg DESC}}\Big(
  \sigma_{z.\text{deleted\_at IS NULL} \land \text{SUM}(il.\text{net\_weight\_kg}) > 0}\big(
    {}_{z.\text{zone\_id},\, z.\text{code},\, z.\text{name},\, z.\text{population},\, z.\text{deleted\_at}}\mathcal{F}_{A}(
      Z \bowtie_{\text{zone\_id}} \sigma_{\text{deleted\_at IS NULL}}(CR) \bowtie_{\text{route\_id}} CT \bowtie_{\text{trip\_id}} IL
    )
  \big)
\Big)
$$

**Optimized Relational Algebra (After):**
$$
\tau_{\text{total\_collected\_kg DESC}}\Big(
  \sigma_{\text{SUM}(il.\text{net\_weight\_kg}) > 0}\big(
    {}_{z.\text{zone\_id},\, z.\text{code},\, z.\text{name},\, z.\text{population}}\mathcal{F}_{A}(
      \pi_{\text{zone\_id},\,\text{code},\,\text{name},\,\text{population}}(\sigma_{\text{deleted\_at IS NULL}}(Z))
      \bowtie_{\text{zone\_id}} \pi_{\text{route\_id},\,\text{zone\_id}}(\sigma_{\text{deleted\_at IS NULL}}(CR))
      \bowtie_{\text{route\_id}} \pi_{\text{trip\_id},\,\text{route\_id}}(CT)
      \bowtie_{\text{trip\_id}} \pi_{\text{trip\_id},\,\text{net\_weight\_kg},\,\text{accepted\_weight\_kg},\,\text{rejected\_weight\_kg}}(IL)
    )
  \big)
\Big)
$$
where $A = \{\text{COUNT(DISTINCT } ct.\text{trip\_id)},\, \text{SUM}(il.\text{net\_weight\_kg}),\, \text{SUM}(il.\text{accepted\_weight\_kg}),\, \text{SUM}(il.\text{rejected\_weight\_kg})\}$.

**Canonical vs. Optimized Query Trees:**

```mermaid
flowchart TD
  subgraph Canonical["Canonical Query Tree (Before)"]
    C1["Sort: total_collected_kg DESC"]
    C2["Select (HAVING): z.deleted_at IS NULL AND SUM(net_weight_kg) > 0"]
    C3["Group & Aggregate by zone_id, code, name, population, deleted_at"]
    C4["Inner Join on trip_id"]
    C5["Inner Join on route_id"]
    C6["Inner Join on zone_id"]
    C7["zone (Z)"]
    C8["Select: cr.deleted_at IS NULL on collection_route"]
    C9["collection_trip (CT)"]
    C10["intake_load (IL)"]
    C1 --> C2 --> C3 --> C4
    C4 --> C5
    C4 --> C10
    C5 --> C6
    C5 --> C9
    C6 --> C7
    C6 --> C8
  end

  subgraph Optimized["Optimized Query Tree (After)"]
    O1["Sort: total_collected_kg DESC"]
    O2["Select (HAVING): SUM(net_weight_kg) > 0"]
    O3["Group & Aggregate by zone_id, code, name, population"]
    O4["Inner Join on trip_id (ix_intake_load_trip_id)"]
    O5["Inner Join on route_id (ix_collection_trip_route_status_date)"]
    O6["Inner Join on zone_id"]
    O7["Project + Select: z.deleted_at IS NULL on zone"]
    O8["Project + Select: cr.deleted_at IS NULL on collection_route"]
    O9["Project: trip_id, route_id on collection_trip"]
    O10["Project: trip_id, weights on intake_load"]
    O1 --> O2 --> O3 --> O4
    O4 --> O5
    O4 --> O10
    O5 --> O6
    O5 --> O9
    O6 --> O7
    O6 --> O8
  end
```

**Optimized SQL Rewrite:**

```sql
SELECT
    z.zone_id,
    z.code                                                              AS zone_code,
    z.name                                                              AS zone_name,
    z.population,
    COUNT(DISTINCT ct.trip_id)                                          AS completed_trips,
    SUM(il.net_weight_kg)                                               AS total_collected_kg,
    SUM(il.accepted_weight_kg)                                          AS total_accepted_kg,
    SUM(il.rejected_weight_kg)                                          AS total_rejected_kg,
    CAST(
        SUM(il.rejected_weight_kg) * 100.0 / NULLIF(SUM(il.net_weight_kg), 0)
        AS DECIMAL(5, 2)
    )                                                                   AS rejection_rate_pct,
    CAST(
        SUM(il.net_weight_kg) / NULLIF(CAST(z.population AS DECIMAL(18, 2)), 0)
        AS DECIMAL(10, 4)
    )                                                                   AS kg_per_capita
FROM dbo.zone AS z
INNER JOIN dbo.collection_route AS cr
    ON cr.zone_id = z.zone_id
   AND cr.deleted_at IS NULL
INNER JOIN dbo.collection_trip AS ct
    ON ct.route_id = cr.route_id
INNER JOIN dbo.intake_load AS il
    ON il.trip_id = ct.trip_id
WHERE z.deleted_at IS NULL
GROUP BY z.zone_id, z.code, z.name, z.population
HAVING SUM(il.net_weight_kg) > 0
ORDER BY total_collected_kg DESC;
```

**Physical Access Path and Live SQL Server Verification:**
- Existing covering indexes `ix_collection_trip_route_status_date` (leading key `route_id`) and `ix_intake_load_trip_id` (`(trip_id) INCLUDE (net_weight_kg, accepted_weight_kg, rejected_weight_kg)`) satisfy both large joins without table lookups on `intake_load`.
- On `WasteManagementDB`, `SET STATISTICS IO ON` reports **112 total logical reads** for both versions (`intake_load`: 46, `Worktable`: 44, `collection_trip`: 10, `zone`: 10, `collection_route`: 2). SQL Server's algebraic optimizer automatically pushes the non-aggregate `HAVING` predicate `z.deleted_at IS NULL` down to `zone`. Moving it into `WHERE` removes `z.deleted_at` from `GROUP BY` and ensures the optimization is explicit in the SQL rather than dependent on engine-specific rewrite rules.

---

### 3.2 RPT-02: Facility Net Recycling, Diversion, and Residue Scorecard

**Optimization Already Applied in Design (Fan-Out Prevention):**
A processing batch (`processing_batch`) has a 1:N relationship with `intake_load` and an independent 1:N relationship with `processed_material_output`. Joining `processing_batch` directly to both child tables multiplies every intake load by every output row for the same batch ($N \times M$ fan-out), which both inflates `SUM` totals (producing wrong results) and expands intermediate join cardinality.

`RPT-02` avoids this problem by pre-aggregating both child tables into two CTEs (`batch_intake` and `batch_output`) grouped by `batch_id` before performing `LEFT OUTER JOIN` against `processing_batch`.

**Relational Algebra (Optimized Pre-Aggregated Form):**
$$
BI = {}_{\text{batch\_id}}\mathcal{F}_{\text{SUM}(\text{net}),\,\text{SUM}(\text{rej}),\,\text{SUM}(\text{acc})}\big(\sigma_{\text{batch\_id IS NOT NULL}}(IL)\big)
$$
$$
BO = {}_{\text{batch\_id}}\mathcal{F}_{\text{SUM}(\text{rec\_sale}),\,\text{SUM}(\text{compost}),\,\text{SUM}(\text{landfill})}(PMO)
$$
$$
\tau_{\text{recycled\_sale\_kg DESC}}\Big(
  \sigma_{\text{COUNT(DISTINCT batch\_id)} \ge 1}\big(
    {}_{\text{center\_id},\,\text{center\_code},\,\text{name},\,\text{center\_type}}\mathcal{F}_{A}(
      \sigma_{\text{deleted\_at IS NULL}}(RC) \bowtie_{\text{center\_id}} PB \mathbin{\text{⟕}}_{\text{batch\_id}} BI \mathbin{\text{⟕}}_{\text{batch\_id}} BO
    )
  \big)
\Big)
$$

**Additional Scalar Subquery Optimization:**
Inside the `SELECT` list, `RPT-02` computes citywide total intake using `(SELECT SUM(il2.net_weight_kg) FROM dbo.intake_load AS il2)`. SQL Server executes this uncorrelated scalar subquery once as a constant scan and reuses the scalar value across every facility row, and the existing covering index `ix_intake_load_trip_id` provides `net_weight_kg` from its leaf pages without scanning the clustered table.

---

### 3.3 RPT-04: Planned vs. Actual Bin Pickup Gap Audit

**Problem Identified:**
`database/06_reports_dql/rpt_04.sql` uses `EXCEPT` across two full 4-table joins (`collection_trip`, `collection_route`, `route_bin_stop`/`trip_bin_pickup`, and `smart_bin`). This forces the engine to join `collection_trip`, `collection_route`, and `smart_bin` twice and run a `Sort(DISTINCT)` operator to compute set difference across all four projected columns.

**Canonical Relational Algebra (Before, Set Difference):**
$$
\tau_{\text{trip\_id ASC},\,\text{bin\_id ASC}}\Big(
  \pi_{\text{trip\_id},\,\text{route\_code},\,\text{bin\_id},\,\text{bin\_code}}\big(\sigma_{\text{trip\_status}='COMPLETED'}(CT) \bowtie CR \bowtie RBS \bowtie SB\big)
  \;-\;
  \pi_{\text{trip\_id},\,\text{route\_code},\,\text{bin\_id},\,\text{bin\_code}}\big(\sigma_{\text{trip\_status}='COMPLETED'}(CT) \bowtie CR \bowtie TBP \bowtie SB\big)
\Big)
$$

**Optimized Relational Algebra (After, Left Anti-Join):**
Because `(trip_id, bin_id)` uniquely identifies each logged pickup in `trip_bin_pickup` (primary key `pk_trip_bin_pickup`), the second branch reduces to a single left anti-join ($\triangleright$) against `trip_bin_pickup` before joining `smart_bin`:
$$
\tau_{\text{trip\_id ASC},\,\text{bin\_id ASC}}\Big(
  \pi_{\text{trip\_id},\,\text{route\_code},\,\text{bin\_id},\,\text{bin\_code}}\big(
    \big((\sigma_{\text{trip\_status}='COMPLETED'}(CT) \bowtie_{\text{route\_id}} CR \bowtie_{\text{route\_id}} RBS) \triangleright_{\text{trip\_id},\,\text{bin\_id}} TBP\big) \bowtie_{\text{bin\_id}} SB
  \big)
\Big)
$$

**Canonical vs. Optimized Query Trees:**

```mermaid
flowchart TD
  subgraph Canonical["Canonical Query Tree (EXCEPT - 2x 4-Table Joins)"]
    C1["Sort: trip_id ASC, bin_id ASC"]
    C2["Set Difference (EXCEPT + Sort DISTINCT)"]
    C3["Left Branch: CT JOIN CR JOIN RBS JOIN SB (trip_status = COMPLETED)"]
    C4["Right Branch: CT JOIN CR JOIN TBP JOIN SB (trip_status = COMPLETED)"]
    C1 --> C2
    C2 --> C3
    C2 --> C4
  end

  subgraph Optimized["Optimized Query Tree (NOT EXISTS Anti-Join)"]
    O1["Sort: trip_id ASC, bin_id ASC"]
    O2["Inner Join on bin_id (PK Seek on smart_bin for gap rows only)"]
    O3["Left Anti-Semi Join on (trip_id, bin_id)"]
    O4["Inner Join on route_id: Select(trip_status = COMPLETED)(CT) JOIN CR JOIN RBS"]
    O5["Clustered Index Seek: trip_bin_pickup (pk_trip_bin_pickup)"]
    O6["smart_bin (SB)"]
    O1 --> O2
    O2 --> O3
    O2 --> O6
    O3 --> O4
    O3 --> O5
  end
```

**Optimized SQL Rewrite:**

```sql
SELECT
    ct.trip_id,
    cr.route_code,
    rbs.bin_id,
    sb.bin_code
FROM dbo.collection_trip AS ct
INNER JOIN dbo.collection_route AS cr
    ON cr.route_id = ct.route_id
INNER JOIN dbo.route_bin_stop AS rbs
    ON rbs.route_id = cr.route_id
INNER JOIN dbo.smart_bin AS sb
    ON sb.bin_id = rbs.bin_id
WHERE ct.trip_status = N'COMPLETED'
  AND NOT EXISTS (
      SELECT 1
      FROM dbo.trip_bin_pickup AS tbp
      WHERE tbp.trip_id = ct.trip_id
        AND tbp.bin_id = rbs.bin_id
  )
ORDER BY ct.trip_id ASC, rbs.bin_id ASC;
```

**Verified Live SQL Server `STATISTICS IO` and `SHOWPLAN_TEXT` Comparison:**

| Metric / Table | Before (`EXCEPT`) | After (`NOT EXISTS`) | Change |
| --- | ---: | ---: | --- |
| `collection_trip` logical reads | 66 (33 scans) | 2 (1 scan) | **-97.0%** |
| `smart_bin` logical reads | 66 | 6 | **-90.9%** (fetched only for the 3 gap rows) |
| `collection_route` logical reads | 56 (2 scans) | 43 (1 scan) | **-23.2%** |
| `trip_bin_pickup` logical reads | 54 | 54 | Unchanged (PK seek) |
| `route_bin_stop` logical reads | 10 (5 scans) | 42 (21 scans) | +32 (outer-driven seeks) |
| **Total Logical Reads** | **252** | **147** | **-41.7% total I/O** |
| Plan Structure (`SHOWPLAN_TEXT`) | `Sort(DISTINCT)` + duplicate `CR`, `CT`, `SB` joins | Single `Nested Loops(Left Anti Semi Join)` + late `SB` PK seek | Eliminates duplicate joins and `DISTINCT` sort |

Both versions return the exact same 3 gap rows. If soft-deleted bins must also be excluded from gap audits, `AND sb.deleted_at IS NULL` can be added to `WHERE`.

---

### 3.4 RPT-06: Unified Critical Exception Feed

**Problems Identified:**
`database/06_reports_dql/rpt_06.sql` has two distinct performance bottlenecks:
1. **Correlated nested `MAX` subquery inside `EXISTS`:** For every active `smart_bin` that is not already `OVERFLOWING`, the query probes `bin_sensor_reading` to find `MAX(reading_at)` for that bin and checks `is_tilted = 1`. At 15 million telemetry rows, repeated correlated probes become prohibitive.
2. **`UNION` instead of `UNION ALL`:** Branch 1 emits constant `exception_source = N'SMART_BIN'`, and Branch 2 emits constant `exception_source = N'SERVICE_REQUEST'`. Because the two branches are provably disjoint, `UNION` wastes CPU and memory sorting or hashing the combined result to eliminate duplicates that cannot exist.

**Optimized SQL Rewrite (Single-Pass Window CTE + `UNION ALL`):**

```sql
WITH latest_reading AS (
    SELECT
        bsr.bin_id,
        bsr.is_tilted,
        ROW_NUMBER() OVER (
            PARTITION BY bsr.bin_id
            ORDER BY bsr.reading_at DESC
        ) AS rn
    FROM dbo.bin_sensor_reading AS bsr
)
SELECT
    N'SMART_BIN'                                AS exception_source,
    CAST(sb.bin_id AS NVARCHAR(20))             AS entity_ref,
    z.code                                      AS zone_code,
    sb.status                                   AS severity_status,
    CONCAT(N'Fill ', sb.current_fill_pct, N'%') AS detail_summary,
    sb.last_reading_at                          AS event_at
FROM dbo.smart_bin AS sb
INNER JOIN dbo.zone AS z
    ON z.zone_id = sb.zone_id
LEFT OUTER JOIN latest_reading AS lr
    ON lr.bin_id = sb.bin_id
   AND lr.rn = 1
WHERE sb.deleted_at IS NULL
  AND (sb.status = N'OVERFLOWING' OR lr.is_tilted = 1)

UNION ALL

SELECT
    N'SERVICE_REQUEST'                          AS exception_source,
    sr.request_code                             AS entity_ref,
    z.code                                      AS zone_code,
    sr.priority                                 AS severity_status,
    COALESCE(sr.description, sr.category)       AS detail_summary,
    sr.submitted_at                             AS event_at
FROM dbo.service_request AS sr
INNER JOIN dbo.zone AS z
    ON z.zone_id = sr.zone_id
WHERE sr.status IN (N'OPEN', N'ASSIGNED', N'IN_PROGRESS', N'ON_HOLD')
  AND (sr.priority = N'P1_URGENT' OR sr.is_escalated = 1)
ORDER BY event_at DESC;
```

**Verified Live SQL Server `STATISTICS IO` and `SHOWPLAN_TEXT` Comparison:**

| Metric / Table | Before (`EXISTS` + `MAX` + `UNION`) | After (`ROW_NUMBER` CTE + `UNION ALL`) | Change |
| --- | ---: | ---: | --- |
| `bin_sensor_reading` scans | 23 | 1 | **-95.7% scans** |
| `bin_sensor_reading` logical reads | 92 | 2 | **-97.8% reads** |
| `zone` logical reads | 54 | 54 | Unchanged |
| `service_request` logical reads | 4 | 4 | Unchanged |
| `smart_bin` logical reads | 2 | 2 | Unchanged |
| **Total Logical Reads** | **152** | **62** | **-59.2% total I/O** |
| Plan Set Operator (`SHOWPLAN_TEXT`) | Deduplicating `Union` | Streaming `Concatenation` | Eliminates duplicate check |

Both versions return the exact same 4 exception rows. At 1-year scale (15 million `bin_sensor_reading` rows), adding a supporting index `CREATE NONCLUSTERED INDEX ix_bsr_bin_reading_at ON dbo.bin_sensor_reading (bin_id, reading_at DESC) INCLUDE (is_tilted);` removes the sort inside `latest_reading`.

---

### 3.5 RPT-08: Eligible Hazardous-Certified Fleet with Zero Rejections

**Problems Identified:**
1. **Non-sargable date predicate:** `DATEDIFF(DAY, il.weighed_at, SYSUTCDATETIME()) <= 90` wraps column `il.weighed_at` inside a function call, preventing SQL Server from using any B+-tree index range seek on `weighed_at`.
2. **Missing supporting index in `04_indexes.sql`:** Even after rewriting the predicate to a sargable range (`il.weighed_at >= DATEADD(DAY, -90, SYSUTCDATETIME())`), `database/02_constraints_indexes/04_indexes.sql` currently indexes `intake_load` only on `(trip_id)` and `(center_id, batch_id)`. Neither index contains `weighed_at`, so SQL Server must still scan or lookup `intake_load` until a composite index is added.
3. **Late Cartesian product ordering:** `CROSS JOIN dbo.driver` must execute only after filtering `truck`, `waste_stream`, `waste_code`, `driver`, and `employee` independently.

**Canonical vs. Optimized Query Trees:**

```mermaid
flowchart TD
  subgraph Canonical["Canonical Query Tree (Before)"]
    C1["Sort: truck_id ASC, driver_id ASC"]
    C2["Select: deleted_at IS NULL, status, hazmat, license, EXISTS, NOT EXISTS(DATEDIFF)"]
    C3["Inner Join: employee (E)"]
    C4["Cross Join: driver (D)"]
    C5["Inner Join: truck (T) JOIN truck_stream_compatibility (TSC) JOIN waste_stream (WS)"]
    C1 --> C2 --> C3
    C3 --> C4
    C3 --> E1["employee (E)"]
    C4 --> C5
    C4 --> D1["driver (D)"]
  end

  subgraph Optimized["Optimized Query Tree (After)"]
    O1["Sort: truck_id ASC, driver_id ASC"]
    O2["Cross Join (Filtered Eligible Trucks x Eligible Drivers)"]
    O3["Left Anti-Join (Sargable weighed_at >= NOW - 90d): CT JOIN IL"]
    O4["Filtered Trucks: Select(ACTIVE)(T) JOIN TSC JOIN (Select(hazmat)(WS) Semi-Join Select(hazardous)(WC))"]
    O5["Filtered Drivers: Select(hazmat AND valid_license)(D) JOIN Select(active)(E)"]
    O1 --> O2
    O2 --> O3
    O2 --> O5
    O3 --> O4
    O3 --> O6["CT JOIN IL (ix_intake_load_trip_decision_weighed)"]
  end
```

**Optimized SQL Rewrite (Sargable Predicate):**

```sql
  AND NOT EXISTS (
      SELECT 1
      FROM dbo.collection_trip AS ct
      INNER JOIN dbo.intake_load AS il
          ON il.trip_id = ct.trip_id
      WHERE ct.truck_id = t.truck_id
        AND il.inspection_decision = N'FULL_REJECT'
        AND il.weighed_at >= DATEADD(DAY, -90, SYSUTCDATETIME())
  )
```

**Required Supporting Index for Production Scale:**

```sql
CREATE NONCLUSTERED INDEX ix_intake_load_trip_decision_weighed
    ON dbo.intake_load (trip_id, inspection_decision, weighed_at);
```

**Live SQL Server Verification:**
On `WasteManagementDB` without the new index, both Before and After report **90 total logical reads** (`intake_load`: 5 reads) because `intake_load` occupies only 2 data pages and has no index on `weighed_at`. Rewriting `DATEDIFF` to `DATEADD` makes the predicate sargable, and pairing it with `ix_intake_load_trip_decision_weighed` enables an index range seek (`S4`/`S6`) as `intake_load` grows toward 95,000 rows.

---

## 4. Complete Report Catalog: SQL, Relational Algebra, and Verified Outputs (RPT-01 to RPT-10)

Every query below is copied verbatim from `database/06_reports_dql/rpt_01.sql` through `rpt_10.sql`, paired with its Relational Algebra expression, optimization note, and actual output returned by `WasteManagementDB`.

The screenshots below show the DataGrip result panes from a live run on SQL Server. The [printable output appendix](R4-output-screenshots.pdf) collects all ten figures.

---

### RPT-01: Zone-Wise Waste Generation and Per-Capita Statistics

- **Purpose:** Summarize completed trips, total collected/accepted/rejected tonnage, rejection rate, and per-capita waste generation per active zone.
- **Optimization Note:** Move `z.deleted_at IS NULL` from `HAVING` to `WHERE` and drop `z.deleted_at` from `GROUP BY` (see Section 3.1).

**SQL (`database/06_reports_dql/rpt_01.sql`):**

```sql
SELECT
    z.zone_id,
    z.code                                                              AS zone_code,
    z.name                                                              AS zone_name,
    z.population,
    COUNT(DISTINCT ct.trip_id)                                          AS completed_trips,
    SUM(il.net_weight_kg)                                               AS total_collected_kg,
    SUM(il.accepted_weight_kg)                                          AS total_accepted_kg,
    SUM(il.rejected_weight_kg)                                          AS total_rejected_kg,
    CAST(
        SUM(il.rejected_weight_kg) * 100.0 / NULLIF(SUM(il.net_weight_kg), 0)
        AS DECIMAL(5, 2)
    )                                                                   AS rejection_rate_pct,
    CAST(
        SUM(il.net_weight_kg) / NULLIF(CAST(z.population AS DECIMAL(18, 2)), 0)
        AS DECIMAL(10, 4)
    )                                                                   AS kg_per_capita
FROM dbo.zone AS z
INNER JOIN dbo.collection_route AS cr
    ON cr.zone_id = z.zone_id
   AND cr.deleted_at IS NULL
INNER JOIN dbo.collection_trip AS ct
    ON ct.route_id = cr.route_id
INNER JOIN dbo.intake_load AS il
    ON il.trip_id = ct.trip_id
GROUP BY z.zone_id, z.code, z.name, z.population, z.deleted_at
HAVING z.deleted_at IS NULL
   AND SUM(il.net_weight_kg) > 0
ORDER BY total_collected_kg DESC;
```

**Relational Algebra:**
$$
\tau_{\text{total\_collected\_kg DESC}}\Big(
  \sigma_{\text{SUM}(il.\text{net\_weight\_kg}) > 0}\big(
    {}_{z.\text{zone\_id},\, z.\text{code},\, z.\text{name},\, z.\text{population}}\mathcal{F}_{A}(
      \sigma_{\text{deleted\_at IS NULL}}(Z)
      \bowtie_{z.\text{zone\_id}=cr.\text{zone\_id}}
      \sigma_{\text{deleted\_at IS NULL}}(CR)
      \bowtie_{cr.\text{route\_id}=ct.\text{route\_id}}
      CT
      \bowtie_{ct.\text{trip\_id}=il.\text{trip\_id}}
      IL
    )
  \big)
\Big)
$$
where $A$ computes `COUNT(DISTINCT ct.trip_id)`, `SUM(il.net_weight_kg)`, `SUM(il.accepted_weight_kg)`, `SUM(il.rejected_weight_kg)`, `rejection_rate_pct`, and `kg_per_capita`.

**Verified Output (`WasteManagementDB`, 2 rows):**

| zone_id | zone_code | zone_name | population | completed_trips | total_collected_kg | total_accepted_kg | total_rejected_kg | rejection_rate_pct | kg_per_capita |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | ALX-DWN | Downtown Mansheya | 145000 | 7 | 20350.00 | 19950.00 | 400.00 | 1.97 | 0.1403 |
| 2 | ALX-SMH | Smouha | 210000 | 9 | 17070.00 | 11750.00 | 5320.00 | 31.17 | 0.0813 |

![RPT-01 DataGrip result grid, 2 rows](results/RPT-01.png)

*Downtown Mansheya collected 20,350 kg across seven trips.*


---

### RPT-02: Facility Net Recycling, Diversion, and Residue Scorecard

- **Purpose:** Report per-facility inbound intake, recycled sale, composting, landfill residue, citywide recycling share, and processing recovery rate without $N \times M$ join fan-out.
- **Optimization Note:** Pre-aggregates `intake_load` and `processed_material_output` by `batch_id` before outer joining (see Section 3.2).

**SQL (`database/06_reports_dql/rpt_02.sql`):**

```sql
WITH batch_intake AS (
    SELECT
        il.batch_id,
        SUM(il.net_weight_kg)       AS batch_net_kg,
        SUM(il.rejected_weight_kg)  AS batch_rejected_kg,
        SUM(il.accepted_weight_kg)  AS batch_accepted_kg
    FROM dbo.intake_load AS il
    WHERE il.batch_id IS NOT NULL
    GROUP BY il.batch_id
),
batch_output AS (
    SELECT
        pmo.batch_id,
        SUM(CASE WHEN pmo.disposition_type = N'RECYCLED_SALE'    THEN pmo.output_weight_kg ELSE 0.00 END) AS recycled_sale_kg,
        SUM(CASE WHEN pmo.disposition_type = N'COMPOSTING'       THEN pmo.output_weight_kg ELSE 0.00 END) AS composting_kg,
        SUM(CASE WHEN pmo.disposition_type = N'LANDFILL_RESIDUE' THEN pmo.output_weight_kg ELSE 0.00 END) AS landfill_residue_kg
    FROM dbo.processed_material_output AS pmo
    GROUP BY pmo.batch_id
)
SELECT
    rc.center_id,
    rc.center_code,
    rc.name                                                             AS center_name,
    rc.center_type,
    COUNT(DISTINCT pb.batch_id)                                         AS total_batches,
    COALESCE(SUM(bi.batch_net_kg), 0.00)                                AS total_inbound_net_kg,
    COALESCE(SUM(bi.batch_accepted_kg), 0.00)                           AS total_accepted_kg,
    COALESCE(SUM(bo.recycled_sale_kg), 0.00)                            AS recycled_sale_kg,
    COALESCE(SUM(bo.composting_kg), 0.00)                               AS composting_kg,
    COALESCE(SUM(bo.landfill_residue_kg), 0.00)                         AS landfill_residue_kg,
    CAST(
        COALESCE(SUM(bo.recycled_sale_kg), 0.00) * 100.0
        / NULLIF((SELECT SUM(il2.net_weight_kg) FROM dbo.intake_load AS il2), 0)
        AS DECIMAL(5, 2)
    )                                                                   AS share_of_city_recycling_pct,
    CAST(
        (COALESCE(SUM(bo.recycled_sale_kg), 0.00) + COALESCE(SUM(bo.composting_kg), 0.00)) * 100.0
        / NULLIF(SUM(bi.batch_accepted_kg), 0)
        AS DECIMAL(5, 2)
    )                                                                   AS processing_recovery_rate_pct
FROM dbo.recycling_center AS rc
INNER JOIN dbo.processing_batch AS pb
    ON pb.center_id = rc.center_id
LEFT OUTER JOIN batch_intake AS bi
    ON bi.batch_id = pb.batch_id
LEFT OUTER JOIN batch_output AS bo
    ON bo.batch_id = pb.batch_id
WHERE rc.deleted_at IS NULL
GROUP BY rc.center_id, rc.center_code, rc.name, rc.center_type
HAVING COUNT(DISTINCT pb.batch_id) >= 1
ORDER BY recycled_sale_kg DESC;
```

**Relational Algebra:**
$$
BI = {}_{\text{batch\_id}}\mathcal{F}_{\text{SUM}(\text{net}),\,\text{SUM}(\text{rej}),\,\text{SUM}(\text{acc})}(\sigma_{\text{batch\_id IS NOT NULL}}(IL))
$$
$$
BO = {}_{\text{batch\_id}}\mathcal{F}_{\text{SUM}(\text{rec\_sale}),\,\text{SUM}(\text{compost}),\,\text{SUM}(\text{landfill})}(PMO)
$$
$$
\tau_{\text{recycled\_sale\_kg DESC}}\Big(
  \sigma_{\text{COUNT(DISTINCT batch\_id)} \ge 1}\big(
    {}_{\text{center\_id},\,\text{center\_code},\,\text{name},\,\text{center\_type}}\mathcal{F}_{A}(
      \sigma_{\text{deleted\_at IS NULL}}(RC) \bowtie_{\text{center\_id}} PB \mathbin{\text{⟕}}_{\text{batch\_id}} BI \mathbin{\text{⟕}}_{\text{batch\_id}} BO
    )
  \big)
\Big)
$$

**Verified Output (`WasteManagementDB`, 2 rows):**

| center_id | center_code | center_name | center_type | total_batches | total_inbound_net_kg | total_accepted_kg | recycled_sale_kg | composting_kg | landfill_residue_kg | share_of_city_recycling_pct | processing_recovery_rate_pct |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | RC-ALX-01 | Smouha Clean MRF | MRF_CLEAN | 4 | 19420.00 | 17950.00 | 15100.00 | 0.00 | 2000.00 | 40.35 | 84.12 |
| 2 | RC-ALX-02 | Montaza Composting Plant | COMPOST | 3 | 4950.00 | 4500.00 | 0.00 | 3600.00 | 550.00 | 0.00 | 80.00 |

![RPT-02 DataGrip result grid, 2 rows](results/RPT-02.png)

*Smouha Clean MRF recorded 15,100 kg of recycled output.*


---

### RPT-03: Route Collection Efficiency and Payload Utilization

- **Purpose:** Evaluate stop completion rate (excluding `SKIPPED_LOW_FILL` stops from the denominator) and truck payload utilization per active route.
- **Optimization Note:** Pre-aggregates `trip_bin_pickup` by `trip_id` before joining `collection_trip`. At 2.8 million `trip_bin_pickup` rows, adding a covering index `CREATE NONCLUSTERED INDEX ix_tbp_trip_outcome ON dbo.trip_bin_pickup (trip_id, outcome);` allows `trip_pickups` to be computed via a narrow index scan instead of scanning the full clustered table.

**SQL (`database/06_reports_dql/rpt_03.sql`):**

```sql
WITH trip_pickups AS (
    SELECT
        tbp.trip_id,
        SUM(CASE WHEN tbp.outcome = N'COLLECTED'        THEN 1 ELSE 0 END) AS collected_stops,
        SUM(CASE WHEN tbp.outcome <> N'SKIPPED_LOW_FILL' THEN 1 ELSE 0 END) AS eligible_stops
    FROM dbo.trip_bin_pickup AS tbp
    GROUP BY tbp.trip_id
)
SELECT
    cr.route_id,
    cr.route_code,
    cr.route_name,
    z.code                                                              AS zone_code,
    ws.code                                                             AS stream_code,
    COUNT(DISTINCT ct.trip_id)                                          AS trip_count,
    COALESCE(SUM(tp.collected_stops), 0)                                AS collected_stops,
    COALESCE(SUM(tp.eligible_stops), 0)                                 AS eligible_stops,
    CAST(
        COALESCE(SUM(tp.collected_stops), 0) * 100.0
        / NULLIF(SUM(tp.eligible_stops), 0)
        AS DECIMAL(5, 2)
    )                                                                   AS completion_rate_pct,
    CAST(
        COALESCE(SUM(ct.total_collected_kg), 0.00) * 100.0
        / NULLIF(SUM(t.max_payload_kg), 0)
        AS DECIMAL(5, 2)
    )                                                                   AS payload_utilization_pct
FROM dbo.collection_route AS cr
INNER JOIN dbo.zone AS z
    ON z.zone_id = cr.zone_id
INNER JOIN dbo.waste_stream AS ws
    ON ws.waste_stream_id = cr.waste_stream_id
INNER JOIN dbo.collection_trip AS ct
    ON ct.route_id = cr.route_id
INNER JOIN dbo.truck AS t
    ON t.truck_id = ct.truck_id
LEFT OUTER JOIN trip_pickups AS tp
    ON tp.trip_id = ct.trip_id
WHERE cr.deleted_at IS NULL
GROUP BY cr.route_id, cr.route_code, cr.route_name, z.code, ws.code
HAVING COUNT(DISTINCT ct.trip_id) >= 1
ORDER BY completion_rate_pct DESC, route_code ASC;
```

**Relational Algebra:**
$$
TP = {}_{\text{trip\_id}}\mathcal{F}_{\text{collected\_stops},\,\text{eligible\_stops}}(TBP)
$$
$$
\tau_{\text{completion\_rate\_pct DESC},\,\text{route\_code ASC}}\Big(
  \sigma_{\text{COUNT(DISTINCT trip\_id)} \ge 1}\big(
    {}_{cr.\text{route\_id},\,cr.\text{route\_code},\,cr.\text{route\_name},\,z.\text{code},\,ws.\text{code}}\mathcal{F}_{A}(
      \sigma_{\text{deleted\_at IS NULL}}(CR) \bowtie_{\text{zone\_id}} Z \bowtie_{\text{waste\_stream\_id}} WS \bowtie_{\text{route\_id}} CT \bowtie_{\text{truck\_id}} T \mathbin{\text{⟕}}_{\text{trip\_id}} TP
    )
  \big)
\Big)
$$

**Verified Output (`WasteManagementDB`, 5 rows):**

| route_id | route_code | route_name | zone_code | stream_code | trip_count | collected_stops | eligible_stops | completion_rate_pct | payload_utilization_pct |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 5 | R-MNT-HAZ | Montaza Hazardous Pickup | ALX-MNT | HAZ | 3 | 4 | 4 | 100.00 | 8.94 |
| 1 | R-DWN-REC | Downtown Recyclables Loop | ALX-DWN | REC | 7 | 16 | 17 | 94.12 | 16.49 |
| 2 | R-DWN-GEN | Downtown General Morning | ALX-DWN | GEN | 3 | 5 | 6 | 83.33 | 28.91 |
| 4 | R-SMH-ORG | Smouha Organic Market Run | ALX-SMH | ORG | 4 | 5 | 6 | 83.33 | 15.49 |
| 3 | R-SMH-REC | Smouha Dry Recyclables | ALX-SMH | REC | 6 | 8 | 10 | 80.00 | 18.97 |

![RPT-03 DataGrip result grid, 5 rows](results/RPT-03.png)

*Five routes appear in the efficiency comparison, including Montaza Hazardous Pickup.*


---

### RPT-04: Planned vs. Actual Bin Pickup Gap Audit

- **Purpose:** Identify planned route stops (`route_bin_stop`) that have no corresponding logged pickup record (`trip_bin_pickup`) on completed trips.
- **Optimization Note:** Rewriting `EXCEPT` to `NOT EXISTS` reduces logical reads by 41.7% (252 to 147) and eliminates duplicate 4-table joins (see Section 3.3).

**SQL (`database/06_reports_dql/rpt_04.sql`):**

```sql
SELECT
    ct.trip_id,
    cr.route_code,
    rbs.bin_id,
    sb.bin_code
FROM dbo.collection_trip AS ct
INNER JOIN dbo.collection_route AS cr
    ON cr.route_id = ct.route_id
INNER JOIN dbo.route_bin_stop AS rbs
    ON rbs.route_id = cr.route_id
INNER JOIN dbo.smart_bin AS sb
    ON sb.bin_id = rbs.bin_id
WHERE ct.trip_status = N'COMPLETED'

EXCEPT

SELECT
    ct.trip_id,
    cr.route_code,
    tbp.bin_id,
    sb.bin_code
FROM dbo.collection_trip AS ct
INNER JOIN dbo.collection_route AS cr
    ON cr.route_id = ct.route_id
INNER JOIN dbo.trip_bin_pickup AS tbp
    ON tbp.trip_id = ct.trip_id
INNER JOIN dbo.smart_bin AS sb
    ON sb.bin_id = tbp.bin_id
WHERE ct.trip_status = N'COMPLETED'
ORDER BY trip_id ASC, bin_id ASC;
```

**Relational Algebra:**
$$
\tau_{\text{trip\_id ASC},\,\text{bin\_id ASC}}\Big(
  \pi_{\text{trip\_id},\,\text{route\_code},\,\text{bin\_id},\,\text{bin\_code}}\big(\sigma_{\text{trip\_status}='COMPLETED'}(CT) \bowtie CR \bowtie RBS \bowtie SB\big)
  \;-\;
  \pi_{\text{trip\_id},\,\text{route\_code},\,\text{bin\_id},\,\text{bin\_code}}\big(\sigma_{\text{trip\_status}='COMPLETED'}(CT) \bowtie CR \bowtie TBP \bowtie SB\big)
\Big)
$$

**Verified Output (`WasteManagementDB`, 3 rows):**

| trip_id | route_code | bin_id | bin_code |
| ---: | --- | ---: | --- |
| 22 | R-DWN-REC | 3 | BIN-DWN-0003 |
| 23 | R-DWN-REC | 3 | BIN-DWN-0003 |
| 24 | R-SMH-REC | 5 | BIN-SMH-0002 |

![RPT-04 DataGrip result grid, 3 rows](results/RPT-04.png)

*Trips 22 and 23 both lack a pickup record for BIN-DWN-0003.*


---

### RPT-05: Hotspot Zones: High Contamination and High Complaints

- **Purpose:** Identify active zones that simultaneously exceed a 20% inbound rejection rate and have at least 25 citizen service requests.
- **Optimization Note:** Both branches already push `z.deleted_at IS NULL` into `WHERE` and leverage `ix_collection_trip_route_status_date`, `ix_intake_load_trip_id`, and `ix_service_request_status_sla`. Grouping on `z.zone_id` first and joining `zone` once after the `INTERSECT` avoids repeating the `zone` join on both branches.

**SQL (`database/06_reports_dql/rpt_05.sql`):**

```sql
SELECT
    z.zone_id,
    z.code  AS zone_code,
    z.name  AS zone_name
FROM dbo.zone AS z
INNER JOIN dbo.collection_route AS cr
    ON cr.zone_id = z.zone_id
INNER JOIN dbo.collection_trip AS ct
    ON ct.route_id = cr.route_id
INNER JOIN dbo.intake_load AS il
    ON il.trip_id = ct.trip_id
WHERE z.deleted_at IS NULL
GROUP BY z.zone_id, z.code, z.name
HAVING SUM(il.rejected_weight_kg) * 100.0 / NULLIF(SUM(il.net_weight_kg), 0) > 20.0

INTERSECT

SELECT
    z.zone_id,
    z.code  AS zone_code,
    z.name  AS zone_name
FROM dbo.zone AS z
INNER JOIN dbo.service_request AS sr
    ON sr.zone_id = z.zone_id
WHERE z.deleted_at IS NULL
GROUP BY z.zone_id, z.code, z.name
HAVING COUNT(sr.request_id) >= 25
ORDER BY zone_id ASC;
```

**Relational Algebra:**
$$
B_1 = \pi_{\text{zone\_id},\,\text{code},\,\text{name}}\Big(
  \sigma_{\text{rej\_pct} > 20.0}\big(
    {}_{\text{zone\_id},\,\text{code},\,\text{name}}\mathcal{F}_{\text{SUM}(\text{rej}),\,\text{SUM}(\text{net})}(
      \sigma_{\text{deleted\_at IS NULL}}(Z) \bowtie_{\text{zone\_id}} CR \bowtie_{\text{route\_id}} CT \bowtie_{\text{trip\_id}} IL
    )
  \big)
\Big)
$$
$$
B_2 = \pi_{\text{zone\_id},\,\text{code},\,\text{name}}\Big(
  \sigma_{\text{COUNT}(\text{request\_id}) \ge 25}\big(
    {}_{\text{zone\_id},\,\text{code},\,\text{name}}\mathcal{F}_{\text{COUNT}(\text{request\_id})}(
      \sigma_{\text{deleted\_at IS NULL}}(Z) \bowtie_{\text{zone\_id}} SR
    )
  \big)
\Big)
$$
$$
\tau_{\text{zone\_id ASC}}(B_1 \cap B_2)
$$

**Verified Output (`WasteManagementDB`, 1 row):**

| zone_id | zone_code | zone_name |
|---:|---|---|
| 2 | ALX-SMH | Smouha |

![RPT-05 DataGrip result grid, 1 row](results/RPT-05.png)

*Smouha is the only zone meeting both hotspot conditions.*


---

### RPT-06: Unified Critical Exception Feed

- **Purpose:** Combine overflowing or currently tilted smart bins with open `P1_URGENT` or escalated citizen service requests into a single chronologically ordered feed.
- **Optimization Note:** Replacing the correlated `EXISTS` + `MAX` subquery with a single-pass `ROW_NUMBER()` CTE and changing `UNION` to `UNION ALL` reduces `bin_sensor_reading` reads by 97.8% and total reads by 59.2% (see Section 3.4).

**SQL (`database/06_reports_dql/rpt_06.sql`):**

```sql
SELECT
    N'SMART_BIN'                                AS exception_source,
    CAST(sb.bin_id AS NVARCHAR(20))             AS entity_ref,
    z.code                                      AS zone_code,
    sb.status                                   AS severity_status,
    CONCAT(N'Fill ', sb.current_fill_pct, N'%') AS detail_summary,
    sb.last_reading_at                          AS event_at
FROM dbo.smart_bin AS sb
INNER JOIN dbo.zone AS z
    ON z.zone_id = sb.zone_id
WHERE sb.deleted_at IS NULL
  AND (
      sb.status = N'OVERFLOWING'
      OR EXISTS (
          SELECT 1
          FROM dbo.bin_sensor_reading AS bsr
          WHERE bsr.bin_id = sb.bin_id
            AND bsr.is_tilted = 1
            AND bsr.reading_at = (
                SELECT MAX(bsr2.reading_at)
                FROM dbo.bin_sensor_reading AS bsr2
                WHERE bsr2.bin_id = sb.bin_id
            )
      )
  )

UNION

SELECT
    N'SERVICE_REQUEST'                          AS exception_source,
    sr.request_code                             AS entity_ref,
    z.code                                      AS zone_code,
    sr.priority                                 AS severity_status,
    COALESCE(sr.description, sr.category)       AS detail_summary,
    sr.submitted_at                             AS event_at
FROM dbo.service_request AS sr
INNER JOIN dbo.zone AS z
    ON z.zone_id = sr.zone_id
WHERE sr.status IN (N'OPEN', N'ASSIGNED', N'IN_PROGRESS', N'ON_HOLD')
  AND (sr.priority = N'P1_URGENT' OR sr.is_escalated = 1)
ORDER BY event_at DESC;
```

**Relational Algebra:**
$$
LR = {}_{\text{bin\_id}}\mathcal{F}_{\text{MAX}(\text{reading\_at}) \to \text{max\_at}}(BSR)
$$
$$
\text{TiltedBins} = \pi_{\text{bin\_id}}\big(\sigma_{\text{is\_tilted}=1}(BSR \bowtie_{\text{bin\_id} \land \text{reading\_at}=\text{max\_at}} LR)\big)
$$
$$
E_1 = \pi_{\text{'SMART\_BIN'},\,\text{bin\_id},\,z.\text{code},\,\text{status},\,\text{detail},\,\text{last\_reading\_at}}\Big(
  \sigma_{\text{status}='OVERFLOWING' \lor \text{bin\_id} \in \text{TiltedBins}}\big(\sigma_{\text{deleted\_at IS NULL}}(SB)\big) \bowtie_{\text{zone\_id}} Z
\Big)
$$
$$
E_2 = \pi_{\text{'SERVICE\_REQUEST'},\,\text{request\_code},\,z.\text{code},\,\text{priority},\,\text{detail},\,\text{submitted\_at}}\Big(
  \sigma_{\text{status} \in \{\text{OPEN, ASSIGNED, IN\_PROGRESS, ON\_HOLD}\} \land (\text{priority}='P1\_URGENT' \lor \text{is\_escalated}=1)}(SR) \bowtie_{\text{zone\_id}} Z
\Big)
$$
$$
\tau_{\text{event\_at DESC}}(E_1 \cup E_2)
$$

**Verified Output (`WasteManagementDB`, 4 rows):**

| exception_source | entity_ref | zone_code | severity_status | detail_summary | event_at |
| --- | --- | --- | --- | --- | --- |
| SMART_BIN | 3 | ALX-DWN | OVERFLOWING | Fill 96.20% | 2026-12-19 16:10:00 |
| SMART_BIN | 22 | ALX-STN | OVERFLOWING | Fill 97.14% | 2026-12-19 15:55:00 |
| SMART_BIN | 14 | ALX-STN | OVERFLOWING | Fill 96.62% | 2026-12-19 15:15:00 |
| SERVICE_REQUEST | SR-2026-000103 | ALX-SMH | P1_URGENT | Scheduled pickup skipped on side street | 2026-12-18 14:00:00 |

![RPT-06 DataGrip result grid, 4 rows](results/RPT-06.png)

*The feed combines three overflowing-bin alerts with one urgent service request.*


---

### RPT-07: Underperforming Trucks and Drivers vs. Fleet Average

- **Purpose:** Flag truck-driver pairings whose missed, blocked, or not-out stop exception rate exceeds the overall fleet average.
- **Optimization Note:** The fleet average subquery is uncorrelated and evaluated once, though `trip_bin_pickup` is scanned twice (once in the main query and once in the `HAVING` subquery). Adding a covering index on `trip_bin_pickup (trip_id, outcome)` minimizes I/O for both scans.

**SQL (`database/06_reports_dql/rpt_07.sql`):**

```sql
SELECT
    t.truck_id,
    t.plate_number,
    d.employee_id                                                       AS driver_id,
    CONCAT(e.first_name, N' ', e.last_name)                             AS driver_name,
    COUNT(tbp.bin_id)                                                   AS total_logged_stops,
    SUM(CASE WHEN tbp.outcome IN (N'MISSED', N'BLOCKED', N'NOT_OUT') THEN 1 ELSE 0 END) AS exception_stops,
    CAST(
        SUM(CASE WHEN tbp.outcome IN (N'MISSED', N'BLOCKED', N'NOT_OUT') THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(tbp.bin_id), 0)
        AS DECIMAL(5, 2)
    )                                                                   AS exception_rate_pct
FROM dbo.collection_trip AS ct
INNER JOIN dbo.truck AS t
    ON t.truck_id = ct.truck_id
INNER JOIN dbo.driver AS d
    ON d.employee_id = ct.driver_id
INNER JOIN dbo.employee AS e
    ON e.employee_id = d.employee_id
INNER JOIN dbo.trip_bin_pickup AS tbp
    ON tbp.trip_id = ct.trip_id
GROUP BY t.truck_id, t.plate_number, d.employee_id, e.first_name, e.last_name
HAVING (
    SUM(CASE WHEN tbp.outcome IN (N'MISSED', N'BLOCKED', N'NOT_OUT') THEN 1 ELSE 0 END) * 100.0
    / NULLIF(COUNT(tbp.bin_id), 0)
) > (
    SELECT
        COALESCE(
            SUM(CASE WHEN tbp2.outcome IN (N'MISSED', N'BLOCKED', N'NOT_OUT') THEN 1 ELSE 0 END) * 100.0
            / NULLIF(COUNT(tbp2.bin_id), 0),
            0.00
        )
    FROM dbo.trip_bin_pickup AS tbp2
)
ORDER BY exception_rate_pct DESC;
```

**Relational Algebra:**
$$
\text{FleetAvg} = \mathcal{F}_{\text{exception\_rate\_pct}}(TBP)
$$
$$
\tau_{\text{exception\_rate\_pct DESC}}\Big(
  \sigma_{\text{exception\_rate\_pct} > \text{FleetAvg}}\big(
    {}_{t.\text{truck\_id},\,t.\text{plate\_number},\,d.\text{employee\_id},\,e.\text{first\_name},\,e.\text{last\_name}}\mathcal{F}_{A}(
      CT \bowtie_{\text{truck\_id}} T \bowtie_{ct.\text{driver\_id}=d.\text{employee\_id}} D \bowtie_{\text{employee\_id}} E \bowtie_{\text{trip\_id}} TBP
    )
  \big)
\Big)
$$

**Verified Output (`WasteManagementDB`, 2 rows):**

| truck_id | plate_number | driver_id | driver_name | total_logged_stops | exception_stops | exception_rate_pct |
| ---: | --- | ---: | --- | ---: | ---: | ---: |
| 3 | أ ق ص \| 3076 | 3 | Hassan Ibrahim | 4 | 2 | 50.00 |
| 3 | أ ق ص \| 3076 | 4 | Tarek Mansour | 8 | 1 | 12.50 |

![RPT-07 DataGrip result grid, 2 rows](results/RPT-07.png)

*Hassan Ibrahim logged two exception stops across four stops on truck 3.*


---

### RPT-08: Eligible Hazardous-Certified Fleet with Zero Rejections

- **Purpose:** Return active hazardous-compatible trucks paired with currently licensed, hazmat-certified drivers, excluding any truck with a `FULL_REJECT` intake load in the past 90 days.
- **Optimization Note:** Replace non-sargable `DATEDIFF(DAY, il.weighed_at, SYSUTCDATETIME()) <= 90` with `il.weighed_at >= DATEADD(DAY, -90, SYSUTCDATETIME())` and add `ix_intake_load_trip_decision_weighed` (see Section 3.5).

**SQL (`database/06_reports_dql/rpt_08.sql`):**

```sql
SELECT
    t.truck_id,
    t.plate_number,
    t.truck_type,
    d.employee_id                               AS driver_id,
    CONCAT(e.first_name, N' ', e.last_name)     AS driver_name,
    d.license_expiry_date,
    d.is_hazmat_certified
FROM dbo.truck AS t
INNER JOIN dbo.truck_stream_compatibility AS tsc
    ON tsc.truck_id = t.truck_id
INNER JOIN dbo.waste_stream AS ws
    ON ws.waste_stream_id = tsc.waste_stream_id
CROSS JOIN dbo.driver AS d
INNER JOIN dbo.employee AS e
    ON e.employee_id = d.employee_id
WHERE t.deleted_at IS NULL
  AND t.status IN (N'ACTIVE', N'IN_SERVICE')
  AND e.deleted_at IS NULL
  AND ws.is_hazmat_required = 1
  AND d.is_hazmat_certified = 1
  AND d.license_expiry_date >= CAST(SYSUTCDATETIME() AS DATE)
  AND EXISTS (
      SELECT 1
      FROM dbo.waste_code AS wc
      WHERE wc.waste_code_id = ws.waste_code_id
        AND wc.is_hazardous = 1
  )
  AND NOT EXISTS (
      SELECT 1
      FROM dbo.collection_trip AS ct
      INNER JOIN dbo.intake_load AS il
          ON il.trip_id = ct.trip_id
      WHERE ct.truck_id = t.truck_id
        AND il.inspection_decision = N'FULL_REJECT'
        AND DATEDIFF(DAY, il.weighed_at, SYSUTCDATETIME()) <= 90
  )
ORDER BY t.truck_id ASC, d.employee_id ASC;
```

**Relational Algebra:**
$$
T_{\text{elig}} = \Big(\sigma_{\text{deleted\_at IS NULL} \land \text{status} \in \{\text{ACTIVE, IN\_SERVICE}\}}(T) \bowtie_{\text{truck\_id}} TSC \bowtie_{\text{waste\_stream\_id}} \big(\sigma_{\text{is\_hazmat\_required}=1}(WS) \ltimes_{\text{waste\_code\_id}} \sigma_{\text{is\_hazardous}=1}(WC)\big)\Big)
\triangleright_{\text{truck\_id}}
\big(CT \bowtie_{\text{trip\_id}} \sigma_{\text{inspection\_decision}='FULL\_REJECT' \land \text{weighed\_at} \ge \text{NOW}-90\text{d}}(IL)\big)
$$
$$
D_{\text{elig}} = \sigma_{\text{is\_hazmat\_certified}=1 \land \text{license\_expiry\_date} \ge \text{TODAY}}(D) \bowtie_{\text{employee\_id}} \sigma_{\text{deleted\_at IS NULL}}(E)
$$
$$
\tau_{\text{truck\_id ASC},\,\text{driver\_id ASC}}\big(\pi_{\text{truck\_id},\,\text{plate\_number},\,\text{truck\_type},\,\text{driver\_id},\,\text{driver\_name},\,\text{license\_expiry\_date},\,\text{is\_hazmat\_certified}}(T_{\text{elig}} \times D_{\text{elig}})\big)
$$

**Verified Output (`WasteManagementDB`, 2 rows):**

| truck_id | plate_number | truck_type | driver_id | driver_name | license_expiry_date | is_hazmat_certified |
| ---: | --- | --- | ---: | --- | --- | ---: |
| 4 | ج د ع \| 8415 | ENCLOSED_HAZMAT | 5 | Mahmoud Nabil | 2029-03-31 | 1 |
| 9 | ب ه د \| 6048 | ENCLOSED_HAZMAT | 5 | Mahmoud Nabil | 2029-03-31 | 1 |

![RPT-08 DataGrip result grid, 2 rows](results/RPT-08.png)

*Two eligible trucks appear, both assigned to Mahmoud Nabil.*


---

### RPT-09: Citizen 311 SLA Compliance and Escalation Bottlenecks

- **Purpose:** Measure request volume, escalations, SLA compliance rate, and average status transition count per zone and priority tier.
- **Optimization Note:** Pre-aggregates `request_status_history` by `request_id` before outer joining `service_request` to prevent row inflation. Add `WHERE z.deleted_at IS NULL` to exclude soft-deleted zones consistently with `RPT-01` and `RPT-05`.

**SQL (`database/06_reports_dql/rpt_09.sql`):**

```sql
WITH history_agg AS (
    SELECT
        rsh.request_id,
        COUNT(*)            AS transition_count,
        MAX(rsh.changed_at) AS last_transition_at
    FROM dbo.request_status_history AS rsh
    GROUP BY rsh.request_id
)
SELECT
    z.zone_id,
    z.code                                                              AS zone_code,
    sr.priority,
    COUNT(sr.request_id)                                                AS total_requests,
    SUM(CASE WHEN sr.is_escalated = 1 THEN 1 ELSE 0 END)                AS escalated_requests,
    SUM(CASE WHEN sr.resolved_at IS NOT NULL THEN 1 ELSE 0 END)         AS resolved_requests,
    SUM(CASE WHEN sr.is_sla_met = 1 THEN 1 ELSE 0 END)                  AS sla_met_count,
    CAST(
        SUM(CASE WHEN sr.is_sla_met = 1 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(CASE WHEN sr.resolved_at IS NOT NULL THEN 1 ELSE 0 END), 0)
        AS DECIMAL(5, 2)
    )                                                                   AS sla_compliance_rate_pct,
    CAST(AVG(CAST(COALESCE(ha.transition_count, 0) AS DECIMAL(10, 2))) AS DECIMAL(10, 2)) AS avg_status_transitions
FROM dbo.service_request AS sr
INNER JOIN dbo.zone AS z
    ON z.zone_id = sr.zone_id
LEFT OUTER JOIN history_agg AS ha
    ON ha.request_id = sr.request_id
GROUP BY z.zone_id, z.code, sr.priority
HAVING COUNT(sr.request_id) >= 1
ORDER BY z.code ASC, sr.priority ASC;
```

**Relational Algebra:**
$$
HA = {}_{\text{request\_id}}\mathcal{F}_{\text{COUNT}(*) \to \text{transition\_count},\,\text{MAX}(\text{changed\_at})}(RSH)
$$
$$
\tau_{z.\text{code ASC},\,sr.\text{priority ASC}}\Big(
  \sigma_{\text{COUNT}(\text{request\_id}) \ge 1}\big(
    {}_{z.\text{zone\_id},\,z.\text{code},\,sr.\text{priority}}\mathcal{F}_{A}(
      SR \bowtie_{\text{zone\_id}} Z \mathbin{\text{⟕}}_{\text{request\_id}} HA
    )
  \big)
\Big)
$$

**Verified Output (`WasteManagementDB`, 12 rows):**

| zone_id | zone_code | priority | total_requests | escalated_requests | resolved_requests | sla_met_count | sla_compliance_rate_pct | avg_status_transitions |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | ALX-DWN | P1_URGENT | 3 | 0 | 3 | 3 | 100.00 | 2.33 |
| 1 | ALX-DWN | P2_HIGH | 1 | 0 | 1 | 1 | 100.00 | 2.00 |
| 1 | ALX-DWN | P3_STANDARD | 2 | 0 | 2 | 2 | 100.00 | 2.00 |
| 4 | ALX-MNT | P2_HIGH | 1 | 0 | 0 | 0 | NULL | 2.00 |
| 4 | ALX-MNT | P4_LOW | 3 | 0 | 0 | 0 | NULL | 1.67 |
| 2 | ALX-SMH | P1_URGENT | 5 | 0 | 4 | 4 | 100.00 | 1.80 |
| 2 | ALX-SMH | P2_HIGH | 10 | 4 | 4 | 0 | 0.00 | 2.00 |
| 2 | ALX-SMH | P3_STANDARD | 4 | 0 | 4 | 4 | 100.00 | 2.00 |
| 2 | ALX-SMH | P4_LOW | 8 | 3 | 3 | 0 | 0.00 | 2.00 |
| 3 | ALX-STN | P2_HIGH | 1 | 0 | 0 | 0 | NULL | 2.00 |
| 3 | ALX-STN | P3_STANDARD | 1 | 0 | 0 | 0 | NULL | 2.00 |
| 3 | ALX-STN | P4_LOW | 2 | 0 | 0 | 0 | NULL | 2.00 |

![RPT-09 DataGrip result grid, 12 rows](results/RPT-09.png)

*Downtown P1 requests met SLA in all three resolved cases.*


---

### RPT-10: Security, OTP Anomaly, and Privileged Audit Summary

- **Purpose:** Correlate failed logins, OTP challenge anomalies, and audit log volume per active user account without $N \times M$ fan-out.
- **Optimization Note:** Both `otp_verification` and `audit_log` are already pre-aggregated by `user_account_id` (1:1 per user), so the outer `GROUP BY` on all nine output columns is redundant. Replacing the outer `GROUP BY ... HAVING` with a plain `WHERE` filter removes an unnecessary sort/hash aggregation operator while returning identical rows. `ix_audit_log_user_logged_at` already covers `audit_agg`.

**SQL (`database/06_reports_dql/rpt_10.sql`):**

```sql
WITH otp_agg AS (
    SELECT
        ov.user_account_id,
        COUNT(*)                                                    AS otp_count,
        SUM(CAST(ov.attempt_count AS INT))                          AS total_otp_attempts,
        SUM(CASE WHEN ov.consumed_at IS NULL THEN 1 ELSE 0 END)     AS unconsumed_otps
    FROM dbo.otp_verification AS ov
    GROUP BY ov.user_account_id
),
audit_agg AS (
    SELECT
        al.user_account_id,
        COUNT(*)            AS audit_event_count,
        MAX(al.logged_at)   AS last_audit_at
    FROM dbo.audit_log AS al
    WHERE al.user_account_id IS NOT NULL
    GROUP BY al.user_account_id
)
SELECT
    ua.user_account_id,
    ua.username,
    r.role_code,
    ua.failed_login_count,
    COALESCE(oa.otp_count, 0)           AS otp_challenges,
    COALESCE(oa.total_otp_attempts, 0)  AS total_otp_attempts,
    COALESCE(oa.unconsumed_otps, 0)     AS unconsumed_otps,
    COALESCE(aa.audit_event_count, 0)   AS audit_events,
    aa.last_audit_at
FROM dbo.user_account AS ua
INNER JOIN dbo.role AS r
    ON r.role_id = ua.role_id
LEFT OUTER JOIN otp_agg AS oa
    ON oa.user_account_id = ua.user_account_id
LEFT OUTER JOIN audit_agg AS aa
    ON aa.user_account_id = ua.user_account_id
WHERE ua.deleted_at IS NULL
GROUP BY
    ua.user_account_id,
    ua.username,
    r.role_code,
    ua.failed_login_count,
    oa.otp_count,
    oa.total_otp_attempts,
    oa.unconsumed_otps,
    aa.audit_event_count,
    aa.last_audit_at
HAVING COALESCE(oa.otp_count, 0) > 0
    OR COALESCE(aa.audit_event_count, 0) > 0
    OR ua.failed_login_count > 0
ORDER BY total_otp_attempts DESC, audit_events DESC;
```

**Relational Algebra:**
$$
OA = {}_{\text{user\_account\_id}}\mathcal{F}_{\text{COUNT}(*),\,\text{SUM}(\text{attempt\_count}),\,\text{SUM}(\text{unconsumed})}(OV)
$$
$$
AA = {}_{\text{user\_account\_id}}\mathcal{F}_{\text{COUNT}(*),\,\text{MAX}(\text{logged\_at})}(\sigma_{\text{user\_account\_id IS NOT NULL}}(AL))
$$
$$
\tau_{\text{total\_otp\_attempts DESC},\,\text{audit\_events DESC}}\Big(
  \sigma_{\text{otp\_challenges} > 0 \lor \text{audit\_events} > 0 \lor \text{failed\_login\_count} > 0}\big(
    \sigma_{\text{deleted\_at IS NULL}}(UA) \bowtie_{\text{role\_id}} R \mathbin{\text{⟕}}_{\text{user\_account\_id}} OA \mathbin{\text{⟕}}_{\text{user\_account\_id}} AA
  \big)
\Big)
$$

**Verified Output (`WasteManagementDB`, 8 rows):**

| user_account_id | username | role_code | failed_login_count | otp_challenges | total_otp_attempts | unconsumed_otps | audit_events | last_audit_at |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 10 | cit_mona | APP_CITIZEN | 0 | 3 | 8 | 2 | 0 | NULL |
| 9 | cit_youssef | APP_CITIZEN | 0 | 2 | 4 | 1 | 0 | NULL |
| 3 | drv_hassan | APP_DRIVER | 0 | 1 | 4 | 1 | 0 | NULL |
| 1 | admin_kareem | APP_ADMIN | 0 | 3 | 2 | 1 | 4 | 2026-12-19 10:00:00 |
| 2 | disp_salma | APP_DISPATCHER | 0 | 1 | 1 | 0 | 4 | 2026-12-18 12:15:05 |
| 6 | insp_nadia | APP_INSPECTOR | 0 | 1 | 1 | 0 | 4 | 2026-12-18 09:00:05 |
| 8 | anly_dina | APP_ANALYST | 0 | 1 | 1 | 0 | 0 | NULL |
| 7 | insp_omar | APP_INSPECTOR | 0 | 0 | 0 | 0 | 4 | 2026-12-18 10:15:05 |

![RPT-10 DataGrip result grid, 8 rows](results/RPT-10.png)

*The first account has three OTP challenges and eight total attempts.*


---

## 5. Optimization Summary Across All Ten Reports

| Report | Primary Optimization Applied or Identified | Supporting Index Status (`04_indexes.sql`) | Verified Impact on `WasteManagementDB` / Production |
| --- | --- | --- | --- |
| `RPT-01` | Push `z.deleted_at IS NULL` from `HAVING` to `WHERE`; remove from `GROUP BY` | Covered by `ix_collection_trip_route_status_date`, `ix_intake_load_trip_id` | Explicit predicate pushdown; 112 logical reads (auto-pushed by SQL Server) |
| `RPT-02` | Pre-aggregate `intake_load` and `processed_material_output` in CTEs | Covered by `ix_intake_load_center_batch`, `ix_intake_load_trip_id` | Prevents $N \times M$ fan-out; single-pass scalar total |
| `RPT-03` | Pre-aggregate `trip_bin_pickup` by `trip_id` | Optional: `ix_tbp_trip_outcome (trip_id, outcome)` | Avoids fan-out; covering index shrinks 2.8M-row scan |
| `RPT-04` | Rewrite `EXCEPT` (2x 4-table joins) to `NOT EXISTS` anti-join | Uses `pk_trip_bin_pickup`, `ix_collection_trip_route_status_date` | **-41.7% logical reads** (252 to 147); eliminates `Sort(DISTINCT)` |
| `RPT-05` | `WHERE z.deleted_at IS NULL` pushed on both `INTERSECT` branches | Covered by `ix_collection_trip_route_status_date`, `ix_intake_load_trip_id`, `ix_service_request_status_sla` | Narrow index paths on both branches |
| `RPT-06` | Decorrelate `EXISTS` + `MAX` into `ROW_NUMBER()` CTE; replace `UNION` with `UNION ALL` | Optional: `ix_bsr_bin_reading_at (bin_id, reading_at DESC) INCLUDE (is_tilted)` | **-97.8% `bin_sensor_reading` reads** (92 to 2); **-59.2% total reads** (152 to 62) |
| `RPT-07` | Uncorrelated fleet-average subquery computed once | Optional: `ix_tbp_trip_outcome (trip_id, outcome)` | Covering index speeds both `trip_bin_pickup` passes |
| `RPT-08` | Rewrite `DATEDIFF(...) <= 90` to sargable `weighed_at >= DATEADD(...)`; filter before `CROSS JOIN` | Missing: `ix_intake_load_trip_decision_weighed (trip_id, inspection_decision, weighed_at)` | Enables B+-tree range seek at 95K+ `intake_load` scale |
| `RPT-09` | Pre-aggregate `request_status_history`; add `WHERE z.deleted_at IS NULL` | Uses `ix_service_request_status_sla` | Prevents status-history fan-out; aligns soft-delete rules |
| `RPT-10` | Pre-aggregate `otp_verification` and `audit_log`; replace redundant outer `GROUP BY ... HAVING` with `WHERE` | Covered by `ix_audit_log_user_logged_at` | Eliminates unnecessary final aggregation on PK-unique rows |

---

## 6. Conclusion and References

All ten analytical reports in `WasteManagementDB` (`RPT-01` through `RPT-10`) have been mapped to Relational Algebra, executed and verified against live SQL Server data, and evaluated using Elmasri & Navathe's heuristic and physical-access optimization framework. The highest measured improvements come from eliminating duplicate joins and `Sort(DISTINCT)` in `RPT-04` (-41.7% logical reads) and decorrelating the `bin_sensor_reading` `MAX` subquery with `UNION ALL` in `RPT-06` (-59.2% total logical reads, -97.8% telemetry reads). For 1-year production scale, pairing the sargable rewrite in `RPT-08` with `ix_intake_load_trip_decision_weighed` and adding covering indexes on `trip_bin_pickup` and `bin_sensor_reading` closes the remaining physical-access gaps.

### References

1. Elmasri, R., & Navathe, S. B. (2016). *Fundamentals of Database Systems* (7th ed.). Pearson. Chapter 18 (*Algorithms for Query Processing and Optimization*) and Chapter 19 (*Query Optimization*).
2. Microsoft SQL Server Documentation. *SET STATISTICS IO (Transact-SQL)* and *SET SHOWPLAN_TEXT (Transact-SQL)*.
3. Project Repository Artifacts: `SRS.md`, `database/02_constraints_indexes/04_indexes.sql`, and `database/06_reports_dql/rpt_01.sql` through `rpt_10.sql`.
