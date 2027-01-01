
# System Architecture

## 1. Overview

Digital Product Growth Intelligence is an end-to-end product analytics and experimentation project built using real-world Wikipedia data.

The platform integrates modern user registration and contribution data with a separate historical randomized onboarding experiment to support product growth analysis, engagement diagnostics, experiment evaluation, and future experiment planning.

## 2. Architecture Diagram

```mermaid
flowchart TD
    A[Wikimedia API] --> C[Python Extraction]
    B[Historical Experiment Dataset] --> C
    C --> D[Raw and Processed CSV Data]
    D --> E[Python Data Ingestion]
    E --> F[(PostgreSQL Raw Schema)]
    F --> G[SQL Transformations]
    G --> H[(PostgreSQL Analytics Schema)]
    H --> I[Product Analytics Marts]
    H --> J[Experimentation Analysis]
    J --> K[Statistical Results and Power Analysis]
    K --> M[Experiment Reporting Marts]
    I --> N[Power BI Report]
    M --> N
    N --> O[Product Growth and Experiment Decisions]
```

## 3. Architecture Components

| Layer | Technology | Responsibility |
|---|---|---|
| Data Sources | Wikimedia API and historical experiment dataset | Provide registration, contribution, and experiment data |
| Extraction | Python, Requests, Pyreadr | Retrieve and prepare source data |
| Storage | CSV and PostgreSQL | Store extracted records and structured analytical data |
| Transformation | SQL and Python | Build analytical tables and reporting marts |
| Validation | SQL and Python | Check completeness, consistency, uniqueness, and metric accuracy |
| Experimentation | SciPy and Statsmodels | Evaluate experiment outcomes and estimate future sample requirements |
| Business Intelligence | Power BI | Present interactive product metrics and experiment insights |
| Version Control | Git and GitHub | Maintain source code and project documentation |

## 4. Database Design

The PostgreSQL database uses two primary schemas.

### Raw Schema

Stores structured source records:

- modern_users
- modern_article_edits
- modern_activity_coverage
- experiment_participants

### Analytics Schema

Contains analytical dimensions, fact tables, reporting marts, and experiment analysis results.

Core analytical tables include:

- dim_date
- dim_user
- fact_user_activity
- fact_experiment

## 5. Analytical Workstreams

### Product Growth Analytics

- User registration analysis
- 24-hour activation
- Activation funnel analysis
- Cohort-level performance

### Retention and Engagement

- Daily and weekly retention
- Contributor concentration
- User segmentation
- Repeat contribution behavior

### Experiment Evaluation

- Historical randomized experiment analysis
- Treatment and control comparisons
- Statistical significance testing
- Multiple-testing correction
- Sensitivity analysis

### Experiment Planning

- Baseline activation estimation
- Minimum detectable effect scenarios
- Statistical power analysis
- Required sample size estimation

## 6. Business Intelligence Layer

The Power BI report consists of four pages:

1. Growth Overview
2. Retention & Engagement
3. Experiment Evaluation
4. Decision & Experiment Planning

Together, these pages connect descriptive analytics, statistical evaluation, and forward-looking product decisions.

## 7. Data Governance

Raw and processed user-level datasets, local credentials, and unpublished Power BI files are excluded from version control.

The repository provides analytical source code, SQL transformations, documentation, aggregate experiment results, and report previews.

## 8. Architecture Scope

The modern user cohort analysis and historical randomized experiment represent separate datasets and analytical contexts.

The historical experiment informs experimentation methodology, while the modern cohort activation rate provides a baseline for future experiment planning.

The implementation uses batch-oriented data extraction and analytical processing rather than a continuous streaming architecture.
