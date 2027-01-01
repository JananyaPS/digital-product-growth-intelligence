-- ============================================================
-- Digital Product Growth Intelligence
-- Database schema initialization
-- ============================================================

BEGIN;

-- Prevent accidental execution against another project database.
DO $$
BEGIN
    IF current_database() <> 'product_growth'
       OR current_user <> 'product_dev' THEN
        RAISE EXCEPTION
            'Incorrect database or database user.';
    END IF;
END $$;

SET TIME ZONE 'UTC';

-- ============================================================
-- 1. DATABASE SCHEMAS
-- ============================================================

CREATE SCHEMA IF NOT EXISTS raw;

CREATE SCHEMA IF NOT EXISTS analytics;

CREATE SCHEMA IF NOT EXISTS mart;


-- ============================================================
-- 2. RAW LAYER
-- Source-aligned imports from validated extraction CSV files.
-- ============================================================

-- Sampled modern account registrations.
CREATE TABLE IF NOT EXISTS raw.modern_users (
    user_id BIGINT PRIMARY KEY
        CHECK (user_id > 0),

    registration_log_id BIGINT NOT NULL UNIQUE
        CHECK (registration_log_id > 0),

    registered_at TIMESTAMPTZ NOT NULL,

    cohort_week DATE NOT NULL
        CHECK (EXTRACT(ISODOW FROM cohort_week) = 1)
);


-- Public article revision events.
CREATE TABLE IF NOT EXISTS raw.modern_article_edits (
    revision_id BIGINT PRIMARY KEY
        CHECK (revision_id > 0),

    user_id BIGINT NOT NULL
        REFERENCES raw.modern_users(user_id),

    page_id BIGINT NOT NULL
        CHECK (page_id > 0),

    namespace SMALLINT NOT NULL
        CHECK (namespace = 0),

    event_timestamp TIMESTAMPTZ NOT NULL,

    batch_id INTEGER NOT NULL
        CHECK (batch_id > 0)
);


-- Extraction coverage, including zero-activity accounts.
CREATE TABLE IF NOT EXISTS raw.modern_activity_coverage (
    user_id BIGINT PRIMARY KEY
        REFERENCES raw.modern_users(user_id),

    cohort_week DATE NOT NULL,

    article_edit_count BIGINT NOT NULL
        CHECK (article_edit_count >= 0),

    extraction_complete BOOLEAN NOT NULL
);


-- Original historical experiment outcomes.
CREATE TABLE IF NOT EXISTS raw.experiment_participants (
    user_id BIGINT PRIMARY KEY
        CHECK (user_id > 0),

    enrollment_date DATE NOT NULL,

    treatment SMALLINT NOT NULL
        CHECK (treatment IN (0, 1)),

    played_tutorial SMALLINT NOT NULL
        CHECK (played_tutorial IN (0, 1)),

    tutorial_level SMALLINT NOT NULL
        CHECK (tutorial_level BETWEEN 0 AND 7),

    total_edits BIGINT NOT NULL
        CHECK (total_edits >= 0),

    article_edits BIGINT NOT NULL
        CHECK (article_edits >= 0),

    talk_page_edits BIGINT NOT NULL
        CHECK (talk_page_edits >= 0),

    quality_score DOUBLE PRECISION NOT NULL
        CHECK (quality_score BETWEEN 0 AND 6),

    CHECK (
        article_edits + talk_page_edits <= total_edits
    ),

    CHECK (
        (played_tutorial = 1 AND tutorial_level > 0)
        OR
        (played_tutorial = 0 AND tutorial_level = 0)
    )
);


-- ============================================================
-- 3. ANALYTICS LAYER
-- Conformed dimensions and analytical facts.
-- ============================================================

-- Calendar dimension.
CREATE TABLE IF NOT EXISTS analytics.dim_date (
    calendar_date DATE PRIMARY KEY,

    calendar_year INTEGER NOT NULL,

    calendar_quarter SMALLINT NOT NULL
        CHECK (calendar_quarter BETWEEN 1 AND 4),

    calendar_month SMALLINT NOT NULL
        CHECK (calendar_month BETWEEN 1 AND 12),

    iso_year INTEGER NOT NULL,

    iso_week SMALLINT NOT NULL
        CHECK (iso_week BETWEEN 1 AND 53),

    day_of_week SMALLINT NOT NULL
        CHECK (day_of_week BETWEEN 1 AND 7),

    month_start DATE NOT NULL,

    week_start DATE NOT NULL
);


-- Modern user dimension.
CREATE TABLE IF NOT EXISTS analytics.dim_user (
    user_id BIGINT PRIMARY KEY
        CHECK (user_id > 0),

    registration_log_id BIGINT NOT NULL UNIQUE,

    registered_at TIMESTAMPTZ NOT NULL,

    registration_date DATE NOT NULL
        REFERENCES analytics.dim_date(calendar_date),

    cohort_week DATE NOT NULL
        REFERENCES analytics.dim_date(calendar_date),

    observation_end TIMESTAMPTZ NOT NULL,

    extraction_complete BOOLEAN NOT NULL,

    CHECK (
        observation_end =
        registered_at + INTERVAL '840 hours'
    )
);


-- Modern user activity fact.
CREATE TABLE IF NOT EXISTS analytics.fact_user_activity (
    revision_id BIGINT PRIMARY KEY
        CHECK (revision_id > 0),

    user_id BIGINT NOT NULL
        REFERENCES analytics.dim_user(user_id),

    page_id BIGINT NOT NULL
        CHECK (page_id > 0),

    namespace SMALLINT NOT NULL
        CHECK (namespace = 0),

    event_timestamp TIMESTAMPTZ NOT NULL,

    event_date DATE NOT NULL
        REFERENCES analytics.dim_date(calendar_date),

    event_age_seconds BIGINT NOT NULL
        CHECK (
            event_age_seconds >= 0
            AND event_age_seconds < 3024000
        )
);


-- Historical experiment fact.
-- Intentionally independent of the modern user dimension.
CREATE TABLE IF NOT EXISTS analytics.fact_experiment (
    user_id BIGINT PRIMARY KEY
        CHECK (user_id > 0),

    enrollment_date DATE NOT NULL
        REFERENCES analytics.dim_date(calendar_date),

    treatment SMALLINT NOT NULL
        CHECK (treatment IN (0, 1)),

    played_tutorial SMALLINT NOT NULL
        CHECK (played_tutorial IN (0, 1)),

    tutorial_level SMALLINT NOT NULL
        CHECK (tutorial_level BETWEEN 0 AND 7),

    total_edits BIGINT NOT NULL
        CHECK (total_edits >= 0),

    article_edits BIGINT NOT NULL
        CHECK (article_edits >= 0),

    talk_page_edits BIGINT NOT NULL
        CHECK (talk_page_edits >= 0),

    quality_score DOUBLE PRECISION NOT NULL
        CHECK (quality_score BETWEEN 0 AND 6)
);


-- ============================================================
-- 4. ANALYTICAL INDEXES
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_dim_user_cohort_week
    ON analytics.dim_user(cohort_week);

CREATE INDEX IF NOT EXISTS idx_activity_user_timestamp
    ON analytics.fact_user_activity(
        user_id,
        event_timestamp
    );

CREATE INDEX IF NOT EXISTS idx_activity_event_date
    ON analytics.fact_user_activity(event_date);

CREATE INDEX IF NOT EXISTS idx_experiment_treatment
    ON analytics.fact_experiment(treatment);

COMMIT;