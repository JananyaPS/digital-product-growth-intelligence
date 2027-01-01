"""
Extract public Wikipedia article contributions for sampled users.

Preserves non-contributing accounts through a separate coverage
dataset and enforces individual 35-day observation windows.
"""

from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

import pandas as pd

from wikimedia_api import WikimediaAPI


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT / "data/processed/modern_users.csv"
)

RAW_DIR = PROJECT_ROOT / "data/raw/modern"

OUTPUT_FILE = (
    PROJECT_ROOT / "data/processed/modern_article_edits.csv"
)

COVERAGE_FILE = (
    PROJECT_ROOT / "data/processed/modern_activity_coverage.csv"
)

BATCH_SIZE = 50
OBSERVATION_DAYS = 35

OBSERVATION_CUTOFF = pd.Timestamp(
    "2026-12-21", tz="UTC"
)

EVENT_COLUMNS = [
    "revision_id",
    "user_id",
    "page_id",
    "namespace",
    "event_timestamp",
    "batch_id",
]


# Convert a timestamp into MediaWiki API format.
def format_timestamp(timestamp):
    return timestamp.strftime("%Y-%m-%dT%H:%M:%SZ")


# Load and validate the sampled registration population.
def load_registered_users():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    users = pd.read_csv(INPUT_FILE)

    users["registered_at"] = pd.to_datetime(
        users["registered_at"],
        utc=True,
        errors="raise",
    )

    if users.isna().any().any():
        raise ValueError("Missing registration data.")

    if not users["user_id"].is_unique:
        raise ValueError("Duplicate registered users.")

    if len(users) != 2000:
        raise ValueError(
            f"Expected 2,000 users, received {len(users)}."
        )

    users["observation_end"] = (
        users["registered_at"]
        + pd.Timedelta(days=OBSERVATION_DAYS)
    )

    if users["observation_end"].gt(
        OBSERVATION_CUTOFF
    ).any():
        raise ValueError("Incomplete observation windows.")

    return users.sort_values(
        ["cohort_week", "registered_at"]
    ).reset_index(drop=True)


# Retrieve all available public article edits for one user batch.
def extract_batch(api, batch, batch_id):

    batch_user_ids = set(
        batch["user_id"].astype(int).tolist()
    )

    user_ids = "|".join(
        str(user_id)
        for user_id in sorted(batch_user_ids)
    )

    start = batch["registered_at"].min()
    end = batch["observation_end"].max()

    params = {
        "list": "usercontribs",
        "ucuserids": user_ids,
        "ucnamespace": 0,
        "ucprop": "ids|timestamp|title",
        "ucstart": format_timestamp(start),
        "ucend": format_timestamp(end),
        "ucdir": "newer",
        "uclimit": 500,
    }

    records = []

    for revision in api.paginate(params, "usercontribs"):

        user_id = int(revision["userid"])

        if user_id not in batch_user_ids:
            raise ValueError(
                "API returned a user outside the requested batch."
            )

        namespace = int(revision["ns"])

        if namespace != 0:
            raise ValueError(
                "Unexpected non-article revision returned."
            )

        records.append({
            "revision_id": int(revision["revid"]),
            "user_id": user_id,
            "page_id": int(revision["pageid"]),
            "namespace": namespace,
            "event_timestamp": revision["timestamp"],
            "batch_id": batch_id,
        })

    return records


# Restrict retrieved events to each user's observation window.
def filter_observation_windows(raw_events, users):

    raw_events = raw_events.copy()

    raw_events["event_timestamp"] = pd.to_datetime(
        raw_events["event_timestamp"],
        utc=True,
        errors="raise",
    )

    merged = raw_events.merge(
        users[
            [
                "user_id",
                "registered_at",
                "observation_end",
            ]
        ],
        on="user_id",
        how="left",
        validate="many_to_one",
    )

    if merged["registered_at"].isna().any():
        raise ValueError("Unmatched contribution records.")

    valid_window = (
        merged["event_timestamp"].ge(
            merged["registered_at"]
        )
        &
        merged["event_timestamp"].lt(
            merged["observation_end"]
        )
    )

    filtered = (
        merged.loc[valid_window, EVENT_COLUMNS]
        .sort_values(["user_id", "event_timestamp"])
        .reset_index(drop=True)
    )

    return filtered


# Build coverage records, retaining users with zero retrieved edits.
def build_activity_coverage(users, events):

    event_counts = (
        events.groupby("user_id")
        .size()
        .rename("article_edit_count")
        .reset_index()
    )

    coverage = users[
        ["user_id", "cohort_week"]
    ].merge(
        event_counts,
        on="user_id",
        how="left",
        validate="one_to_one",
    )

    coverage["article_edit_count"] = (
        coverage["article_edit_count"]
        .fillna(0)
        .astype("int64")
    )

    coverage["extraction_complete"] = True

    return coverage


