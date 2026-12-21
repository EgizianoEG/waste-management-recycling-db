-- =============================================================================
-- RPT-04: Planned vs. Actual Bin Pickup Gap Audit
-- Uses EXCEPT set difference to detect planned route stops missing from
-- logged trip_bin_pickup outcomes on completed trips (SRS.md §6.2).
-- =============================================================================

-- Planned stops on completed trips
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

-- Actual logged pickups on completed trips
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
