-- =============================================================================
-- RPT-03: Route Collection Efficiency & Payload Utilization
-- Excludes SKIPPED_LOW_FILL from completion denominator (SRS.md §6.1, §6.2).
-- =============================================================================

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
