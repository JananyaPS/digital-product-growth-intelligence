-- ============================================================
-- Digital Product Growth Intelligence
-- Product analytics and business-facing marts
-- ============================================================

BEGIN;

SET TIME ZONE 'UTC';

DO $$
BEGIN
    IF current_database() <> 'product_growth'
       OR current_user <> 'product_dev' THEN
        RAISE EXCEPTION 'Incorrect database or role.';
    END IF;
END $$;


-- ============================================================
-- 1. USER-LEVEL ENGAGEMENT VIEW
-- Grain: one row per registered user.
-- ============================================================

CREATE OR REPLACE VIEW analytics.user_engagement AS

WITH activity AS (

    SELECT

        u.user_id,
        u.cohort_week,

        MIN(f.event_age_seconds) AS first_edit_age_seconds,

        COUNT(f.revision_id) AS edits_35d,

        COUNT(f.revision_id) FILTER (
            WHERE f.event_age_seconds < 86400
        ) AS edits_24h,

        COUNT(f.revision_id) FILTER (
            WHERE f.event_age_seconds < 604800
        ) AS edits_7d,

        COUNT(f.revision_id) FILTER (
            WHERE f.event_age_seconds >= 604800
        ) AS later_edits,

        COALESCE(
            BOOL_OR(
                f.event_age_seconds >= 86400
                AND f.event_age_seconds < 172800
            ), FALSE
        ) AS active_day1,

        COALESCE(
            BOOL_OR(
                f.event_age_seconds >= 604800
                AND f.event_age_seconds < 691200
            ), FALSE
        ) AS active_day7,

        COALESCE(
            BOOL_OR(
                f.event_age_seconds >= 2592000
                AND f.event_age_seconds < 2678400
            ), FALSE
        ) AS active_day30,

        COALESCE(
            BOOL_OR(
                f.event_age_seconds < 604800
            ), FALSE
        ) AS active_week0,

        COALESCE(
            BOOL_OR(
                f.event_age_seconds >= 604800
                AND f.event_age_seconds < 1209600
            ), FALSE
        ) AS active_week1,

        COALESCE(
            BOOL_OR(
                f.event_age_seconds >= 1209600
                AND f.event_age_seconds < 1814400
            ), FALSE
        ) AS active_week2,

        COALESCE(
            BOOL_OR(
                f.event_age_seconds >= 1814400
                AND f.event_age_seconds < 2419200
            ), FALSE
        ) AS active_week3,

        COALESCE(
            BOOL_OR(
                f.event_age_seconds >= 2419200
                AND f.event_age_seconds < 3024000
            ), FALSE
        ) AS active_week4

    FROM analytics.dim_user AS u

    LEFT JOIN analytics.fact_user_activity AS f
        ON u.user_id = f.user_id

    GROUP BY
        u.user_id,
        u.cohort_week

),

features AS (

    SELECT
        *,
        edits_24h > 0 AS activated_24h,
        edits_7d >= 2 AS repeat_contributor_7d,
        edits_35d > 0 AS contributed_35d

    FROM activity

)

SELECT

    *,

    CASE

        WHEN edits_7d = 0
            THEN 'Non-activated'

        WHEN NOT activated_24h
            THEN 'Delayed activated'

        WHEN activated_24h AND edits_7d = 1
            THEN 'Early single contributor'

        ELSE 'Early repeat contributor'

    END AS user_segment

FROM features;


-- ============================================================
-- 2. PRODUCT KPI SUMMARY
-- GROUPING SETS generates weekly and overall results.
-- ============================================================

CREATE OR REPLACE VIEW analytics.product_kpi_summary AS

WITH summary AS (

    SELECT

        GROUPING(cohort_week) AS is_overall,

        cohort_week,

        COUNT(*) AS registered_users,

        COUNT(*) FILTER (
            WHERE activated_24h
        ) AS activated_users,

        COUNT(*) FILTER (
            WHERE repeat_contributor_7d
        ) AS repeat_contributors_7d,

        COUNT(*) FILTER (
            WHERE contributed_35d
        ) AS contributing_users_35d,

        COUNT(*) FILTER (
            WHERE NOT contributed_35d
        ) AS zero_activity_users_35d,

        COUNT(*) FILTER (
            WHERE activated_24h AND active_day1
        ) AS retained_day1,

        COUNT(*) FILTER (
            WHERE activated_24h AND active_day7
        ) AS retained_day7,

        COUNT(*) FILTER (
            WHERE activated_24h AND active_day30
        ) AS retained_day30,

        COUNT(*) FILTER (
            WHERE activated_24h AND active_week1
        ) AS retained_week2,

        SUM(edits_35d) AS total_article_edits_35d,

        MAX(edits_35d) AS max_edits_per_user,

        PERCENTILE_CONT(0.5) WITHIN GROUP (
            ORDER BY first_edit_age_seconds / 3600.0
        ) FILTER (
            WHERE activated_24h
        ) AS median_hours_to_activation

    FROM analytics.user_engagement

    GROUP BY GROUPING SETS (
        (cohort_week),
        ()
    )

)