# Validate event integrity and registration coverage.
def validate_contributions(
    raw_events,
    events,
    users,
    coverage,
    completed_users,
):

    joined = events.merge(
        users[
            [
                "user_id",
                "registered_at",
                "observation_end",
            ]
        ],
        on="user_id",
        how="left",
        validate="many_to_one",
    )

    checks = {
        "All 2,000 users queried successfully":
            completed_users == set(users["user_id"]),

        "Contribution dataset is not empty":
            not events.empty,

        "Unique source revision IDs":
            raw_events["revision_id"].is_unique,

        "Unique processed revision IDs":
            events["revision_id"].is_unique,

        "No missing event values":
            not events.isna().any().any(),

        "All revision IDs positive":
            events["revision_id"].gt(0).all(),

        "All page IDs positive":
            events["page_id"].gt(0).all(),

        "Article namespace only":
            events["namespace"].eq(0).all(),

        "All events match registered users":
            joined["registered_at"].notna().all(),

        "No events before registration":
            joined["event_timestamp"]
            .ge(joined["registered_at"]).all(),

        "All events within observation window":
            joined["event_timestamp"]
            .lt(joined["observation_end"]).all(),

        "Complete user coverage":
            len(coverage) == len(users),

        "Coverage user IDs unique":
            coverage["user_id"].is_unique,

        "Event counts reconcile":
            coverage["article_edit_count"].sum()
            == len(events),
    }

    print("\nCONTRIBUTION DATA QUALITY CHECKS")
    print("-" * 60)

    for name, passed in checks.items():
        status = "PASS" if passed else "FAIL"
        print(f"{status}: {name}")

    if not all(checks.values()):
        raise ValueError("Contribution validation failed.")

    print(f"\nAll {len(checks)} validation checks passed.")


# Execute contribution extraction, validation and output generation.
def main():

    users = load_registered_users()

    total_batches = (
        len(users) + BATCH_SIZE - 1
    ) // BATCH_SIZE

    print("Starting Wikimedia contribution extraction...")
    print(f"Registered users: {len(users):,}")
    print(f"Total batches: {total_batches}")

    api = WikimediaAPI()

    all_records = []
    completed_users = set()
    batch_summary = []

    try:
        for index in range(total_batches):

            start = index * BATCH_SIZE
            end = start + BATCH_SIZE

            batch = users.iloc[start:end]

            records = extract_batch(
                api,
                batch,
                index + 1,
            )

            all_records.extend(records)

            completed_users.update(
                batch["user_id"].tolist()
            )

            batch_summary.append({
                "batch_id": index + 1,
                "users_queried": len(batch),
                "events_retrieved": len(records),
            })

            print(
                f"Batch {index + 1:02d}/{total_batches} | "
                f"Users: {len(batch)} | "
                f"Events: {len(records)} | "
                f"Total events: {len(all_records):,}"
            )

        request_count = api.request_count

    finally:
        api.close()

    raw_events = pd.DataFrame(
        all_records,
        columns=EVENT_COLUMNS,
    )

    events = filter_observation_windows(
        raw_events,
        users,
    )

    coverage = build_activity_coverage(
        users,
        events,
    )

    validate_contributions(
        raw_events,
        events,
        users,
        coverage,
        completed_users,
    )

    RAW_DIR.mkdir(parents=True, exist_ok=True)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    raw_events.to_csv(
        RAW_DIR / "article_revision_events.csv",
        index=False,
    )

    events.to_csv(OUTPUT_FILE, index=False)

    coverage.to_csv(COVERAGE_FILE, index=False)

    contributing_users = int(
        coverage["article_edit_count"].gt(0).sum()
    )

    zero_activity_users = int(
        coverage["article_edit_count"].eq(0).sum()
    )

    manifest = {
        "source": "English Wikipedia MediaWiki Action API",
        "extracted_at": datetime.now(timezone.utc).isoformat(),
        "registration_file_sha256": hashlib.sha256(
            INPUT_FILE.read_bytes()
        ).hexdigest(),
        "observation_days": OBSERVATION_DAYS,
        "users_queried": len(completed_users),
        "raw_events": len(raw_events),
        "eligible_events": len(events),
        "out_of_window_events": len(raw_events) - len(events),
        "contributing_users": contributing_users,
        "zero_activity_users": zero_activity_users,
        "api_requests": request_count,
        "batch_summary": batch_summary,
    }

    with open(
        RAW_DIR / "contribution_manifest.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(manifest, file, indent=2)

    print("\nCONTRIBUTION EXTRACTION SUMMARY")
    print("-" * 60)

    print(f"Registered users queried: {len(users):,}")
    print(f"Raw revision events: {len(raw_events):,}")
    print(f"Eligible revision events: {len(events):,}")
    print(f"Contributing users: {contributing_users:,}")
    print(f"Zero-activity users: {zero_activity_users:,}")
    print(f"API requests: {request_count}")

    print("\nEligible edits by registration cohort:")

    print(
        coverage.groupby("cohort_week")[
            "article_edit_count"
        ].sum().to_string()
    )

    print(f"\nOutput generated: {OUTPUT_FILE}")
    print(f"Coverage generated: {COVERAGE_FILE}")
    print("Contribution extraction completed successfully.")


if __name__ == "__main__":
    main()