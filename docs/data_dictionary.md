
# Data Dictionary

## 1. Modern User Registration Data

File: `data/processed/modern_users.csv`

Grain: One row per sampled registered user.

| Column | Description |
|---|---|
| user_id | Unique Wikipedia user identifier |
| registration_log_id | Identifier of the registration log event |
| registered_at | User registration timestamp |
| cohort_week | Weekly registration cohort |

## 2. Modern Article Contribution Data

File: `data/processed/modern_article_edits.csv`

Grain: One row per captured article revision event.

| Column | Description |
|---|---|
| revision_id | Unique revision identifier |
| user_id | Identifier of the contributing user |
| page_id | Identifier of the edited Wikipedia page |
| namespace | MediaWiki namespace associated with the revision |
| event_timestamp | Timestamp of the contribution event |
| batch_id | Identifier of the extraction batch |

## 3. Modern Activity Coverage

File: `data/processed/modern_activity_coverage.csv`

Grain: One row per sampled user.

| Column | Description |
|---|---|
| user_id | Unique Wikipedia user identifier |
| cohort_week | Weekly registration cohort |
| article_edit_count | Number of extracted article contribution events |
| extraction_complete | Indicator of completed contribution extraction |

Extraction completeness must be distinguished from the absence of user activity.

## 4. Historical Experiment Participants

File: `data/processed/experiment_participants.csv`

Grain: One row per historical experiment participant.

| Column | Description |
|---|---|
| user_id | Unique participant identifier |
| enrollment_date | Date of enrollment in the historical study |
| treatment | Indicator of assignment to the invitation group |
| played_tutorial | Indicator of tutorial participation |
| tutorial_level | Highest tutorial mission reached; valid levels range from 0 to 7 |
| total_edits | Total eligible edits during the 180-day follow-up period |
| article_edits | Article-page edits during the follow-up period |
| talk_page_edits | Eligible discussion-page edits during the follow-up period |
| quality_score | Edit quality measure based on word persistence |

## 5. Experiment Results

File: `reports/experiment_results.csv`

Grain: One row per evaluated experiment outcome.

### Outcome and Group Statistics

| Column | Description |
|---|---|
| outcome | Experiment outcome identifier |
| outcome_type | Primary or secondary outcome classification |
| control_n | Number of control observations used for the outcome |
| invited_n | Number of invited observations used for the outcome |
| control_mean | Control group average |
| invited_mean | Invited group average |
| control_median | Control group median |
| invited_median | Invited group median |
| control_std | Control group standard deviation |
| invited_std | Invited group standard deviation |
| mean_difference | Difference between invited and control group means |
| relative_difference_pct | Relative percentage difference between group means |

### Statistical Inference

| Column | Description |
|---|---|
| welch_t_statistic | Welch's t-test statistic |
| welch_p_value | Unadjusted Welch's test p-value |
| welch_ci_lower | Lower confidence interval bound for the mean difference |
| welch_ci_upper | Upper confidence interval bound for the mean difference |
| bootstrap_ci_lower | Lower bootstrap confidence interval bound |
| bootstrap_ci_upper | Upper bootstrap confidence interval bound |
| mann_whitney_u | Mann-Whitney U test statistic |
| mann_whitney_p_value | Mann-Whitney U test p-value |
| rank_biserial_correlation | Rank-based effect size |
| holm_adjusted_p_value | P-value adjusted using the Holm correction |
| significant_at_5pct | Statistical significance indicator under the implemented decision rule |

### Date-Adjusted Analysis

| Column | Description |
|---|---|
| adjusted_sample_size | Number of observations used in the adjusted analysis |
| adjusted_control_n | Control observations used in the adjusted analysis |
| adjusted_invited_n | Invited observations used in the adjusted analysis |
| date_adjusted_difference | Estimated difference after accounting for enrollment date |
| date_adjusted_p_value | P-value for the date-adjusted estimate |
| date_adjusted_ci_lower | Lower confidence interval bound for the adjusted estimate |
| date_adjusted_ci_upper | Upper confidence interval bound for the adjusted estimate |

### Outlier Sensitivity Analysis

| Column | Description |
|---|---|
| largest_invited_total_edits | Largest observed total edit count in the invited group |
| original_mean_difference | Original estimated mean difference |
| invited_mean_without_largest | Invited group mean after removing the largest observation |
| mean_difference_without_largest | Estimated mean difference after removing the largest invited observation |

Sensitivity-specific fields may be unavailable for outcomes to which the corresponding analysis was not applied.

## 6. Future Experiment Power Analysis

File: `reports/experiment_power_analysis.csv`

Grain: One row per experiment planning scenario.

| Column | Description |
|---|---|
| scenario_type | Experiment planning scenario classification |
| baseline_activation_pct | Baseline activation rate expressed as a percentage |
| target_activation_pct | Hypothetical target activation rate |
| absolute_lift_pp | Absolute improvement in percentage points |
| relative_lift_pct | Relative improvement compared with the baseline |
| cohens_h | Standardized effect size for the difference between proportions |
| significance_level | Significance threshold used for sample size estimation |
| target_power_pct | Target statistical power expressed as a percentage |
| achieved_power_pct | Calculated power at the estimated sample size |
| control_sample_size | Required control group size |
| treatment_sample_size | Required treatment group size |
| total_sample_size | Total participants required across both groups |
| hypothetical_incremental_activations_per_1000 | Expected additional activations per 1,000 treated users under the assumed lift |
| recommended_planning_scenario | Indicator of the selected reference planning scenario |

## 7. Data Conventions

- Fields ending in `_pct` represent percentage-scale values.
- Fields ending in `_pp` represent absolute percentage-point differences.
- P-values and significance levels are expressed as proportions between 0 and 1.
- Missing statistical or sensitivity-analysis values must not automatically be interpreted as zero.
- Modern and historical user identifiers belong to separate analytical populations.
- Aggregate results are published without individual user-level records.