SELECT

    *,

    ROUND(
        100.0 * activated_users
        / NULLIF(registered_users, 0),
        2
    ) AS activation_rate_pct,

    ROUND(
        100.0 * repeat_contributors_7d
        / NULLIF(registered_users, 0),
        2
    ) AS repeat_contributor_rate_pct,

    ROUND(
        100.0 * contributing_users_35d
        / NULLIF(registered_users, 0),
        2
    ) AS contribution_rate_35d_pct,

    ROUND(
        100.0 * retained_day1
        / NULLIF(activated_users, 0),
        2
    ) AS retention_day1_pct,

    ROUND(
        100.0 * retained_day7
        / NULLIF(activated_users, 0),
        2
    ) AS retention_day7_pct,

    ROUND(
        100.0 * retained_day30
        / NULLIF(activated_users, 0),
        2
    ) AS retention_day30_pct,

    ROUND(
        100.0 * retained_week2
        / NULLIF(activated_users, 0),
        2
    ) AS retention_week2_pct,

    ROUND(
        total_article_edits_35d::NUMERIC
        / NULLIF(contributing_users_35d, 0),
        2
    ) AS edits_per_contributor,

    ROUND(
        100.0 * max_edits_per_user
        / NULLIF(total_article_edits_35d, 0),
        2
    ) AS top_contributor_edit_share_pct

FROM summary;


-- Overall executive KPIs.
CREATE OR REPLACE VIEW mart.mart_product_overview AS

SELECT *
FROM analytics.product_kpi_summary
WHERE is_overall = 1;


-- Weekly product KPIs.
CREATE OR REPLACE VIEW mart.mart_product_kpis AS

SELECT *
FROM analytics.product_kpi_summary
WHERE is_overall = 0;


-- ============================================================
-- 3. SEQUENTIAL ACTIVATION FUNNEL
-- Each stage requires all preceding conditions.
-- ============================================================

CREATE OR REPLACE VIEW mart.mart_activation_funnel AS

WITH counts AS (

    SELECT

        cohort_week,

        COUNT(*) AS registered,

        COUNT(*) FILTER (
            WHERE activated_24h
        ) AS activated,

        COUNT(*) FILTER (
            WHERE activated_24h
              AND repeat_contributor_7d
        ) AS repeated,

        COUNT(*) FILTER (
            WHERE activated_24h
              AND repeat_contributor_7d
              AND active_week1
        ) AS returned

    FROM analytics.user_engagement

    GROUP BY cohort_week

),

stages AS (

    SELECT
        c.cohort_week,
        s.stage_order,
        s.stage_name,
        s.stage_users

    FROM counts AS c

    CROSS JOIN LATERAL (

        VALUES
            (1, 'Registered', registered),
            (2, 'Activated within 24h', activated),
            (3, 'Repeated within 7 days', repeated),
            (4, 'Returned in Week 2', returned)

    ) AS s(stage_order, stage_name, stage_users)

),

comparison AS (

    SELECT

        *,

        LAG(stage_users) OVER (
            PARTITION BY cohort_week
            ORDER BY stage_order
        ) AS previous_stage_users,

        FIRST_VALUE(stage_users) OVER (
            PARTITION BY cohort_week
            ORDER BY stage_order
        ) AS starting_users

    FROM stages

)

SELECT

    *,

    previous_stage_users - stage_users
        AS dropoff_users,

    ROUND(
        100.0 * stage_users
        / NULLIF(previous_stage_users, 0),
        2
    ) AS stage_conversion_pct,

    ROUND(
        100.0 * stage_users
        / NULLIF(starting_users, 0),
        2
    ) AS cumulative_conversion_pct

FROM comparison;


-- ============================================================
-- 4. RETENTION AND WEEKLY COHORT ACTIVITY
-- Separate registered-user and activated-user denominators.
-- ============================================================

CREATE OR REPLACE VIEW mart.mart_retention_cohorts AS

SELECT

    u.cohort_week,

    p.metric_type,

    p.period_index,

    p.period_label,

    COUNT(*) FILTER (
        WHERE p.eligible
    ) AS eligible_users,

    COUNT(*) FILTER (
        WHERE p.eligible AND p.active
    ) AS active_users,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE p.eligible AND p.active
        )
        / NULLIF(
            COUNT(*) FILTER (
                WHERE p.eligible
            ), 0
        ),
        2
    ) AS activity_rate_pct

FROM analytics.user_engagement AS u

CROSS JOIN LATERAL (

    VALUES

        (
            'Registration cohort activity',
            0, 'Week 0',
            TRUE, u.active_week0
        ),

        (
            'Registration cohort activity',
            1, 'Week 1',
            TRUE, u.active_week1
        ),

        (
            'Registration cohort activity',
            2, 'Week 2',
            TRUE, u.active_week2
        ),

        (
            'Registration cohort activity',
            3, 'Week 3',
            TRUE, u.active_week3
        ),

        (
            'Registration cohort activity',
            4, 'Week 4',
            TRUE, u.active_week4
        ),

        (
            'Early activated retention',
            1, 'Day 1',
            u.activated_24h, u.active_day1
        ),

        (
            'Early activated retention',
            7, 'Day 7',
            u.activated_24h, u.active_day7
        ),

        (
            'Early activated retention',
            30, 'Day 30',
            u.activated_24h, u.active_day30
        )

) AS p(
    metric_type,
    period_index,
    period_label,
    eligible,
    active
)

