-- =============================================================================
-- RPT-07: Underperforming Trucks & Drivers vs. Fleet Average
-- 5-table join (including driver subtype) with nested aggregate subquery
-- comparing missed/blocked pickup rate against the fleet average (SRS.md §6.2).
-- =============================================================================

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
