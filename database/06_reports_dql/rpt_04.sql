-- =============================================================================
-- RPT-04: Planned vs. Actual Bin Pickup Gap Audit
-- Uses NOT EXISTS anti-join (optimized from EXCEPT) to detect planned route
-- stops missing from logged trip_bin_pickup outcomes on completed trips
-- (SRS.md §6.2).
-- =============================================================================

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
