
# Analytical Methodology

## 1. Business Objective

The project is designed to answer four product analytics questions:

1. How effectively are newly registered users activated?
2. How consistently do activated users return and contribute?
3. Did a historical onboarding intervention improve engagement?
4. How should a future activation experiment be designed?

## 2. Product Analytics

The modern analytical sample consists of 2,000 Wikipedia users across eight weekly registration cohorts.

Contribution behavior is analyzed using a 35-day observation window.

### Key Metrics

| Metric | Definition |
|---|---|
| Registered Users | Number of sampled registered users |
| Activated Users | Users making an eligible article contribution within 24 hours of registration |
| Activation Rate | Activated users divided by registered users |
| 35-Day Contributors | Users contributing within the 35-day observation window |
| Zero Activity Rate | Proportion of users without a captured eligible contribution during the observation window |
| Article Edits | Total eligible article revision events |

### Observed Results

| Metric | Value |
|---|---:|
| Registered Users | 2,000 |
| Activated Users | 225 |
| 24-Hour Activation Rate | 11.25% |
| 35-Day Contributors | 259 |
| Total Article Edits | 2,792 |
| Zero Activity Users | 1,741 |
| Zero Activity Rate | 87.05% |

These findings identify initial activation as an important product growth opportunity.

## 3. Retention and Engagement

The project analyzes daily and weekly contribution-based retention across registration cohorts.

The reporting layer includes:

- Day 1, Day 7, and Day 30 retention
- Weekly retention from Week 0 through Week 4
- Repeat contribution behavior
- User engagement segments
- Contributor concentration

Retention windows, eligibility rules, and denominator calculations are implemented in the SQL analytical transformations.

### Observed Results

| Metric | Value |
|---|---:|
| Day 1 Retention | 5.78% |
| Day 7 Retention | 0.89% |
| Day 30 Retention | 0.89% |
| Top Contributor Edit Share | 43.23% |

The results indicate low sustained engagement and a concentration of editing activity among highly active contributors.

## 4. Historical Experiment Evaluation

### Experiment Population

The historical randomized onboarding experiment contains 1,967 participants.

- Invited group: 1,751 participants
- Control group: 216 participants

The analysis compares invitation-based treatment groups within the supplied replication sample rather than treating tutorial participation itself as randomized.

### Tutorial Engagement

- Invited participants: 1,751
- Tutorial participants: 386
- Tutorial start rate: 22.04%
- Final mission reached: 181 participants

### Experiment Outcomes

The primary outcome is total edits.

Secondary outcomes include:

- Article edits
- Talk page edits
- Edit quality score

### Statistical Methods

- Descriptive group statistics
- Welch's independent-samples t-test
- Bootstrap confidence intervals
- Mann-Whitney U test
- Rank-biserial correlation
- Holm multiple-testing correction
- Enrollment-date-adjusted analysis
- Outlier sensitivity analysis

Welch's t-test is used to accommodate unequal group sizes and potentially unequal variances.

Sensitivity analyses assess whether estimated effects are consistent across alternative analytical approaches.

### Observed Results

| Outcome | Relative Difference | Unadjusted Welch p-value |
|---|---:|---:|
| Total Edits | +32.31% | 0.2081 |
| Article Edits | +39.47% | 0.1572 |
| Talk Page Edits | +31.90% | 0.3698 |
| Quality Score | -6.08% | 0.3416 |

Secondary outcome interpretation accounts for multiple testing using Holm-adjusted p-values.

No evaluated outcome was statistically significant at the 5% significance level under the implemented decision rule.

### Interpretation

The intervention produced positive observed differences in editing activity, but the experiment did not establish a statistically significant improvement.

This is an inconclusive result rather than proof that the intervention has no effect.

## 5. Future Experiment Planning

A future experiment is designed around improving the modern 24-hour activation rate.

### Planning Assumptions

- Baseline activation rate: 11.25%
- Primary metric: 24-hour activation
- Significance level: 5%
- Target statistical power: 80%
- Group allocation: 1:1
- Effect size measure: Cohen's h

### Sample Size Scenarios

| Absolute Lift | Target Activation | Users per Group | Total Participants |
|---|---:|---:|---:|
| +1 percentage point | 12.25% | 16,271 | 32,542 |
| +2 percentage points | 13.25% | 4,212 | 8,424 |
| +3 percentage points | 14.25% | 1,935 | 3,870 |

The +2 percentage-point scenario is retained as a reference planning scenario.

Under this assumed improvement, the hypothetical incremental activation rate is 20 additional activated users per 1,000 treated registrations.

The actual effect must be established by a future randomized experiment.

## 6. Product Recommendations

1. Investigate barriers to first-day contribution.
2. Prioritize onboarding improvements targeting initial activation.
3. Monitor repeat contribution and longer-term retention.
4. Evaluate contributor concentration alongside aggregate edit volume.
5. Conduct an adequately powered randomized experiment before broader intervention rollout.

## 7. Data Validation

Validation is performed across the extraction, ingestion, analytical transformation, and reporting stages.

Checks cover:

- Participant and user uniqueness
- Record reconciliation
- Contribution event consistency
- Extraction coverage
- Calendar continuity
- Registration cohort assignment
- Analytical observation windows
- Reporting metric consistency

Database validation scripts are maintained under `sql/validation/`.

## 8. Limitations

- Modern cohort metrics are observational and do not establish causal relationships.
- The historical experiment and modern cohorts represent separate populations.
- The historical treatment and control groups are imbalanced.
- Editing outcomes may have skewed distributions and influential observations.
- Future sample size estimates depend on the stated statistical assumptions.
- The workflow is batch-oriented, and the reported metrics describe the extracted dataset snapshot.
