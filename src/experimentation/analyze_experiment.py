
import os
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg
import statsmodels.formula.api as smf

from dotenv import load_dotenv
from scipy import stats
from statsmodels.stats.multitest import multipletests


# Project configuration
PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_FILE = PROJECT_ROOT / "reports" / "experiment_results.csv"

ALPHA = 0.05
BOOTSTRAP_REPS = 10000
RANDOM_SEED = 42

OUTCOMES = [
    "total_edits",
    "article_edits",
    "talk_page_edits",
    "quality_score"
]

load_dotenv(PROJECT_ROOT / ".env")


# Retrieve participant-level experiment data from PostgreSQL.
def load_experiment_data():

    query = """
        SELECT
            user_id,
            enrollment_date,
            treatment,
            played_tutorial,
            total_edits,
            article_edits,
            talk_page_edits,
            quality_score
        FROM analytics.fact_experiment
        ORDER BY user_id;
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

            records = cursor.fetchall()

            columns = [
                column.name for column in cursor.description
            ]

    df = pd.DataFrame(records, columns=columns)

    df["treatment"] = df["treatment"].astype(int)

    df["played_tutorial"] = df["played_tutorial"].astype(int)

    df["enrollment_date"] = pd.to_datetime(
        df["enrollment_date"]
    ).dt.strftime("%Y-%m-%d")

    for outcome in OUTCOMES:
        df[outcome] = pd.to_numeric(
            df[outcome],
            errors="raise"
        )

    return df


# Validate the historical analytical sample before testing.
def validate_experiment_data(df):

    checks = {
        "Expected participant count":
            len(df) == 1967,

        "Unique participant identifiers":
            df["user_id"].is_unique,

        "No missing values":
            not df.isna().any().any(),

        "Valid assignment groups":
            set(df["treatment"]) == {0, 1},

        "Expected invited group count":
            df["treatment"].eq(1).sum() == 1751,

        "Expected control group count":
            df["treatment"].eq(0).sum() == 216,

        "Expected tutorial participant count":
            df["played_tutorial"].sum() == 386,

        "No tutorial participation in control group":
            df.loc[
                df["treatment"] == 0,
                "played_tutorial"
            ].sum() == 0,

        "Finite numerical outcomes":
            np.isfinite(
                df[OUTCOMES].to_numpy(dtype=float)
            ).all(),

        "Non-negative contribution counts":
            (
                df[
                    [
                        "total_edits",
                        "article_edits",
                        "talk_page_edits"
                    ]
                ] >= 0
            ).all().all()
    }

    print("\nEXPERIMENT DATA QUALITY CHECKS")
    print("-" * 65)

    for name, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'}: {name}")

    if not all(checks.values()):
        raise ValueError("Experiment validation failed.")

    print(f"\nAll {len(checks)} validation checks passed.")


# Estimate a bootstrap confidence interval for the mean difference.
def bootstrap_mean_difference(treated, control, rng):

    differences = np.empty(BOOTSTRAP_REPS)

    batch_size = 250

    for start in range(0, BOOTSTRAP_REPS, batch_size):

        end = min(
            start + batch_size,
            BOOTSTRAP_REPS
        )

        size = end - start

        treated_samples = rng.choice(
            treated,
            size=(size, len(treated)),
            replace=True
        )

        control_samples = rng.choice(
            control,
            size=(size, len(control)),
            replace=True
        )

        differences[start:end] = (
            treated_samples.mean(axis=1)
            - control_samples.mean(axis=1)
        )

    lower, upper = np.quantile(
        differences,
        [ALPHA / 2, 1 - ALPHA / 2]
    )

    return float(lower), float(upper)


# Perform assignment-group comparisons for one experiment outcome.
def analyze_outcome(df, outcome, rng):

    treated = df.loc[
        df["treatment"] == 1,
        outcome
    ].to_numpy(dtype=float)

    control = df.loc[
        df["treatment"] == 0,
        outcome
    ].to_numpy(dtype=float)

    treated_mean = treated.mean()
    control_mean = control.mean()

    mean_difference = treated_mean - control_mean

    relative_difference = (
        mean_difference / control_mean * 100
        if control_mean != 0
        else np.nan
    )

    # Welch's two-sided test.
    welch = stats.ttest_ind(
        treated,
        control,
        equal_var=False,
        alternative="two-sided"
    )

    welch_ci = welch.confidence_interval(
        confidence_level=1 - ALPHA
    )

    # Bootstrap sensitivity analysis.
    bootstrap_lower, bootstrap_upper = (
        bootstrap_mean_difference(
            treated,
            control,
            rng
        )
    )

    # Exploratory comparison of outcome distributions.
    mann_whitney = stats.mannwhitneyu(
        treated,
        control,
        alternative="two-sided",
        method="asymptotic"
    )

    rank_biserial = (
        2 * mann_whitney.statistic
        / (len(treated) * len(control))
        - 1
    )

    return {
        "outcome": outcome,

        "outcome_type": (
            "Primary"
            if outcome == "total_edits"
            else "Secondary"
        ),

        "control_n": len(control),
        "invited_n": len(treated),

        "control_mean": control_mean,
        "invited_mean": treated_mean,

        "control_median": np.median(control),
        "invited_median": np.median(treated),

        "control_std": control.std(ddof=1),
        "invited_std": treated.std(ddof=1),

        "mean_difference": mean_difference,

        "relative_difference_pct": relative_difference,

        "welch_t_statistic": welch.statistic,
        "welch_p_value": welch.pvalue,

        "welch_ci_lower": welch_ci.low,
        "welch_ci_upper": welch_ci.high,

        "bootstrap_ci_lower": bootstrap_lower,
        "bootstrap_ci_upper": bootstrap_upper,

        "mann_whitney_u": mann_whitney.statistic,
        "mann_whitney_p_value": mann_whitney.pvalue,

        "rank_biserial_correlation": rank_biserial
    }


# Adjust for enrollment date using dates represented in both groups.
def date_adjusted_analysis(df, outcome):

    group_counts = df.groupby(
        "enrollment_date"
    )["treatment"].nunique()

    overlap_dates = group_counts[
        group_counts == 2
    ].index

    overlap = df[
        df["enrollment_date"].isin(overlap_dates)
    ].copy()

    if overlap.empty:
        raise ValueError(
            "No enrollment dates overlap between groups."
        )

    model = smf.ols(
        formula=(
            f"{outcome} ~ treatment "
            "+ C(enrollment_date)"
        ),
        data=overlap
    ).fit(cov_type="HC3")

    interval = model.conf_int(
        alpha=ALPHA
    ).loc["treatment"]

    return {
        "adjusted_sample_size": len(overlap),

        "adjusted_control_n":
            int(overlap["treatment"].eq(0).sum()),

        "adjusted_invited_n":
            int(overlap["treatment"].eq(1).sum()),

        "date_adjusted_difference":
            model.params["treatment"],

        "date_adjusted_p_value":
            model.pvalues["treatment"],

        "date_adjusted_ci_lower":
            interval.iloc[0],

        "date_adjusted_ci_upper":
            interval.iloc[1]
    }


# Examine the influence of the largest invited-group contributor.
def outlier_sensitivity(df):

    treated = df.loc[
        df["treatment"] == 1,
        "total_edits"
    ].to_numpy(dtype=float)

    control = df.loc[
        df["treatment"] == 0,
        "total_edits"
    ].to_numpy(dtype=float)

    largest_index = np.argmax(treated)

    trimmed = np.delete(
        treated,
        largest_index
    )

    return {
        "largest_invited_total_edits":
            treated[largest_index],

        "original_mean_difference":
            treated.mean() - control.mean(),

        "invited_mean_without_largest":
            trimmed.mean(),

        "mean_difference_without_largest":
            trimmed.mean() - control.mean()
    }


# Run the complete experiment evaluation and export aggregate results.
def main():

    print("Starting historical experiment analysis...")

    df = load_experiment_data()

    validate_experiment_data(df)

    rng = np.random.default_rng(RANDOM_SEED)

    results = []

    for outcome in OUTCOMES:

        print(f"\nAnalyzing: {outcome}")

        result = analyze_outcome(
            df,
            outcome,
            rng
        )

        result.update(
            date_adjusted_analysis(
                df,
                outcome
            )
        )

        results.append(result)

    results_df = pd.DataFrame(results)

    # Correct for multiple secondary outcome comparisons.
    secondary_mask = (
        results_df["outcome_type"] == "Secondary"
    )

    results_df["holm_adjusted_p_value"] = np.nan

    adjusted_p_values = multipletests(
        results_df.loc[
            secondary_mask,
            "welch_p_value"
        ],
        alpha=ALPHA,
        method="holm"
    )[1]

    results_df.loc[
        secondary_mask,
        "holm_adjusted_p_value"
    ] = adjusted_p_values

    results_df["significant_at_5pct"] = np.where(
        secondary_mask,
        results_df["holm_adjusted_p_value"] < ALPHA,
        results_df["welch_p_value"] < ALPHA
    )

    # Calculate primary outcome sensitivity.
    sensitivity = outlier_sensitivity(df)

    print("\n1. EXPERIMENT OUTCOME SUMMARY")
    print("-" * 80)

    print(
        results_df[
            [
                "outcome",
                "control_mean",
                "invited_mean",
                "mean_difference",
                "relative_difference_pct",
                "welch_p_value",
                "holm_adjusted_p_value",
                "significant_at_5pct"
            ]
        ].round(4).to_string(index=False)
    )

    print("\n2. CONFIDENCE INTERVALS")
    print("-" * 80)

    print(
        results_df[
            [
                "outcome",
                "welch_ci_lower",
                "welch_ci_upper",
                "bootstrap_ci_lower",
                "bootstrap_ci_upper"
            ]
        ].round(4).to_string(index=False)
    )

    print("\n3. DISTRIBUTION SENSITIVITY")
    print("-" * 80)

    print(
        results_df[
            [
                "outcome",
                "control_median",
                "invited_median",
                "mann_whitney_p_value",
                "rank_biserial_correlation"
            ]
        ].round(4).to_string(index=False)
    )

    print("\n4. ENROLLMENT-DATE ADJUSTED ANALYSIS")
    print("-" * 80)

    print(
        results_df[
            [
                "outcome",
                "adjusted_sample_size",
                "date_adjusted_difference",
                "date_adjusted_p_value",
                "date_adjusted_ci_lower",
                "date_adjusted_ci_upper"
            ]
        ].round(4).to_string(index=False)
    )

    print("\n5. OUTLIER SENSITIVITY ANALYSIS")
    print("-" * 80)

    for metric, value in sensitivity.items():
        print(f"{metric}: {value:,.4f}")

    # Save sensitivity metrics for the primary outcome.
    for metric, value in sensitivity.items():

        results_df.loc[
            results_df["outcome"] == "total_edits",
            metric
        ] = value

    # Validate the aggregate output.
    if len(results_df) != len(OUTCOMES):
        raise ValueError("Unexpected number of outcomes.")

    if not results_df["welch_p_value"].between(0, 1).all():
        raise ValueError("Invalid p-values.")

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    results_df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\nEXPERIMENT ANALYSIS SUMMARY")
    print("-" * 65)

    print(f"Participants analyzed: {len(df):,}")
    print(f"Outcomes analyzed: {len(results_df)}")
    print(f"Bootstrap iterations: {BOOTSTRAP_REPS:,}")
    print(f"Significance level: {ALPHA}")
    print(f"Random seed: {RANDOM_SEED}")

    print(f"\nOutput generated: {OUTPUT_FILE}")
    print("Historical experiment analysis completed successfully.")


if __name__ == "__main__":
    main()
