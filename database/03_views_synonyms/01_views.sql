-- =============================================================================
-- 01_views.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
--
-- Creates all 8 governed views (vw_*) in the dbo (Database Owner) schema.
--
-- Design & T-SQL notes (for developers coming from MySQL):
--   - Why dbo instead of rpt/ops? Sharing the dbo owner with the base tables
--     enables SQL Server ownership chaining: restricted DB roles can SELECT from
--     a view without holding direct SELECT permissions on underlying base tables.
--   - CREATE OR ALTER VIEW: SQL Server equivalent of MySQL's CREATE OR REPLACE VIEW.
--   - STRING_AGG(...) WITHIN GROUP (ORDER BY ...): Equivalent to MySQL GROUP_CONCAT.
--   - NULLIF(denominator, 0): Guards every KPI ratio against division by zero.
--   - Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

-- 1. dbo.vw_active_smart_bins
CREATE OR ALTER VIEW dbo.vw_active_smart_bins
AS
SELECT
    sb.bin_id,
    sb.bin_code,
    z.zone_id,
    z.code          AS zone_code,
    z.name          AS zone_name,
    ws.waste_stream_id,
    ws.code         AS stream_code,
    ws.name         AS stream_name,
    sb.location_lat,
    sb.location_lng,
    sb.capacity_liters,
    sb.alert_threshold_pct,
    sb.current_fill_pct,
    sb.last_reading_at,
    sb.status,
    sb.installed_date
FROM dbo.smart_bin AS sb
INNER JOIN dbo.zone AS z
    ON z.zone_id = sb.zone_id
INNER JOIN dbo.waste_stream AS ws
    ON ws.waste_stream_id = sb.waste_stream_id
WHERE sb.deleted_at IS NULL
  AND z.deleted_at IS NULL
  AND ws.deleted_at IS NULL;
GO

-- 2. dbo.vw_active_fleet
CREATE OR ALTER VIEW dbo.vw_active_fleet
AS
SELECT
    t.truck_id,
    t.plate_number,
    t.truck_type,
    t.max_payload_kg,
    t.tare_weight_kg,
    t.compaction_ratio,
    t.has_sealed_body,
    t.status,
    t.last_tare_verified_at,
    STRING_AGG(ws.code, N', ') WITHIN GROUP (ORDER BY ws.code) AS compatible_streams
FROM dbo.truck AS t
LEFT OUTER JOIN dbo.truck_stream_compatibility AS tsc
    ON tsc.truck_id = t.truck_id
LEFT OUTER JOIN dbo.waste_stream AS ws
    ON ws.waste_stream_id = tsc.waste_stream_id
   AND ws.deleted_at IS NULL
WHERE t.deleted_at IS NULL
GROUP BY
    t.truck_id,
    t.plate_number,
    t.truck_type,
    t.max_payload_kg,
    t.tare_weight_kg,
    t.compaction_ratio,
    t.has_sealed_body,
    t.status,
    t.last_tare_verified_at;
GO

-- 3. dbo.vw_public_zone_schedules (no staff PII exposed)
CREATE OR ALTER VIEW dbo.vw_public_zone_schedules
AS
SELECT
    cs.schedule_id,
    z.code          AS zone_code,
    z.name          AS zone_name,
    ws.code         AS stream_code,
    ws.name         AS stream_name,
    cr.route_code,
    cr.route_name,
    cs.day_of_week,
    cs.shift_start,
    cs.shift_end,
    cs.frequency,
    cs.effective_from,
    cs.effective_to
FROM dbo.collection_schedule AS cs
INNER JOIN dbo.collection_route AS cr
    ON cr.route_id = cs.route_id
INNER JOIN dbo.zone AS z
    ON z.zone_id = cr.zone_id
INNER JOIN dbo.waste_stream AS ws
    ON ws.waste_stream_id = cr.waste_stream_id
WHERE cs.deleted_at IS NULL
  AND cr.deleted_at IS NULL
  AND z.deleted_at IS NULL
  AND ws.deleted_at IS NULL;
GO

