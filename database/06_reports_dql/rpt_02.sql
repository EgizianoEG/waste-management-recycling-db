-- =============================================================================
-- RPT-02: Facility Net Recycling, Diversion & Residue Scorecard
-- Pre-aggregates intake_load and processed_material_output by batch_id before
-- joining to prevent N x M join fan-out (SRS.md §6.2).
-- =============================================================================

-- Pre-aggregate intake loads per batch
WITH batch_intake AS (
    SELECT
        il.batch_id,
        SUM(il.net_weight_kg)       AS batch_net_kg,
        SUM(il.rejected_weight_kg)  AS batch_rejected_kg,
        SUM(il.accepted_weight_kg)  AS batch_accepted_kg
    FROM dbo.intake_load AS il
    WHERE il.batch_id IS NOT NULL
    GROUP BY il.batch_id
),

-- Pre-aggregate sorted outputs per batch
batch_output AS (
    SELECT
        pmo.batch_id,
        SUM(CASE WHEN pmo.disposition_type = N'RECYCLED_SALE'    THEN pmo.output_weight_kg ELSE 0.00 END) AS recycled_sale_kg,
        SUM(CASE WHEN pmo.disposition_type = N'COMPOSTING'       THEN pmo.output_weight_kg ELSE 0.00 END) AS composting_kg,
        SUM(CASE WHEN pmo.disposition_type = N'LANDFILL_RESIDUE' THEN pmo.output_weight_kg ELSE 0.00 END) AS landfill_residue_kg
    FROM dbo.processed_material_output AS pmo
    GROUP BY pmo.batch_id
)

-- Facility scorecard combining both pre-aggregated CTEs
SELECT
    rc.center_id,
    rc.center_code,
    rc.name                                                             AS center_name,
    rc.center_type,
    COUNT(DISTINCT pb.batch_id)                                         AS total_batches,
    COALESCE(SUM(bi.batch_net_kg), 0.00)                                AS total_inbound_net_kg,
    COALESCE(SUM(bi.batch_accepted_kg), 0.00)                           AS total_accepted_kg,
    COALESCE(SUM(bo.recycled_sale_kg), 0.00)                            AS recycled_sale_kg,
    COALESCE(SUM(bo.composting_kg), 0.00)                               AS composting_kg,
    COALESCE(SUM(bo.landfill_residue_kg), 0.00)                         AS landfill_residue_kg,
    CAST(
        COALESCE(SUM(bo.recycled_sale_kg), 0.00) * 100.0
        / NULLIF((SELECT SUM(il2.net_weight_kg) FROM dbo.intake_load AS il2), 0)
        AS DECIMAL(5, 2)
    )                                                                   AS share_of_city_recycling_pct,
    CAST(
        (COALESCE(SUM(bo.recycled_sale_kg), 0.00) + COALESCE(SUM(bo.composting_kg), 0.00)) * 100.0
        / NULLIF(SUM(bi.batch_accepted_kg), 0)
        AS DECIMAL(5, 2)
    )                                                                   AS processing_recovery_rate_pct
FROM dbo.recycling_center AS rc
INNER JOIN dbo.processing_batch AS pb
    ON pb.center_id = rc.center_id
LEFT OUTER JOIN batch_intake AS bi
    ON bi.batch_id = pb.batch_id
LEFT OUTER JOIN batch_output AS bo
    ON bo.batch_id = pb.batch_id
WHERE rc.deleted_at IS NULL
GROUP BY rc.center_id, rc.center_code, rc.name, rc.center_type
HAVING COUNT(DISTINCT pb.batch_id) >= 1
ORDER BY recycled_sale_kg DESC;
