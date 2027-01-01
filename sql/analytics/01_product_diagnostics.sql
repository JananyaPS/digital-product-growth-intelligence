-- ============================================================
-- Product performance and diagnostic analysis
-- ============================================================

\echo '1. OVERALL PRODUCT PERFORMANCE'

SELECT
    registered_users,
    activated_users,
    activation_rate_pct,
    ROUND(
        median_hours_to_activation::NUMERIC,
        2
    ) AS median_hours_to_activation,
    repeat_contributors_7d,
    repeat_contributor_rate_pct,
    contributing_users_35d,
    contribution_rate_35d_pct,
    zero_activity_users_35d,
    total_article_edits_35d,
    edits_per_contributor,
    retention_day1_pct,
    retention_day7_pct,
    retention_day30_pct,
    retention_week2_pct
FROM mart.mart_product_overview;


\echo '2. WEEKLY COHORT PERFORMANCE'

SELECT
    cohort_week,
    registered_users,
    activated_users,
    activation_rate_pct,
    contributing_users_35d,
    total_article_edits_35d,
    max_edits_per_user,
    top_contributor_edit_share_pct,
    retention_week2_pct
FROM mart.mart_product_kpis
ORDER BY cohort_week;


\echo '3. OVERALL ACTIVATION FUNNEL'

SELECT
    stage_order,
    stage_name,
    SUM(stage_users) AS stage_users,
    SUM(dropoff_users) AS dropoff_users,

    ROUND(
        100.0 * SUM(stage_users)
        / NULLIF(SUM(previous_stage_users), 0),
        2
    ) AS stage_conversion_pct,

    ROUND(
        100.0 * SUM(stage_users)
        / NULLIF(SUM(starting_users), 0),
        2
    ) AS cumulative_conversion_pct

FROM mart.mart_activation_funnel

GROUP BY
    stage_order,
    stage_name

ORDER BY stage_order;


\echo '4. OVERALL RETENTION AND COHORT ACTIVITY'

SELECT
    metric_type,
    period_label,

    SUM(eligible_users) AS eligible_users,

    SUM(active_users) AS active_users,

    ROUND(
        100.0 * SUM(active_users)
        / NULLIF(SUM(eligible_users), 0),
        2
    ) AS activity_rate_pct

FROM mart.mart_retention_cohorts

GROUP BY
    metric_type,
    period_index,
    period_label

ORDER BY
    metric_type,
    period_index;


\echo '5. BEHAVIORAL SEGMENT PERFORMANCE'

SELECT

    user_segment,

    SUM(segment_users) AS segment_users,

    ROUND(
        100.0 * SUM(segment_users)
        / SUM(SUM(segment_users)) OVER (),
        2
    ) AS population_share_pct,

    SUM(week2_active_users) AS week2_active_users,

    ROUND(
        100.0 * SUM(week2_active_users)
        / NULLIF(SUM(segment_users), 0),
        2
    ) AS week2_activity_pct,

    SUM(day30_active_users) AS day30_active_users,

    ROUND(
        SUM(total_later_edits)::NUMERIC
        / NULLIF(SUM(segment_users), 0),
        2
    ) AS avg_edits_after_day7

FROM mart.mart_user_segments

GROUP BY user_segment

ORDER BY segment_users DESC;


\echo '6. CONTRIBUTOR DISTRIBUTION AND CONCENTRATION'

WITH ranked_contributors AS (

    SELECT

        edits_35d,

        ROW_NUMBER() OVER (
            ORDER BY edits_35d DESC, user_id
        ) AS activity_rank

    FROM analytics.user_engagement

    WHERE contributed_35d

)

SELECT

    COUNT(*) AS contributing_users,

    SUM(edits_35d) AS total_edits,

    ROUND(
        AVG(edits_35d),
        2
    ) AS mean_edits,

    PERCENTILE_CONT(0.5) WITHIN GROUP (
        ORDER BY edits_35d
    ) AS median_edits,

    ROUND(
        PERCENTILE_CONT(0.9) WITHIN GROUP (
            ORDER BY edits_35d
        )::NUMERIC,
        2
    ) AS p90_edits,

    ROUND(
        PERCENTILE_CONT(0.99) WITHIN GROUP (
            ORDER BY edits_35d
        )::NUMERIC,
        2
    ) AS p99_edits,

    MAX(edits_35d) AS maximum_edits,

    ROUND(
        100.0 * SUM(edits_35d) FILTER (
            WHERE activity_rank <= 5
        ) / NULLIF(SUM(edits_35d), 0),
        2
    ) AS top5_edit_share_pct,

    ROUND(
        AVG(edits_35d) FILTER (
            WHERE activity_rank > 1
        ),
        2
    ) AS mean_excluding_top_user

FROM ranked_contributors;


\echo '7. HISTORICAL ONBOARDING FUNNEL'

SELECT
    stage_order,
    stage_name,
    stage_users,
    dropoff_users,
    stage_conversion_pct,
    cumulative_conversion_pct
FROM mart.mart_onboarding_funnel
ORDER BY stage_order;


\echo '8. HISTORICAL EXPERIMENT GROUP SUMMARY'

SELECT *
FROM mart.mart_experiment_group_summary
ORDER BY treatment;