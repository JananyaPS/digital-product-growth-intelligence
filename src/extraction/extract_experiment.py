"""
Extract and validate the original Wikipedia Adventure experiment dataset.

Source: Harvard Dataverse
DOI: 10.7910/DVN/6HPRIG

The original RData file is preserved without modification.
"""

from pathlib import Path
import hashlib

import numpy as np
import pandas as pd
import pyreadr


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = PROJECT_ROOT / "data/raw/experiment/twa.RData"
OUTPUT_FILE = PROJECT_ROOT / "data/processed/experiment_participants.csv"

COLUMN_MAPPING = {
    "user.id": "user_id",
    "sample.date": "enrollment_date",
    "treat": "treatment",
    "play": "played_tutorial",
    "twa.level": "tutorial_level",
    "edits.all": "total_edits",
    "edits.ns0": "article_edits",
    "edits.talk": "talk_page_edits",
    "quality.score": "quality_score",
}


# Convert original R logical values into binary indicators.
def normalize_binary(series):
    mapping = {
        "true": 1,
        "false": 0,
        "1": 1,
        "0": 0,
        "1.0": 1,
        "0.0": 0,
    }

    normalized = (
        series.astype(str)
        .str.strip()
        .str.lower()
        .map(mapping)
    )

    if normalized.isna().any():
        raise ValueError(
            f"Invalid binary values in {series.name}"
        )

    return normalized.astype("int64")


# Load the original RData object and standardize its schema.
def extract_experiment():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    print("Loading historical experiment dataset...")

    result = pyreadr.read_r(str(INPUT_FILE))

    if "d" not in result:
        raise ValueError("Expected RData object 'd' not found.")

    df = result["d"].copy()

    if set(df.columns) != set(COLUMN_MAPPING):
        raise ValueError(
            f"Unexpected source schema: {df.columns.tolist()}"
        )

    df = df.rename(columns=COLUMN_MAPPING)
    df = df[list(COLUMN_MAPPING.values())]

    # Enrollment is used at calendar-date granularity,
    # not as an exact invitation timestamp.
    df["enrollment_date"] = pd.to_datetime(
        df["enrollment_date"],
        errors="raise",
        utc=True,
    ).dt.strftime("%Y-%m-%d")

    integer_columns = [
        "user_id",
        "tutorial_level",
        "total_edits",
        "article_edits",
        "talk_page_edits",
    ]

    for column in integer_columns:
        values = pd.to_numeric(df[column], errors="raise")

        if (
            values.isna().any()
            or not np.isfinite(values).all()
            or (values % 1 != 0).any()
        ):
            raise ValueError(
                f"Invalid integer values in {column}"
            )

        df[column] = values.astype("int64")

    df["treatment"] = normalize_binary(df["treatment"])

    df["played_tutorial"] = normalize_binary(
        df["played_tutorial"]
    )

    df["quality_score"] = pd.to_numeric(
        df["quality_score"],
        errors="raise",
    )

    return df


# Validate completeness, integrity and experiment consistency.
def validate_experiment(df):
    checks = {
        "Expected participant count":
            len(df) == 1967,

        "Unique user identifiers":
            df["user_id"].is_unique,

        "Positive user identifiers":
            df["user_id"].gt(0).all(),

        "No duplicate records":
            not df.duplicated().any(),

        "No missing values":
            not df.isna().any().any(),

        "Expected treatment count":
            df["treatment"].sum() == 1751,

        "Expected control count":
            df["treatment"].eq(0).sum() == 216,

        "Expected tutorial participant count":
            df["played_tutorial"].sum() == 386,

        "Valid tutorial levels":
            df["tutorial_level"].between(0, 7).all(),

        "Consistent tutorial participation":
            (
                df["tutorial_level"].gt(0)
                == df["played_tutorial"].eq(1)
            ).all(),

        "Non-negative contribution counts":
            df[
                ["total_edits", "article_edits", "talk_page_edits"]
            ].ge(0).all().all(),

        "Consistent contribution totals":
            (
                df["article_edits"] + df["talk_page_edits"]
                <= df["total_edits"]
            ).all(),

        "Valid contribution quality scores":
            df["quality_score"].between(0, 6).all(),
    }

    print("\nDATA QUALITY CHECKS")
    print("-" * 50)

    for name, passed in checks.items():
        status = "PASS" if passed else "FAIL"
        print(f"{status}: {name}")

    if not all(checks.values()):
        raise ValueError(
            "Experiment validation failed. Output not generated."
        )

    print(f"\nAll {len(checks)} validation checks passed.")


# Display the dataset summary for independent verification.
def display_summary(df):
    print("\nEXPERIMENT DATASET SUMMARY")
    print("-" * 50)
    print(f"Total participants: {len(df):,}")
    print(f"Total columns: {len(df.columns)}")
    print(f"Unique users: {df['user_id'].nunique():,}")

    print(f"Treatment group: {df['treatment'].sum():,}")
    print(f"Control group: {df['treatment'].eq(0).sum():,}")
    print(f"Tutorial participants: {df['played_tutorial'].sum():,}")
    print(f"Final mission reached: {df['tutorial_level'].eq(7).sum():,}")

    print(f"First enrollment: {df['enrollment_date'].min()}")
    print(f"Last enrollment: {df['enrollment_date'].max()}")

    print("\nTutorial level distribution:")
    print(df["tutorial_level"].value_counts().sort_index())


# Execute extraction, validation and CSV generation.
def main():
    source_hash = hashlib.sha256(
        INPUT_FILE.read_bytes()
    ).hexdigest()

    print(f"Source SHA-256: {source_hash}")

    df = extract_experiment()

    validate_experiment(df)
    display_summary(df)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    df.to_csv(OUTPUT_FILE, index=False)

    print(f"\nOutput generated: {OUTPUT_FILE}")
    print("Historical experiment extraction completed successfully.")


if __name__ == "__main__":
    main()