"""
Load validated project CSV datasets into PostgreSQL.

Features:
- Environment-based database credentials
- Source manifest and file integrity verification
- Bulk loading using PostgreSQL COPY
- Transactional table refresh
- Row-count and cross-table validation
"""

from pathlib import Path
import csv
import hashlib
import json
import os

import psycopg
from psycopg import sql
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data/processed"
MANIFEST_DIR = PROJECT_ROOT / "data/raw/modern"

load_dotenv(PROJECT_ROOT / ".env")


TABLE_CONFIG = {
    "modern_users": [
        "user_id",
        "registration_log_id",
        "registered_at",
        "cohort_week",
    ],

    "modern_article_edits": [
        "revision_id",
        "user_id",
        "page_id",
        "namespace",
        "event_timestamp",
        "batch_id",
    ],

    "modern_activity_coverage": [
        "user_id",
        "cohort_week",
        "article_edit_count",
        "extraction_complete",
    ],

    "experiment_participants": [
        "user_id",
        "enrollment_date",
        "treatment",
        "played_tutorial",
        "tutorial_level",
        "total_edits",
        "article_edits",
        "talk_page_edits",
        "quality_score",
    ],
}


# Read extraction manifests and verify source consistency.
def get_expected_counts():

    with open(
        MANIFEST_DIR / "registration_manifest.json",
        encoding="utf-8",
    ) as file:
        registration = json.load(file)

    with open(
        MANIFEST_DIR / "contribution_manifest.json",
        encoding="utf-8",
    ) as file:
        contribution = json.load(file)

    source_hash = hashlib.sha256(
        (DATA_DIR / "modern_users.csv").read_bytes()
    ).hexdigest()

    if source_hash != contribution["registration_file_sha256"]:
        raise ValueError(
            "Registration file changed after contribution extraction."
        )

    if registration["sample_count"] != contribution["users_queried"]:
        raise ValueError(
            "Registration and contribution populations do not match."
        )

    return {
        "modern_users": registration["sample_count"],
        "modern_article_edits": contribution["eligible_events"],
        "modern_activity_coverage": contribution["users_queried"],
        "experiment_participants": 1967,
    }


# Verify CSV headers and record counts before loading.
def validate_source_files(expected_counts):

    print("SOURCE FILE VALIDATION")
    print("-" * 55)

    for table, columns in TABLE_CONFIG.items():

        path = DATA_DIR / f"{table}.csv"

        if not path.exists():
            raise FileNotFoundError(path)

        with path.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as file:

            reader = csv.reader(file)

            header = next(reader)

            if header != columns:
                raise ValueError(
                    f"Unexpected CSV header in {path.name}"
                )

            row_count = sum(1 for row in reader if row)

        if row_count != expected_counts[table]:
            raise ValueError(
                f"{table}: expected {expected_counts[table]} "
                f"rows, found {row_count}."
            )

        print(f"PASS: {path.name} — {row_count:,} rows")


# Connect to the dedicated PostgreSQL project database.
def connect_database():

    config = {
        "host": os.getenv("DB_HOST"),
        "port": os.getenv("DB_PORT"),
        "dbname": os.getenv("DB_NAME"),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "connect_timeout": 10,
    }

    if any(
        not config[key]
        for key in ("host", "port", "dbname", "user", "password")
    ):
        raise ValueError(
            "Missing database configuration in .env"
        )

    return psycopg.connect(**config)


# Prevent loading into another database or using another role.
def verify_connection(cursor):

    cursor.execute(
        "SELECT current_database(), current_user"
    )

    database, user = cursor.fetchone()

    if database != "product_growth" or user != "product_dev":
        raise RuntimeError(
            "Incorrect destination database or database user."
        )

    print("\nDATABASE CONNECTION")
    print("-" * 55)
    print(f"Database: {database}")
    print(f"User: {user}")


# Prevent a raw-only refresh after analytical data has been built.
def verify_refresh_safety(cursor):

    cursor.execute("""
        SELECT
            (SELECT COUNT(*) FROM analytics.dim_date)
            + (SELECT COUNT(*) FROM analytics.dim_user)
            + (SELECT COUNT(*) FROM analytics.fact_user_activity)
            + (SELECT COUNT(*) FROM analytics.fact_experiment)
    """)

    if cursor.fetchone()[0] > 0:
        raise RuntimeError(
            "Analytical tables already contain data. "
            "Use the full refresh workflow to avoid stale results."
        )


# Clear only the four project raw tables in one transaction.
def truncate_raw_tables(cursor):

    cursor.execute("""
        TRUNCATE TABLE
            raw.modern_activity_coverage,
            raw.modern_article_edits,
            raw.modern_users,
            raw.experiment_participants
    """)

    print("\nRaw tables prepared for ingestion.")