-- 4. dbo.vw_driver_assigned_stops
CREATE OR ALTER VIEW dbo.vw_driver_assigned_stops
AS
SELECT
    ct.trip_id,
    ct.driver_id,
    ct.truck_id,
    ct.trip_date,
    ct.trip_status,
    cr.route_id,
    cr.route_code,
    cr.route_name,
    rbs.stop_sequence,
    rbs.arm_side,
    rbs.estimated_service_min,
    sb.bin_id,
    sb.bin_code,
    sb.location_lat,
    sb.location_lng,
    sb.current_fill_pct,
    sb.status AS bin_status
FROM dbo.collection_trip AS ct
INNER JOIN dbo.collection_route AS cr
    ON cr.route_id = ct.route_id
INNER JOIN dbo.route_bin_stop AS rbs
    ON rbs.route_id = cr.route_id
INNER JOIN dbo.smart_bin AS sb
    ON sb.bin_id = rbs.bin_id
WHERE sb.deleted_at IS NULL;
GO

-- 5. dbo.vw_incoming_recycling_trips
CREATE OR ALTER VIEW dbo.vw_incoming_recycling_trips
AS
SELECT
    ct.trip_id,
    ct.trip_date,
    ct.trip_status,
    ct.started_at,
    ct.completed_at,
    cr.route_code,
    cr.route_name,
    ws.code         AS stream_code,
    ws.name         AS stream_name,
    t.truck_id,
    t.plate_number,
    t.tare_weight_kg,
    ct.total_collected_kg
FROM dbo.collection_trip AS ct
INNER JOIN dbo.collection_route AS cr
    ON cr.route_id = ct.route_id
INNER JOIN dbo.waste_stream AS ws
    ON ws.waste_stream_id = cr.waste_stream_id
INNER JOIN dbo.truck AS t
    ON t.truck_id = ct.truck_id
WHERE ws.is_divertible = 1
  AND ct.trip_status IN (N'IN_PROGRESS', N'COMPLETED')
  AND NOT EXISTS
  (
      SELECT 1
      FROM dbo.intake_load AS il
      WHERE il.trip_id = ct.trip_id
  );
GO

-- 6. dbo.vw_zone_waste_kpis
CREATE OR ALTER VIEW dbo.vw_zone_waste_kpis
AS
SELECT
    z.zone_id,
    z.code                                                              AS zone_code,
    z.name                                                              AS zone_name,
    z.district,
    z.area_km2,
    z.population,
    COUNT(DISTINCT ct.trip_id)                                          AS total_trips,
    COALESCE(SUM(il.net_weight_kg), 0.00)                               AS total_collected_kg,
    COALESCE(SUM(il.accepted_weight_kg), 0.00)                          AS total_accepted_kg,
    COALESCE(SUM(il.rejected_weight_kg), 0.00)                          AS total_rejected_kg,
    CAST(
        COALESCE(SUM(il.rejected_weight_kg), 0.00) * 100.0
        / NULLIF(SUM(il.net_weight_kg), 0)
        AS DECIMAL(5, 2)
    )                                                                   AS inbound_rejection_rate_pct,
    CAST(
        COALESCE(SUM(il.net_weight_kg), 0.00)
        / NULLIF(z.population, 0)
        AS DECIMAL(10, 4)
    )                                                                   AS collected_kg_per_capita
FROM dbo.zone AS z
LEFT OUTER JOIN dbo.collection_route AS cr
    ON cr.zone_id = z.zone_id
   AND cr.deleted_at IS NULL
LEFT OUTER JOIN dbo.collection_trip AS ct
    ON ct.route_id = cr.route_id
LEFT OUTER JOIN dbo.intake_load AS il
    ON il.trip_id = ct.trip_id
WHERE z.deleted_at IS NULL
GROUP BY
    z.zone_id,
    z.code,
    z.name,
    z.district,
    z.area_km2,
    z.population;
GO

