
# Data Sources

## 1. Overview

This project combines two independent real-world datasets to support product growth analytics, engagement analysis, historical experiment evaluation, and future experiment planning.

| Dataset | Source | Sample | Purpose |
|---|---|---:|---|
| Modern Wikipedia cohorts | Wikimedia Action API | 2,000 users | Activation, retention, and engagement |
| Historical onboarding experiment | Harvard Dataverse | 1,967 participants | Randomized experiment evaluation |

## 2. Modern Wikipedia Data

### Source

- Provider: Wikimedia
- Platform: English Wikipedia
- API endpoint: https://en.wikipedia.org/w/api.php
- API documentation: https://www.mediawiki.org/wiki/API:Main_page

### Data Collection

Python extraction scripts retrieve user registration records and article contribution events from the Wikimedia Action API.

The analytical dataset contains 2,000 registered users across eight weekly registration cohorts in 2026.

User article contribution behavior is evaluated over a 35-day observation window.

### Processed Files

| File | Description |
|---|---|
| modern_users.csv | User registrations and cohort assignments |
| modern_article_edits.csv | Article revision events associated with sampled users |
| modern_activity_coverage.csv | Contribution extraction coverage and user-level article edit counts |

### Analytical Applications

- User activation within 24 hours
- Repeat contribution behavior
- Daily and weekly retention
- User segmentation
- Contributor concentration
- Baseline activation estimation

## 3. Historical Wikipedia Onboarding Experiment

### Dataset

Replication Data for: The Wikipedia Adventure: Field Evaluation of an Interactive Tutorial for New Users.

Repository: Harvard Dataverse

Dataset DOI:
https://doi.org/10.7910/DVN/6HPRIG

### Original Research

Narayan, S., Orlowitz, J., Morgan, J., Hill, B. M., and Shaw, A. (2017).

The Wikipedia Adventure: Field Evaluation of an Interactive Tutorial for New Users.

Proceedings of the 2017 ACM Conference on Computer-Supported Cooperative Work and Social Computing.

Paper DOI:
https://doi.org/10.1145/2998181.2998307

### Experiment Description

The historical field experiment evaluated an interactive onboarding tutorial developed for new Wikipedia contributors.

The dataset includes:

- 1,967 experiment participants
- 1,751 participants invited to the tutorial
- 216 control participants
- 386 tutorial participants
- 181 participants reaching the final tutorial mission

The historical experiment outcomes include editing activity during the 180 days following enrollment and a measure of edit quality.

### Source Files

| File | Description |
|---|---|
| twa.RData | Original experiment dataset |
| twa_analysis.R | Original research analysis script |
| README.rst | Dataset documentation |
| experiment_participants.csv | Processed experiment dataset used by this project |

### Analytical Applications

- Treatment and control comparisons
- Tutorial participation analysis
- Statistical significance testing
- Bootstrap confidence intervals
- Multiple-testing correction
- Sensitivity and robustness analysis

## 4. Dataset Independence

The modern 2026 registration cohorts and the historical onboarding experiment are separate analytical populations.

Historical experiment results are not treated as causal estimates for the modern cohorts.

The modern activation rate is used as a reference baseline when designing a hypothetical future experiment.

## 5. Data Governance

Raw and processed user-level datasets are excluded from the public Git repository.

The project publishes aggregate analytical results, source code, SQL transformations, documentation, and report previews.

Database credentials are stored in a local environment file and excluded from version control.

Users reproducing this project should retrieve source data from the original providers and review the applicable usage and redistribution terms.

## 6. Limitations

- The modern sample does not represent all Wikipedia users.
- Article contribution metrics do not capture every possible form of engagement.
- Historical experiment results may not generalize to contemporary users.
- The original experimental groups have unequal sample sizes.
- Future experiment planning figures are hypothetical estimates, not guaranteed business outcomes.
