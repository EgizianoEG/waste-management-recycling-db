-- =============================================================================
-- RPT-10: Security, OTP Anomaly & Privileged Audit Summary
-- Pre-aggregates otp_verification and audit_log separately by user_account_id
-- so zero-audit OTP users are preserved without N x M fan-out (SRS.md §6.2).
-- =============================================================================

-- Pre-aggregate OTP challenges per user account
WITH otp_agg AS (
    SELECT
        ov.user_account_id,
        COUNT(*)                                                    AS otp_count,
        SUM(CAST(ov.attempt_count AS INT))                          AS total_otp_attempts,
        SUM(CASE WHEN ov.consumed_at IS NULL THEN 1 ELSE 0 END)     AS unconsumed_otps
    FROM dbo.otp_verification AS ov
    GROUP BY ov.user_account_id
),

-- Pre-aggregate audit events per user account
audit_agg AS (
    SELECT
        al.user_account_id,
        COUNT(*)            AS audit_event_count,
        MAX(al.logged_at)   AS last_audit_at
    FROM dbo.audit_log AS al
    WHERE al.user_account_id IS NOT NULL
    GROUP BY al.user_account_id
)

-- Combine user accounts with independent OTP and audit totals
SELECT
    ua.user_account_id,
    ua.username,
    r.role_code,
    ua.failed_login_count,
    COALESCE(oa.otp_count, 0)           AS otp_challenges,
    COALESCE(oa.total_otp_attempts, 0)  AS total_otp_attempts,
    COALESCE(oa.unconsumed_otps, 0)     AS unconsumed_otps,
    COALESCE(aa.audit_event_count, 0)   AS audit_events,
    aa.last_audit_at
FROM dbo.user_account AS ua
INNER JOIN dbo.role AS r
    ON r.role_id = ua.role_id
LEFT OUTER JOIN otp_agg AS oa
    ON oa.user_account_id = ua.user_account_id
LEFT OUTER JOIN audit_agg AS aa
    ON aa.user_account_id = ua.user_account_id
WHERE ua.deleted_at IS NULL
GROUP BY
    ua.user_account_id,
    ua.username,
    r.role_code,
    ua.failed_login_count,
    oa.otp_count,
    oa.total_otp_attempts,
    oa.unconsumed_otps,
    aa.audit_event_count,
    aa.last_audit_at
HAVING COALESCE(oa.otp_count, 0) > 0
    OR COALESCE(aa.audit_event_count, 0) > 0
    OR ua.failed_login_count > 0
ORDER BY total_otp_attempts DESC, audit_events DESC;
