
# Digital Product Growth Intelligence

**End-to-End Product Analytics, A/B Testing, and Experiment Planning Platform**

`Python` · `PostgreSQL` · `SQL` · `Power BI` · `Statistical Analysis` · `REST API`

## Executive Summary

Digital Product Growth Intelligence is an end-to-end analytics project that investigates user activation, retention, and engagement using real-world Wikipedia data.

The project integrates contemporary user behavior analytics with the evaluation of a published historical randomized onboarding experiment, translating analytical findings into actionable product growth recommendations and statistically informed future experiment designs.

### Key Results

| Metric | Result |
|---|---:|
| Modern registered users analyzed | 2,000 |
| Weekly registration cohorts | 8 |
| 24-hour activation rate | 11.25% |
| Day 7 retention | 0.89% |
| Zero activity rate | 87.05% |
| Article contribution events | 2,792 |
| Historical experiment participants | 1,967 |
| Observed primary experiment lift | +32.31% |
| Primary outcome p-value | 0.2081 |
| Required participants for a +2 pp activation experiment | 8,424 |

**Key recommendation:** Prioritize first-day activation, investigate sustained engagement barriers, and evaluate onboarding improvements through an adequately powered randomized experiment.

## Power BI Report

[View the complete four-page report (PDF)](reports/digital_product_growth_intelligence.pdf)

### 1. Growth Overview

Tracks registration volumes, activation, user contributions, conversion funnels, and weekly activation trends.

![Growth Overview](reports/screenshots/01_growth_overview.png)

### 2. Retention and Engagement

Analyzes cohort retention, user segmentation, repeat engagement, and contributor concentration.

![Retention and Engagement](reports/screenshots/02_retention_engagement.png)

### 3. Experiment Evaluation

Evaluates a historical randomized onboarding experiment through statistical testing, tutorial participation analysis, confidence intervals, and sensitivity analysis.

![Experiment Evaluation](reports/screenshots/03_experiment_evaluation.png)

### 4. Decision and Experiment Planning

Compares minimum detectable effect scenarios, required sample sizes, target activation rates, and hypothetical incremental activations.

![Decision and Experiment Planning](reports/screenshots/04_experiment_planning.png)

## Business Problem

Digital products often attract new users without successfully converting them into consistently engaged contributors.

This project investigates four business questions:

1. How effectively are registered users converted into active contributors?
2. Where does engagement decline after initial activation?
3. Did a historical onboarding intervention improve contribution behavior?
4. How should a future experiment be designed to measure meaningful activation improvements?

## Key Findings

### 1. Initial activation is a major growth opportunity

Only 225 of 2,000 sampled registered users contributed within their first 24 hours, resulting in an activation rate of 11.25%.

Additionally, 87.05% of sampled users recorded no eligible article contributions during the 35-day observation window.

### 2. Sustained engagement remains limited

Day 7 retention was 0.89%, while the top contributor accounted for 43.23% of observed article edits.

These results highlight the importance of evaluating engagement distribution and retention alongside total contribution volume.

### 3. The historical experiment produced inconclusive results

The onboarding intervention was associated with an observed 32.31% increase in mean total edits.

However, the primary outcome was not statistically significant at the 5% significance level (p = 0.2081).

A positive observed lift alone is insufficient evidence to justify a full intervention rollout.

### 4. Future experiments require explicit sample size planning

Using the modern activation baseline of 11.25%, a future experiment designed to detect a 2 percentage-point improvement requires approximately 8,424 participants under the stated statistical assumptions.

## System Architecture

```mermaid
flowchart TD
    A[Wikimedia Action API] --> C[Python Data Extraction]
    B[Harvard Dataverse Experiment Data] --> C
    C --> D[Raw and Processed Data]
    D --> E[Python Data Ingestion]
    E --> F[(PostgreSQL Raw Schema)]
    F --> G[SQL Transformations]
    G --> H[(Analytics Schema)]
    H --> I[Product Analytics Marts]
    H --> J[Statistical Experimentation]
    J --> K[Experiment Results and Power Analysis]
    K --> M[(Experiment Reporting Marts)]
    I --> N[Power BI]
    M --> N
    N --> O[Product Growth Recommendations]
```

The implementation separates source ingestion, analytical modeling, statistical analysis, and business reporting.