GROUP BY

    u.cohort_week,
    p.metric_type,
    p.period_index,
    p.period_label;


-- ============================================================
-- 5. BEHAVIORAL SEGMENT ANALYSIS
-- Define segments in first 7 days; evaluate later activity.
-- ============================================================

CREATE OR REPLACE VIEW mart.mart_user_segments AS

SELECT

    cohort_week,

    user_segment,

    COUNT(*) AS segment_users,

    ROUND(
        100.0 * COUNT(*)
        / SUM(COUNT(*)) OVER (
            PARTITION BY cohort_week
        ),
        2
    ) AS segment_share_pct,

    COUNT(*) FILTER (
        WHERE active_week1
    ) AS week2_active_users,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE active_week1
        ) / COUNT(*),
        2
    ) AS week2_activity_pct,

    COUNT(*) FILTER (
        WHERE active_day30
    ) AS day30_active_users,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE active_day30
        ) / COUNT(*),
        2
    ) AS day30_activity_pct,

    SUM(later_edits) AS total_later_edits,

    ROUND(
        AVG(later_edits),
        2
    ) AS avg_later_edits_per_user

FROM analytics.user_engagement

GROUP BY

    cohort_week,
    user_segment;


-- ============================================================
-- 6. HISTORICAL EXPERIMENT ONBOARDING FUNNEL
-- ============================================================

CREATE OR REPLACE VIEW mart.mart_onboarding_funnel AS

WITH stages AS (

    SELECT
        s.stage_order,

        CASE s.stage_order
            WHEN 0 THEN 'Invited'
            WHEN 1 THEN 'Mission 1 - Editing user page'
            WHEN 2 THEN 'Mission 2 - Using talk pages'
            WHEN 3 THEN 'Mission 3 - Editing articles'
            WHEN 4 THEN 'Mission 4 - Neutral point of view'
            WHEN 5 THEN 'Mission 5 - Verifying sources'
            WHEN 6 THEN 'Mission 6 - Civil discussion'
            WHEN 7 THEN 'Mission 7 - Adding sections'
        END AS stage_name,

        COUNT(*) FILTER (
            WHERE f.treatment = 1
              AND f.tutorial_level >= s.stage_order
        ) AS stage_users

    FROM GENERATE_SERIES(0, 7) AS s(stage_order)

    CROSS JOIN analytics.fact_experiment AS f

    GROUP BY s.stage_order

),

comparison AS (

    SELECT

        *,

        LAG(stage_users) OVER (
            ORDER BY stage_order
        ) AS previous_stage_users,

        FIRST_VALUE(stage_users) OVER (
            ORDER BY stage_order
        ) AS invited_users

    FROM stages

)

SELECT

    *,

    previous_stage_users - stage_users
        AS dropoff_users,

    ROUND(
        100.0 * stage_users
        / NULLIF(previous_stage_users, 0),
        2
    ) AS stage_conversion_pct,

    ROUND(
        100.0 * stage_users
        / NULLIF(invited_users, 0),
        2
    ) AS cumulative_conversion_pct

FROM comparison;


-- ============================================================
-- 7. HISTORICAL EXPERIMENT DESCRIPTIVE STATISTICS
-- Formal statistical inference will be added separately.
-- ============================================================

CREATE OR REPLACE VIEW mart.mart_experiment_group_summary AS

SELECT

    treatment,

    CASE
        WHEN treatment = 1 THEN 'Invited'
        ELSE 'Control'
    END AS experiment_group,

    COUNT(*) AS participants,

    SUM(played_tutorial) AS tutorial_participants,

    ROUND(
        AVG(total_edits), 2
    ) AS mean_total_edits,

    ROUND(
        PERCENTILE_CONT(0.5) WITHIN GROUP (
            ORDER BY total_edits
        )::NUMERIC,
        2
    ) AS median_total_edits,

    ROUND(
        STDDEV_SAMP(total_edits), 2
    ) AS std_total_edits,

    ROUND(
        AVG(article_edits), 2
    ) AS mean_article_edits,

    ROUND(
        AVG(talk_page_edits), 2
    ) AS mean_talk_page_edits,

    ROUND(
        AVG(quality_score)::NUMERIC, 2
    ) AS mean_quality_score

FROM analytics.fact_experiment

GROUP BY treatment;


-- ============================================================
-- 8. VALIDATE ALL MARTS BEFORE COMMIT
-- ============================================================

\ir ../validation/02_validate_marts.sql

COMMIT;


-- ============================================================
-- 9. EXECUTIVE KPI RESULTS
-- ============================================================

SELECT

    registered_users,

    activated_users,

    activation_rate_pct,

    contributing_users_35d,

    contribution_rate_35d_pct,

    total_article_edits_35d,

    retention_day7_pct,

    retention_day30_pct,

    max_edits_per_user,

    top_contributor_edit_share_pct

FROM mart.mart_product_overview;