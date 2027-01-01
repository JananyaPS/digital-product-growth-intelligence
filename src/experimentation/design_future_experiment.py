
import os
import math

from pathlib import Path

import pandas as pd
import psycopg

from dotenv import load_dotenv
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize


# Project configuration
PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_FILE = (
    PROJECT_ROOT
    / "reports"
    / "experiment_power_analysis.csv"
)

ALPHA = 0.05
TARGET_POWER = 0.80
ALLOCATION_RATIO = 1.0

MDE_SCENARIOS = [0.01, 0.02, 0.03]

load_dotenv(PROJECT_ROOT / ".env")


# Retrieve the observed activation baseline from PostgreSQL.
def load_activation_baseline():

    query = """
        SELECT
            registered_users,
            activated_users
        FROM mart.mart_product_overview;
    """

    with psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    ) as conn:

        with conn.cursor() as cursor:

            cursor.execute(query)

            registered, activated = cursor.fetchone()

    registered = int(registered)
    activated = int(activated)

    if not 0 < activated < registered:
        raise ValueError("Invalid activation baseline.")

    baseline = activated / registered

    return registered, activated, baseline


# Calculate sample size for each proposed activation improvement.
def calculate_sample_sizes(baseline):

    power_model = NormalIndPower()

    results = []

    for mde in MDE_SCENARIOS:

        target = baseline + mde

        if not baseline < target < 1:
            raise ValueError(
                "Invalid target activation rate."
            )

        effect_size = abs(
            proportion_effectsize(
                target,
                baseline
            )
        )

        required_per_group = math.ceil(
            power_model.solve_power(
                effect_size=effect_size,
                power=TARGET_POWER,
                alpha=ALPHA,
                ratio=ALLOCATION_RATIO,
                alternative="two-sided"
            )
        )

        achieved_power = power_model.power(
            effect_size=effect_size,
            nobs1=required_per_group,
            alpha=ALPHA,
            ratio=ALLOCATION_RATIO,
            alternative="two-sided"
        )

        results.append({
            "scenario_type":
                "Prospective planning assumption",

            "baseline_activation_pct":
                baseline * 100,

            "target_activation_pct":
                target * 100,

            "absolute_lift_pp":
                mde * 100,

            "relative_lift_pct":
                mde / baseline * 100,

            "cohens_h":
                effect_size,

            "significance_level":
                ALPHA,

            "target_power_pct":
                TARGET_POWER * 100,

            "achieved_power_pct":
                achieved_power * 100,

            "control_sample_size":
                required_per_group,

            "treatment_sample_size":
                required_per_group,

            "total_sample_size":
                required_per_group * 2,

            "hypothetical_incremental_activations_per_1000":
                round(mde * 1000),

            "recommended_planning_scenario":
                math.isclose(mde, 0.02)
        })

    return pd.DataFrame(results)


# Validate experiment design calculations before exporting.
def validate_power_analysis(results):

    checks = {

        "All three planning scenarios available":
            len(results) == 3,

        "Equal group allocation":
            (
                results["control_sample_size"]
                == results["treatment_sample_size"]
            ).all(),

        "Total sample sizes reconcile":
            (
                results["total_sample_size"]
                == results["control_sample_size"]
                + results["treatment_sample_size"]
            ).all(),

        "Target power achieved":
            (
                results["achieved_power_pct"]
                >= TARGET_POWER * 100 - 1e-6
            ).all(),

        "Smaller effects require larger samples":
            results[
                "total_sample_size"
            ].is_monotonic_decreasing,

        "Exactly one recommended planning scenario":
            results[
                "recommended_planning_scenario"
            ].sum() == 1
    }

    print("\nPOWER ANALYSIS VALIDATION")
    print("-" * 65)

    for name, passed in checks.items():

        status = "PASS" if passed else "FAIL"

        print(f"{status}: {name}")

    if not all(checks.values()):
        raise ValueError("Power analysis validation failed.")

    print(f"\nAll {len(checks)} validation checks passed.")


# Generate and export the prospective experiment design.
def main():

    print("Starting prospective A/B test design...")

    registered, activated, baseline = (
        load_activation_baseline()
    )

    print("\nOBSERVED BASELINE")
    print("-" * 65)

    print(f"Registered users: {registered:,}")
    print(f"Activated users: {activated:,}")
    print(f"Baseline activation rate: {baseline:.2%}")

    results = calculate_sample_sizes(baseline)

    validate_power_analysis(results)

    print("\n1. STATISTICAL POWER ANALYSIS")
    print("-" * 80)

    print(
        results[
            [
                "baseline_activation_pct",
                "target_activation_pct",
                "absolute_lift_pp",
                "relative_lift_pct",
                "control_sample_size",
                "treatment_sample_size",
                "total_sample_size",
                "achieved_power_pct"
            ]
        ].round(2).to_string(index=False)
    )

    print("\n2. HYPOTHETICAL BUSINESS SCENARIOS")
    print("-" * 80)

    print(
        results[
            [
                "absolute_lift_pp",
                "hypothetical_incremental_activations_per_1000",
                "recommended_planning_scenario"
            ]
        ].to_string(index=False)
    )

    recommended = results.loc[
        results["recommended_planning_scenario"]
    ].iloc[0]

    print("\n3. RECOMMENDED EXPERIMENT DESIGN")
    print("-" * 65)

    print("Primary KPI: 24-hour activation rate")
    print("Randomization unit: Registered user")
    print("Allocation: 50:50")
    print("Statistical test: Two-sided")

    print(
        "Target activation: "
        f"{recommended['target_activation_pct']:.2f}%"
    )

    print(
        "Minimum detectable effect: "
        f"{recommended['absolute_lift_pp']:.2f} pp"
    )

    print(
        "Required participants per group: "
        f"{int(recommended['control_sample_size']):,}"
    )

    print(
        "Total required participants: "
        f"{int(recommended['total_sample_size']):,}"
    )

    print(
        "Achieved statistical power: "
        f"{recommended['achieved_power_pct']:.2f}%"
    )

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    results.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\nIMPORTANT LIMITATION")

    print(
        "These are prospective planning scenarios, "
        "not observed experimental results."
    )

    print(f"\nOutput generated: {OUTPUT_FILE}")

    print("Prospective experiment design completed successfully.")


if __name__ == "__main__":
    main()
