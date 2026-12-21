-- =============================================================================
-- RPT-08: Eligible Hazardous-Certified Fleet with Zero Rejections
-- Uses EXISTS and NOT EXISTS verifying hazmat compatibility, valid certification,
-- and zero FULL_REJECT loads in the last 90 days (SRS.md §6.2).
-- =============================================================================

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

  -- Stream maps to a hazardous regulatory waste code
  AND EXISTS (
      SELECT 1
      FROM dbo.waste_code AS wc
      WHERE wc.waste_code_id = ws.waste_code_id
        AND wc.is_hazardous = 1
  )

  -- Truck has no FULL_REJECT loads in the last 90 days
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