## Technology Stack

| Component | Technology |
|---|---|
| Data extraction | Python, Requests, Wikimedia Action API |
| Historical data processing | Pyreadr, Pandas |
| Relational database | PostgreSQL |
| Data ingestion | Psycopg |
| Analytical transformations | SQL |
| Statistical analysis | SciPy, Statsmodels |
| Business intelligence | Power BI, DAX |
| Configuration | Python-dotenv |
| Version control | Git, GitHub |

## Data Engineering

The project implements a batch-oriented data pipeline with separate extraction, ingestion, transformation, and validation stages.

The analytical database contains 19 explicitly defined tables and views across three schemas.

| Schema | Objects | Purpose |
|---|---:|---|
| raw | 4 tables | Structured source data |
| analytics | 4 tables and 2 views | Analytical models and metric calculations |
| mart | 7 views and 2 tables | Reporting and published statistical results |

### Analytical Models

- Date dimension
- User dimension
- User activity fact table
- Historical experiment fact table
- User engagement view
- Product KPI summary view

### Reporting Marts

- Product overview
- Product KPIs
- Activation funnel
- Retention cohorts
- User segments
- Onboarding funnel
- Experiment group summary
- Experiment results
- Experiment power analysis

## Statistical Experimentation

The historical randomized experiment contains 1,967 participants, comprising 1,751 invited participants and 216 control participants.

The analysis evaluates invitation-based treatment groups rather than assuming that voluntarily starting the tutorial is randomized.

### Experiment Results

| Outcome | Observed Relative Difference | Unadjusted Welch p-value |
|---|---:|---:|
| Total Edits | +32.31% | 0.2081 |
| Article Edits | +39.47% | 0.1572 |
| Talk Page Edits | +31.90% | 0.3698 |
| Quality Score | -6.08% | 0.3416 |

No evaluated outcome was statistically significant at the 5% significance level under the implemented decision rule.

### Statistical Methods

- Welch's independent-samples t-test
- Bootstrap confidence intervals
- Mann-Whitney U test
- Rank-biserial correlation
- Holm multiple-testing correction
- Enrollment-date-adjusted analysis
- Outlier sensitivity analysis
- Statistical power and sample size estimation

The historical experiment provides evidence for evaluating onboarding interventions, but its results are not assumed to directly generalize to the modern user cohorts.

## Future Experiment Design

| Target Lift | Target Activation Rate | Required Users per Group | Total Participants |
|---|---:|---:|---:|
| +1 percentage point | 12.25% | 16,271 | 32,542 |
| +2 percentage points | 13.25% | 4,212 | 8,424 |
| +3 percentage points | 14.25% | 1,935 | 3,870 |

Planning assumptions:

- Baseline activation: 11.25%
- Significance level: 5%
- Target statistical power: 80%
- Equal allocation between treatment and control groups

The +2 percentage-point scenario is a reference planning scenario, not a forecast of guaranteed intervention performance.

## Repository Structure

```text
digital-product-growth-intelligence/
├── docs/
│   ├── architecture.md
│   ├── data_sources.md
│   ├── data_dictionary.md
│   └── methodology.md
├── reports/
│   ├── digital_product_growth_intelligence.pdf
│   ├── experiment_results.csv
│   ├── experiment_power_analysis.csv
│   └── screenshots/
├── sql/
│   ├── schema/
│   ├── transformations/
│   ├── analytics/
│   └── validation/
├── src/
│   ├── extraction/
│   ├── transformation/
│   └── experimentation/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Reproducing the Analytical Pipeline

### Prerequisites

- Python 3.12
- PostgreSQL 17
- PostgreSQL command-line client (`psql`)
- Internet access to the source datasets
- Power BI Desktop, if recreating the interactive report

### 1. Configure the Python environment

Run the following commands from the project root using PowerShell:

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
```

### 2. Configure environment variables

```powershell
Copy-Item .env.example .env
```

Update the `.env` file with local PostgreSQL credentials and Wikimedia API contact information.

Create the PostgreSQL database `product_growth` and a database user with permission to create the required schemas, tables, and views.

### 3. Prepare source data directories

```powershell
New-Item -ItemType Directory -Force -Path "data/raw","data/processed","data/raw/experiment"
```