# Bulk load a CSV file using PostgreSQL COPY.
def copy_table(cursor, table, columns):

    path = DATA_DIR / f"{table}.csv"

    query = sql.SQL(
        "COPY {} ({}) FROM STDIN WITH (FORMAT CSV, HEADER TRUE)"
    ).format(
        sql.Identifier("raw", table),
        sql.SQL(", ").join(
            sql.Identifier(column)
            for column in columns
        ),
    )

    with path.open("rb") as file:
        with cursor.copy(query) as copy:

            while chunk := file.read(65536):
                copy.write(chunk)

    print(f"Loaded: raw.{table}")


# Validate row counts after database ingestion.
def validate_table_counts(cursor, expected_counts):

    print("\nDATABASE ROW COUNT VALIDATION")
    print("-" * 55)

    for table, expected in expected_counts.items():

        cursor.execute(
            sql.SQL("SELECT COUNT(*) FROM {}").format(
                sql.Identifier("raw", table)
            )
        )

        actual = cursor.fetchone()[0]

        if actual != expected:
            raise ValueError(
                f"{table}: expected {expected}, found {actual}."
            )

        print(f"PASS: raw.{table} — {actual:,} rows")


# Validate relationships, activity totals and observation windows.
def validate_relationships(cursor):

    checks = {

        "Every registered user has complete activity coverage": """
            SELECT NOT EXISTS (
                SELECT 1
                FROM raw.modern_users AS u
                LEFT JOIN raw.modern_activity_coverage AS c
                    ON u.user_id = c.user_id
                WHERE c.user_id IS NULL
                   OR NOT c.extraction_complete
                   OR c.cohort_week <> u.cohort_week
            )
        """,

        "Per-user article edit counts reconcile": """
            SELECT NOT EXISTS (
                SELECT 1
                FROM raw.modern_activity_coverage AS c
                LEFT JOIN (
                    SELECT
                        user_id,
                        COUNT(*) AS edit_count
                    FROM raw.modern_article_edits
                    GROUP BY user_id
                ) AS e
                    ON c.user_id = e.user_id
                WHERE c.article_edit_count
                    <> COALESCE(e.edit_count, 0)
            )
        """,

        "All contributions within observation windows": """
            SELECT NOT EXISTS (
                SELECT 1
                FROM raw.modern_article_edits AS e
                JOIN raw.modern_users AS u
                    ON e.user_id = u.user_id
                WHERE e.event_timestamp < u.registered_at
                   OR e.event_timestamp >=
                        u.registered_at + INTERVAL '840 hours'
            )
        """,

        "All registrations assigned to correct weekly cohorts": """
            SELECT NOT EXISTS (
                SELECT 1
                FROM raw.modern_users
                WHERE cohort_week <>
                    DATE_TRUNC(
                        'week',
                        registered_at AT TIME ZONE 'UTC'
                    )::DATE
            )
        """,

        "Historical experiment group counts match original data": """
            SELECT
                COUNT(*) FILTER (WHERE treatment = 1) = 1751
                AND
                COUNT(*) FILTER (WHERE treatment = 0) = 216
                AND
                COUNT(*) FILTER (WHERE played_tutorial = 1) = 386
            FROM raw.experiment_participants
        """,
    }

    print("\nRELATIONSHIP VALIDATION")
    print("-" * 55)

    for description, query in checks.items():

        cursor.execute(query)

        passed = cursor.fetchone()[0]

        if not passed:
            raise ValueError(
                f"Validation failed: {description}"
            )

        print(f"PASS: {description}")


# Execute the complete ingestion workflow transactionally.
def main():

    expected_counts = get_expected_counts()

    validate_source_files(expected_counts)

    with connect_database() as connection:

        with connection.cursor() as cursor:

            cursor.execute("SET TIME ZONE 'UTC'")

            verify_connection(cursor)
            verify_refresh_safety(cursor)
            truncate_raw_tables(cursor)

            for table, columns in TABLE_CONFIG.items():
                copy_table(cursor, table, columns)

            validate_table_counts(
                cursor,
                expected_counts,
            )

            validate_relationships(cursor)

    print("\nINGESTION SUMMARY")
    print("-" * 55)
    print(f"Tables loaded: {len(TABLE_CONFIG)}")
    print(f"Total rows loaded: {sum(expected_counts.values()):,}")
    print("Transaction committed successfully.")
    print("Raw data ingestion completed successfully.")


if __name__ == "__main__":
    main()