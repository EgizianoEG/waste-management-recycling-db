-- =============================================================================
-- RPT-09: Citizen 311 SLA Compliance & Escalation Bottlenecks
-- Pre-aggregates request_status_history by request_id before joining
-- service_request so request counts are never inflated (SRS.md §6.2).
-- =============================================================================

-- Pre-aggregate status transitions per service request
WITH history_agg AS (
    SELECT
        rsh.request_id,
        COUNT(*)            AS transition_count,
        MAX(rsh.changed_at) AS last_transition_at
    FROM dbo.request_status_history AS rsh
    GROUP BY rsh.request_id
)

-- Zone and priority SLA compliance summary
SELECT
    z.zone_id,
    z.code                                                              AS zone_code,
    sr.priority,
    COUNT(sr.request_id)                                                AS total_requests,
    SUM(CASE WHEN sr.is_escalated = 1 THEN 1 ELSE 0 END)                AS escalated_requests,
    SUM(CASE WHEN sr.resolved_at IS NOT NULL THEN 1 ELSE 0 END)         AS resolved_requests,
    SUM(CASE WHEN sr.is_sla_met = 1 THEN 1 ELSE 0 END)                  AS sla_met_count,
    CAST(
        SUM(CASE WHEN sr.is_sla_met = 1 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(CASE WHEN sr.resolved_at IS NOT NULL THEN 1 ELSE 0 END), 0)
        AS DECIMAL(5, 2)
    )                                                                   AS sla_compliance_rate_pct,
    CAST(AVG(CAST(COALESCE(ha.transition_count, 0) AS DECIMAL(10, 2))) AS DECIMAL(10, 2)) AS avg_status_transitions
FROM dbo.service_request AS sr
INNER JOIN dbo.zone AS z
    ON z.zone_id = sr.zone_id
LEFT OUTER JOIN history_agg AS ha
    ON ha.request_id = sr.request_id
WHERE z.deleted_at IS NULL
GROUP BY z.zone_id, z.code, sr.priority
HAVING COUNT(sr.request_id) >= 1
ORDER BY z.code ASC, sr.priority ASC;