Download the historical replication dataset from Harvard Dataverse:

https://doi.org/10.7910/DVN/6HPRIG

Store the downloaded archive at `data/raw/dataverse_files.zip` and ensure that the original experiment files, including `twa.RData`, are available in `data/raw/experiment/`.

### 4. Execute data extraction

```powershell
python src/extraction/extract_experiment.py

python src/extraction/extract_registrations.py

python src/extraction/extract_contributions.py
```

The Wikimedia extraction uses the registration cohort configuration defined in the source scripts.

### 5. Initialize the database and ingest data

Configure the database connection arguments:

```powershell
$dbArgs = @(
    "-h", "localhost",
    "-p", "5432",
    "-U", "product_dev",
    "-d", "product_growth",
    "-v", "ON_ERROR_STOP=1"
)
```

Adjust these values if your local environment differs.

```powershell
psql @dbArgs -f sql/schema/01_create_tables.sql

python src/transformation/load_raw.py
```

### 6. Build analytical models and reporting marts

```powershell
psql @dbArgs -f sql/transformations/01_build_analytics.sql

psql @dbArgs -f sql/transformations/02_build_product_marts.sql
```

### 7. Validate analytical data

```powershell
psql @dbArgs -f sql/validation/01_validate_analytics.sql

psql @dbArgs -f sql/analytics/01_product_diagnostics.sql
```

### 8. Run statistical analysis

```powershell
python src/experimentation/analyze_experiment.py

python src/experimentation/design_future_experiment.py
```

These scripts generate the following aggregate outputs:

- `reports/experiment_results.csv`
- `reports/experiment_power_analysis.csv`

### 9. Publish experiment results

```powershell
psql @dbArgs -f sql/transformations/03_publish_experiment_results.sql

psql @dbArgs -f sql/validation/02_validate_marts.sql
```

Run the publishing script from the project root because its PostgreSQL COPY commands reference files under `reports/`.

The publishing script replaces existing rows in the two experiment reporting tables.

### 10. Review the report

The complete Power BI report is available as a PDF, together with individual dashboard screenshots.

To recreate the interactive report, connect Power BI Desktop to your local PostgreSQL database and use the reporting objects under the `mart` schema.

The unpublished PBIX file and user-level data are excluded from this repository.

## Data Quality

The project includes validation procedures for:

- User and participant uniqueness
- Source-to-database reconciliation
- Contribution event consistency
- Extraction coverage
- Registration cohort assignment
- Calendar continuity
- Analytical observation windows
- Reporting metrics

## Documentation

- [System Architecture](docs/architecture.md)
- [Data Sources](docs/data_sources.md)
- [Data Dictionary](docs/data_dictionary.md)
- [Analytical Methodology](docs/methodology.md)

## Data Sources

### Modern User Behavior

English Wikipedia, Wikimedia Action API.

- https://en.wikipedia.org/w/api.php
- https://www.mediawiki.org/wiki/API:Main_page

### Historical Experiment

Narayan, S., Orlowitz, J., Morgan, J., Hill, B. M., and Shaw, A. (2017).

The Wikipedia Adventure: Field Evaluation of an Interactive Tutorial for New Users.

Proceedings of the 2017 ACM Conference on Computer-Supported Cooperative Work and Social Computing.

- [Original Research Paper](https://doi.org/10.1145/2998181.2998307)
- [Harvard Dataverse Replication Dataset](https://doi.org/10.7910/DVN/6HPRIG)

## Limitations

- Modern user behavior analytics are observational.
- Historical and modern datasets represent separate populations.
- The original experiment has an imbalanced treatment allocation.
- Contribution outcomes may be skewed and affected by highly active users.
- Power analysis results depend on the specified design assumptions.
- Re-extraction from the Wikimedia API may produce differences from the original dataset snapshot.
- The project is a batch analytics implementation, not a continuously operating real-time system.

## Data Governance

The public repository excludes local credentials, virtual environments, raw and processed user-level datasets, and unpublished Power BI files.

Published materials include source code, aggregate statistical results, documentation, and report previews.

Original datasets remain subject to their respective source usage and redistribution terms.

## Author

**Jananya Harshni**

M.S. Data Science, Analytics and Engineering  
Computing and Decision Analytics  
Arizona State University
