"""
Extract recent Wikimedia registration cohorts.

The sampling design uses rotating one-hour daily windows
and deterministic selection within each weekly cohort.
"""

from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

import pandas as pd

from wikimedia_api import WikimediaAPI


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = PROJECT_ROOT / "data/raw/modern"

OUTPUT_FILE = (
    PROJECT_ROOT / "data/processed/modern_users.csv"
)

COHORT_START = pd.Timestamp(
    "2026-09-21", tz="UTC"
)

OBSERVATION_CUTOFF = pd.Timestamp(
    "2026-12-21", tz="UTC"
)

NUMBER_OF_WEEKS = 8
USERS_PER_WEEK = 250
SAMPLE_SEED = 42


# Convert a UTC timestamp into MediaWiki API format.
def format_timestamp(timestamp):
    return timestamp.strftime("%Y-%m-%dT%H:%M:%SZ")


# Generate deterministic rotating daily sampling windows.
def generate_sampling_windows():
    windows = []

    for week in range(NUMBER_OF_WEEKS):

        cohort_week = COHORT_START + pd.Timedelta(
            weeks=week
        )

        for day in range(7):

            date = cohort_week + pd.Timedelta(days=day)

            hour = (week * 5 + day * 4) % 24

            start = date + pd.Timedelta(hours=hour)
            end = start + pd.Timedelta(hours=1)

            windows.append({
                "cohort_week": cohort_week.strftime("%Y-%m-%d"),
                "start": start,
                "end": end,
            })

    return windows


# Retrieve public self-created account registration events.
def extract_window(api, window):

    params = {
        "list": "logevents",
        "leaction": "newusers/create",
        "leprop": "ids|timestamp|type|details",
        "lestart": format_timestamp(window["start"]),
        "leend": format_timestamp(window["end"]),
        "ledir": "newer",
        "lelimit": 500,
    }

    records = []
    missing_ids = 0

    for event in api.paginate(params, "logevents"):

        user_id = event.get("params", {}).get("userid")

        if not user_id:
            missing_ids += 1
            continue

        registered_at = pd.to_datetime(
            event["timestamp"],
            utc=True,
        )

        # Keep a half-open sampling window [start, end).
        if not (
            window["start"]
            <= registered_at
            < window["end"]
        ):
            continue

        records.append({
            "user_id": int(user_id),
            "registration_log_id": int(event["logid"]),
            "registered_at": registered_at,
            "cohort_week": window["cohort_week"],
        })

    return records, missing_ids


# Generate a stable sampling key for reproducible selection.
def sampling_key(user_id):

    value = f"{SAMPLE_SEED}:{user_id}"

    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()


# Select up to 250 candidate users from each weekly cohort.
def sample_cohorts(candidates):

    sampled = candidates.copy()

    sampled["sampling_key"] = sampled["user_id"].map(
        sampling_key
    )

    sampled = (
        sampled.sort_values(
            ["cohort_week", "sampling_key"]
        )
        .groupby("cohort_week", sort=False)
        .head(USERS_PER_WEEK)
        .drop(columns="sampling_key")
        .sort_values(["cohort_week", "registered_at"])
        .reset_index(drop=True)
    )

    return sampled


# Verify registration data integrity and observation maturity.
def validate_registrations(df):

    cohort_counts = df.groupby("cohort_week").size()

    checks = {
        "Dataset is not empty":
            not df.empty,

        "No missing values":
            not df.isna().any().any(),

        "Unique user IDs":
            df["user_id"].is_unique,

        "Unique registration event IDs":
            df["registration_log_id"].is_unique,

        "Positive user IDs":
            df["user_id"].gt(0).all(),

        "All eight cohorts available":
            df["cohort_week"].nunique() == NUMBER_OF_WEEKS,

        "Weekly sample limits respected":
            cohort_counts.le(USERS_PER_WEEK).all(),

        "All users have 35 days of observation":
            (
                df["registered_at"] + pd.Timedelta(days=35)
                <= OBSERVATION_CUTOFF
            ).all(),
    }

    print("\nREGISTRATION DATA QUALITY CHECKS")
    print("-" * 55)

    for name, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'}: {name}")

    if not all(checks.values()):
        raise ValueError(
            "Registration validation failed."
        )

    print(f"\nAll {len(checks)} validation checks passed.")


# Execute registration extraction, sampling and validation.
def main():

    windows = generate_sampling_windows()

    all_records = []
    window_summary = []

    api = WikimediaAPI()

    print("Starting Wikimedia registration extraction...")
    print(f"Sampling windows: {len(windows)}")

    try:
        for index, window in enumerate(windows, start=1):

            records, missing_ids = extract_window(api, window)

            all_records.extend(records)

            window_summary.append({
                "cohort_week": window["cohort_week"],
                "start": str(window["start"]),
                "end": str(window["end"]),
                "records": len(records),
                "missing_ids": missing_ids,
            })

            print(
                f"Window {index:02d}/{len(windows)} | "
                f"{window['start']} | "
                f"Records: {len(records)}"
            )

        request_count = api.request_count

    finally:
        api.close()

    if not all_records:
        raise ValueError("No registrations retrieved.")

    candidates = pd.DataFrame(all_records)

    if candidates["user_id"].duplicated().any():
        raise ValueError(
            "Duplicate accounts found in candidate data."
        )

    if candidates["registration_log_id"].duplicated().any():
        raise ValueError(
            "Duplicate registration events found."
        )

    sampled = sample_cohorts(candidates)

    validate_registrations(sampled)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    candidates.to_csv(
        RAW_DIR / "registration_candidates.csv",
        index=False,
    )

    sampled.to_csv(OUTPUT_FILE, index=False)

    manifest = {
        "source": "English Wikipedia MediaWiki Action API",
        "extracted_at": datetime.now(timezone.utc).isoformat(),
        "cohort_start": str(COHORT_START),
        "observation_cutoff": str(OBSERVATION_CUTOFF),
        "sample_seed": SAMPLE_SEED,
        "candidate_count": len(candidates),
        "sample_count": len(sampled),
        "missing_user_ids": sum(
            w["missing_ids"] for w in window_summary
        ),
        "api_requests": request_count,
        "sampling_windows": window_summary,
    }

    with open(
        RAW_DIR / "registration_manifest.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(manifest, file, indent=2)

    print("\nREGISTRATION EXTRACTION SUMMARY")
    print("-" * 55)

    print(f"Candidate registrations: {len(candidates):,}")
    print(f"Sampled registrations: {len(sampled):,}")
    print(f"API requests: {request_count}")

    print("\nSampled users per weekly cohort:")
    print(
        sampled.groupby("cohort_week").size().to_string()
    )

    print(f"\nOutput generated: {OUTPUT_FILE}")
    print("Modern registration extraction completed successfully.")


if __name__ == "__main__":
    main()