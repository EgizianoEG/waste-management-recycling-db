-- =============================================================================
-- RPT-06: Unified Critical Exception Feed
-- Uses a single-pass ROW_NUMBER() CTE + UNION ALL (optimized from correlated
-- EXISTS/MAX + UNION) combining overflowing/tilted bins with P1_URGENT or
-- escalated open service requests (SRS.md §6.2).
-- =============================================================================

-- Latest sensor reading per smart bin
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
LEFT OUTER JOIN latest_reading AS lr
    ON lr.bin_id = sb.bin_id
   AND lr.rn = 1
WHERE sb.deleted_at IS NULL
  AND (sb.status = N'OVERFLOWING' OR lr.is_tilted = 1)

UNION ALL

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
