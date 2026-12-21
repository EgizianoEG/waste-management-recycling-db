-- =============================================================================
-- RPT-06: Unified Critical Exception Feed
-- Uses UNION + correlated MAX subquery combining overflowing/tilted bins with
-- P1_URGENT or escalated open service requests (SRS.md §6.2).
-- =============================================================================

-- Overflowing or currently tilted smart bins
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

-- Open P1_URGENT or escalated citizen service requests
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
