-- ============================================================
-- Analytical data model validation
-- ============================================================

DO $$
DECLARE
    validation RECORD;
BEGIN

    FOR validation IN

        -- Check 1: Calendar dimension is continuous.
        SELECT
            'Continuous calendar dimension' AS check_name,
            (
                SELECT
                    COUNT(*) > 0
                    AND COUNT(*) =
                        MAX(calendar_date) - MIN(calendar_date) + 1
                FROM analytics.dim_date
            ) AS passed

        UNION ALL

        -- Check 2: Modern user row counts reconcile.
        SELECT
            'Modern user count reconciles',
            (SELECT COUNT(*) FROM analytics.dim_user)
            =
            (SELECT COUNT(*) FROM raw.modern_users)

        UNION ALL

        -- Check 3: Event row counts reconcile.
        SELECT
            'Activity event count reconciles',
            (SELECT COUNT(*) FROM analytics.fact_user_activity)
            =
            (SELECT COUNT(*) FROM raw.modern_article_edits)

        UNION ALL

        -- Check 4: Historical experiment row counts reconcile.
        SELECT
            'Historical participant count reconciles',
            (SELECT COUNT(*) FROM analytics.fact_experiment)
            =
            (SELECT COUNT(*) FROM raw.experiment_participants)

        UNION ALL

        -- Check 5: All source users are represented.
        SELECT
            'All sampled users preserved',
            NOT EXISTS (
                SELECT 1
                FROM raw.modern_users AS r
                LEFT JOIN analytics.dim_user AS u
                    ON r.user_id = u.user_id
                WHERE u.user_id IS NULL
            )

        UNION ALL

        -- Check 6: All user extraction batches completed.
        SELECT
            'Complete extraction coverage',
            NOT EXISTS (
                SELECT 1
                FROM analytics.dim_user
                WHERE NOT extraction_complete
            )

        UNION ALL

        -- Check 7: Correct cohort assignment.
        SELECT
            'Correct weekly cohort assignment',
            NOT EXISTS (
                SELECT 1
                FROM analytics.dim_user
                WHERE cohort_week <>
                    DATE_TRUNC(
                        'week',
                        registered_at AT TIME ZONE 'UTC'
                    )::DATE
            )

        UNION ALL

        -- Check 8: All observation windows are 35 days.
        SELECT
            'Consistent 35-day observation windows',
            NOT EXISTS (
                SELECT 1
                FROM analytics.dim_user
                WHERE observation_end <>
                    registered_at + INTERVAL '840 hours'
            )

        UNION ALL

        -- Check 9: Activity records preserve source values.
        SELECT
            'Source revision records preserved',
            NOT EXISTS (
                SELECT 1
                FROM raw.modern_article_edits AS r
                LEFT JOIN analytics.fact_user_activity AS f
                    ON r.revision_id = f.revision_id
                WHERE f.revision_id IS NULL
                   OR f.user_id <> r.user_id
                   OR f.page_id <> r.page_id
                   OR f.namespace <> r.namespace
                   OR f.event_timestamp <> r.event_timestamp
            )

        UNION ALL

        -- Check 10: Event age calculation is accurate.
        SELECT
            'Event age calculations reconcile',
            NOT EXISTS (
                SELECT 1
                FROM analytics.fact_user_activity AS f
                JOIN analytics.dim_user AS u
                    ON f.user_id = u.user_id
                WHERE f.event_age_seconds <>
                    FLOOR(
                        EXTRACT(
                            EPOCH FROM
                            f.event_timestamp - u.registered_at
                        )
                    )::BIGINT
            )

        UNION ALL

        -- Check 11: Events occur within the user observation window.
        SELECT
            'All activity within observation windows',
            NOT EXISTS (
                SELECT 1
                FROM analytics.fact_user_activity AS f
                JOIN analytics.dim_user AS u
                    ON f.user_id = u.user_id
                WHERE f.event_timestamp < u.registered_at
                   OR f.event_timestamp >= u.observation_end
            )

        UNION ALL

        -- Check 12: Per-user activity counts reconcile.
        SELECT
            'Per-user activity counts reconcile',
            NOT EXISTS (
                SELECT 1
                FROM raw.modern_activity_coverage AS c
                LEFT JOIN (
                    SELECT
                        user_id,
                        COUNT(*) AS edit_count
                    FROM analytics.fact_user_activity
                    GROUP BY user_id
                ) AS f
                    ON c.user_id = f.user_id
                WHERE c.article_edit_count <>
                    COALESCE(f.edit_count, 0)
            )

        UNION ALL

        -- Check 13: Historical experimental values preserved.
        SELECT
            'Original experimental outcomes preserved',
            NOT EXISTS (
                SELECT 1
                FROM raw.experiment_participants AS r
                LEFT JOIN analytics.fact_experiment AS f
                    ON r.user_id = f.user_id
                WHERE f.user_id IS NULL
                   OR ROW(
                        r.enrollment_date,
                        r.treatment,
                        r.played_tutorial,
                        r.tutorial_level,
                        r.total_edits,
                        r.article_edits,
                        r.talk_page_edits,
                        r.quality_score
                   ) IS DISTINCT FROM ROW(
                        f.enrollment_date,
                        f.treatment,
                        f.played_tutorial,
                        f.tutorial_level,
                        f.total_edits,
                        f.article_edits,
                        f.talk_page_edits,
                        f.quality_score
                   )
            )

        UNION ALL

        -- Check 14: Experiment group counts preserved.
        SELECT
            'Original experiment group counts preserved',
            (
                SELECT
                    COUNT(*) FILTER (
                        WHERE treatment = 1
                    ) = 1751

                    AND COUNT(*) FILTER (
                        WHERE treatment = 0
                    ) = 216

                    AND COUNT(*) FILTER (
                        WHERE played_tutorial = 1
                    ) = 386

                FROM analytics.fact_experiment
            )

    LOOP

        IF validation.passed IS NOT TRUE THEN
            RAISE EXCEPTION
                'FAIL: %', validation.check_name;
        END IF;

        RAISE NOTICE
            'PASS: %', validation.check_name;

    END LOOP;

    RAISE NOTICE
        'All 14 analytical data validation checks passed.';

END $$;