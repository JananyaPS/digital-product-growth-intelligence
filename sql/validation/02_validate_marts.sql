-- ============================================================
-- Product analytics mart validation
-- ============================================================

DO $$
DECLARE
    validation RECORD;
BEGIN

    FOR validation IN

        SELECT
            'One engagement record per registered user'
                AS check_name,
            (
                SELECT
                    COUNT(*) = 2000
                    AND COUNT(DISTINCT user_id) = 2000
                FROM analytics.user_engagement
            ) AS passed

        UNION ALL

        SELECT
            'Eight product cohorts available',
            (
                SELECT COUNT(*) = 8
                FROM mart.mart_product_kpis
            )

        UNION ALL

        SELECT
            'Overall registration count reconciles',
            (
                SELECT registered_users = 2000
                FROM mart.mart_product_overview
            )

        UNION ALL

        SELECT
            'Overall revision count reconciles',
            (
                SELECT total_article_edits_35d = 2792
                FROM mart.mart_product_overview
            )

        UNION ALL

        SELECT
            'Active and inactive user counts reconcile',
            (
                SELECT
                    contributing_users_35d = 259
                    AND zero_activity_users_35d = 1741
                FROM mart.mart_product_overview
            )

        UNION ALL

        SELECT
            'Every modern funnel contains four stages',
            (
                SELECT COUNT(*) = 32
                FROM mart.mart_activation_funnel
            )

        UNION ALL

        SELECT
            'Modern funnel is monotonically decreasing',
            NOT EXISTS (
                SELECT 1
                FROM mart.mart_activation_funnel
                WHERE stage_users > previous_stage_users
            )

        UNION ALL

        SELECT
            'Retention numerators do not exceed denominators',
            NOT EXISTS (
                SELECT 1
                FROM mart.mart_retention_cohorts
                WHERE active_users > eligible_users
                   OR active_users < 0
            )

        UNION ALL

        SELECT
            'Expected retention cohort periods available',
            (
                SELECT COUNT(*) = 64
                FROM mart.mart_retention_cohorts
            )

        UNION ALL

        SELECT
            'Behavioral segment counts reconcile',
            (
                SELECT SUM(segment_users) = 2000
                FROM mart.mart_user_segments
            )

        UNION ALL

        SELECT
            'Behavioral segments reconcile within each cohort',
            NOT EXISTS (
                SELECT cohort_week
                FROM mart.mart_user_segments
                GROUP BY cohort_week
                HAVING SUM(segment_users) <> 250
            )

        UNION ALL

        SELECT
            'Historical onboarding contains eight stages',
            (
                SELECT COUNT(*) = 8
                FROM mart.mart_onboarding_funnel
            )

        UNION ALL

        SELECT
            'Historical onboarding funnel is consistent',
            NOT EXISTS (
                SELECT 1
                FROM mart.mart_onboarding_funnel
                WHERE stage_users > previous_stage_users
            )

        UNION ALL

        SELECT
            'Historical onboarding population reconciles',
            (
                SELECT
                    MAX(stage_users) FILTER (
                        WHERE stage_order = 0
                    ) = 1751

                    AND MAX(stage_users) FILTER (
                        WHERE stage_order = 1
                    ) = 386

                    AND MAX(stage_users) FILTER (
                        WHERE stage_order = 7
                    ) = 181

                FROM mart.mart_onboarding_funnel
            )

        UNION ALL

        SELECT
            'Historical experiment group summary reconciles',
            (
                SELECT
                    COUNT(*) = 2
                    AND SUM(participants) = 1967
                FROM mart.mart_experiment_group_summary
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
        'All 15 product mart validation checks passed.';

END $$;