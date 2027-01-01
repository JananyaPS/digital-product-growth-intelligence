-- ============================================================
-- Build the analytical data model
-- Raw layer -> Analytics layer
-- ============================================================

BEGIN;

SET TIME ZONE 'UTC';

-- Verify that we are operating in the correct database.
DO $$
BEGIN

    IF current_database() <> 'product_growth'
       OR current_user <> 'product_dev' THEN

        RAISE EXCEPTION
            'Incorrect database or database user.';

    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM raw.modern_users
    ) OR NOT EXISTS (
        SELECT 1 FROM raw.experiment_participants
    ) THEN

        RAISE EXCEPTION
            'Required raw datasets have not been loaded.';

    END IF;

END $$;


-- ============================================================
-- 1. PREPARE ANALYTICAL TABLES FOR A FULL REBUILD
-- ============================================================

TRUNCATE TABLE
    analytics.fact_user_activity,
    analytics.fact_experiment,
    analytics.dim_user,
    analytics.dim_date;


-- ============================================================
-- 2. BUILD DATE DIMENSION
-- ============================================================

-- Include the complete date range required by both populations.
WITH date_bounds AS (

    SELECT

        LEAST(
            (
                SELECT MIN(
                    (registered_at AT TIME ZONE 'UTC')::DATE
                )
                FROM raw.modern_users
            ),
            (
                SELECT MIN(enrollment_date)
                FROM raw.experiment_participants
            )
        ) AS start_date,

        GREATEST(
            (
                SELECT MAX(
                    (
                        (registered_at + INTERVAL '840 hours')
                        AT TIME ZONE 'UTC'
                    )::DATE
                )
                FROM raw.modern_users
            ),
            (
                SELECT MAX(enrollment_date) + 180
                FROM raw.experiment_participants
            )
        ) AS end_date

),

calendar AS (

    SELECT
        start_date + day_number AS calendar_date

    FROM date_bounds

    CROSS JOIN LATERAL GENERATE_SERIES(
        0,
        end_date - start_date
    ) AS days(day_number)

)

INSERT INTO analytics.dim_date (

    calendar_date,
    calendar_year,
    calendar_quarter,
    calendar_month,
    iso_year,
    iso_week,
    day_of_week,
    month_start,
    week_start

)

SELECT

    calendar_date,

    EXTRACT(YEAR FROM calendar_date)::INTEGER,

    EXTRACT(QUARTER FROM calendar_date)::SMALLINT,

    EXTRACT(MONTH FROM calendar_date)::SMALLINT,

    EXTRACT(ISOYEAR FROM calendar_date)::INTEGER,

    EXTRACT(WEEK FROM calendar_date)::SMALLINT,

    EXTRACT(ISODOW FROM calendar_date)::SMALLINT,

    DATE_TRUNC(
        'month',
        calendar_date::TIMESTAMP
    )::DATE,

    DATE_TRUNC(
        'week',
        calendar_date::TIMESTAMP
    )::DATE

FROM calendar;


-- ============================================================
-- 3. BUILD MODERN USER DIMENSION
-- ============================================================

INSERT INTO analytics.dim_user (

    user_id,
    registration_log_id,
    registered_at,
    registration_date,
    cohort_week,
    observation_end,
    extraction_complete

)

SELECT

    u.user_id,

    u.registration_log_id,

    u.registered_at,

    (u.registered_at AT TIME ZONE 'UTC')::DATE,

    u.cohort_week,

    u.registered_at + INTERVAL '840 hours',

    c.extraction_complete

FROM raw.modern_users AS u

JOIN raw.modern_activity_coverage AS c
    ON u.user_id = c.user_id;


-- ============================================================
-- 4. BUILD USER ACTIVITY FACT
-- ============================================================

INSERT INTO analytics.fact_user_activity (

    revision_id,
    user_id,
    page_id,
    namespace,
    event_timestamp,
    event_date,
    event_age_seconds

)

SELECT

    e.revision_id,

    e.user_id,

    e.page_id,

    e.namespace,

    e.event_timestamp,

    (e.event_timestamp AT TIME ZONE 'UTC')::DATE,

    FLOOR(
        EXTRACT(
            EPOCH FROM
            e.event_timestamp - u.registered_at
        )
    )::BIGINT AS event_age_seconds

FROM raw.modern_article_edits AS e

JOIN analytics.dim_user AS u
    ON e.user_id = u.user_id;


-- ============================================================
-- 5. BUILD HISTORICAL EXPERIMENT FACT
-- ============================================================

-- Preserve original experimental outcomes without alteration.
INSERT INTO analytics.fact_experiment (

    user_id,
    enrollment_date,
    treatment,
    played_tutorial,
    tutorial_level,
    total_edits,
    article_edits,
    talk_page_edits,
    quality_score

)

SELECT

    user_id,
    enrollment_date,
    treatment,
    played_tutorial,
    tutorial_level,
    total_edits,
    article_edits,
    talk_page_edits,
    quality_score

FROM raw.experiment_participants;


-- ============================================================
-- 6. VALIDATE THE MODEL BEFORE COMMITTING
-- ============================================================

\ir ../validation/01_validate_analytics.sql


-- ============================================================
-- 7. COMMIT VALIDATED TRANSFORMATIONS
-- ============================================================

COMMIT;


-- ============================================================
-- 8. REPORT ANALYTICAL TABLE COUNTS
-- ============================================================

SELECT
    'analytics.dim_date' AS table_name,
    COUNT(*) AS row_count
FROM analytics.dim_date

UNION ALL

SELECT
    'analytics.dim_user',
    COUNT(*)
FROM analytics.dim_user

UNION ALL

SELECT
    'analytics.fact_user_activity',
    COUNT(*)
FROM analytics.fact_user_activity

UNION ALL

SELECT
    'analytics.fact_experiment',
    COUNT(*)
FROM analytics.fact_experiment;