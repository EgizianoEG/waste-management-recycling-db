-- =============================================================================
-- RPT-01: Zone-Wise Waste Generation & Per-Capita Statistics
-- 4-table equi-join, GROUP BY, HAVING (SRS.md §6.2)
-- =============================================================================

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
