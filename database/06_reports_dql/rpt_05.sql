-- =============================================================================
-- RPT-05: Hotspot Zones: High Contamination & High Complaints
-- Uses INTERSECT set operator per SRS.md §6.2. May legitimately return 0 rows
-- on small seed datasets.
-- =============================================================================

-- Zones with > 20% inbound rejection rate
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

-- Zones with >= 25 citizen service requests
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