-- 7. dbo.vw_recycling_efficiency_kpis
--    Pre-aggregates intake_load and processed_material_output separately before
--    joining to prevent N x M join fan-out.
CREATE OR ALTER VIEW dbo.vw_recycling_efficiency_kpis
AS
WITH intake_by_center AS
(
    SELECT
        il.center_id,
        COUNT(*)                            AS load_count,
        SUM(il.net_weight_kg)               AS total_net_kg,
        SUM(il.rejected_weight_kg)          AS total_rejected_kg,
        SUM(il.accepted_weight_kg)          AS total_accepted_kg
    FROM dbo.intake_load AS il
    GROUP BY il.center_id
),
output_by_center AS
(
    SELECT
        pb.center_id,
        COUNT(DISTINCT pb.batch_id)         AS batch_count,
        SUM(CASE WHEN pmo.disposition_type = N'RECYCLED_SALE'    THEN pmo.output_weight_kg ELSE 0.00 END) AS recycled_sale_kg,
        SUM(CASE WHEN pmo.disposition_type = N'COMPOSTING'       THEN pmo.output_weight_kg ELSE 0.00 END) AS composting_kg,
        SUM(CASE WHEN pmo.disposition_type = N'LANDFILL_RESIDUE' THEN pmo.output_weight_kg ELSE 0.00 END) AS landfill_residue_kg
    FROM dbo.processing_batch AS pb
    LEFT OUTER JOIN dbo.processed_material_output AS pmo
        ON pmo.batch_id = pb.batch_id
    GROUP BY pb.center_id
)
SELECT
    rc.center_id,
    rc.center_code,
    rc.name                                                             AS center_name,
    rc.center_type,
    COALESCE(ibc.load_count, 0)                                         AS total_loads,
    COALESCE(obc.batch_count, 0)                                        AS total_batches,
    COALESCE(ibc.total_net_kg, 0.00)                                    AS total_inbound_net_kg,
    COALESCE(ibc.total_rejected_kg, 0.00)                               AS total_rejected_kg,
    COALESCE(ibc.total_accepted_kg, 0.00)                               AS total_accepted_kg,
    COALESCE(obc.recycled_sale_kg, 0.00)                                AS recycled_sale_kg,
    COALESCE(obc.composting_kg, 0.00)                                   AS composting_kg,
    COALESCE(obc.landfill_residue_kg, 0.00)                             AS landfill_residue_kg,
    CAST(
        COALESCE(ibc.total_rejected_kg, 0.00) * 100.0
        / NULLIF(ibc.total_net_kg, 0)
        AS DECIMAL(5, 2)
    )                                                                   AS inbound_rejection_rate_pct,
    CAST(
        (COALESCE(obc.recycled_sale_kg, 0.00) + COALESCE(obc.composting_kg, 0.00)) * 100.0
        / NULLIF(ibc.total_accepted_kg, 0)
        AS DECIMAL(5, 2)
    )                                                                   AS processing_recovery_rate_pct,
    CAST(
        COALESCE(obc.recycled_sale_kg, 0.00) * 100.0
        / NULLIF(ibc.total_net_kg, 0)
        AS DECIMAL(5, 2)
    )                                                                   AS net_recycling_rate_pct
FROM dbo.recycling_center AS rc
LEFT OUTER JOIN intake_by_center AS ibc
    ON ibc.center_id = rc.center_id
LEFT OUTER JOIN output_by_center AS obc
    ON obc.center_id = rc.center_id
WHERE rc.deleted_at IS NULL;
GO

-- 8. dbo.vw_audit_trail_expanded
CREATE OR ALTER VIEW dbo.vw_audit_trail_expanded
AS
SELECT
    al.audit_log_id,
    al.logged_at,
    al.user_account_id,
    COALESCE(ua.email, N'SYSTEM')       AS actor_email,
    COALESCE(r.role_code, N'SYSTEM')    AS actor_role_code,
    al.table_name,
    al.record_pk,
    al.action,
    al.before_json,
    al.after_json
FROM dbo.audit_log AS al
LEFT OUTER JOIN dbo.user_account AS ua
    ON ua.user_account_id = al.user_account_id
LEFT OUTER JOIN dbo.role AS r
    ON r.role_id = ua.role_id;
GO
