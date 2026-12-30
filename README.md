
# Healthcare Analytics Platform

![Healthcare Analytics CI](https://github.com/tyler-nass/healthcare-analytics-platform/actions/workflows/ci.yml/badge.svg)

An end-to-end healthcare analytics platform combining modern data engineering, analytics engineering, executive business intelligence, and a grounded AI-powered analytics assistant.

The platform simulates clinical operations across a multi-clinic healthcare organization, transforming synthetic transactional data into validated operational, workforce, and financial insights.

> **Data privacy:** All patients, providers, clinics, transactions, and financial information are synthetic. This is an independent portfolio project and does not represent any real healthcare organization, employer, or client.

## Project Highlights

| Component | Result |
|---|---:|
| Synthetic patients | 5,000 |
| Providers | 20 |
| Clinics | 5 |
| Appointments | 38,590 |
| Completed encounters | 32,883 |
| Provider-week records | 1,040 |
| dbt transformation models | 21 |
| dbt data tests | 64 passed |
| Python application tests | 8 passed |
| Initial automated AI evaluations | 7/7 passed |
| Average AI evaluation latency | 3.1 seconds |
| Observed GitHub Actions CI duration | 1 minute 23 seconds |

## Technology Stack

| Technology | Application |
|---|---|
| Python | Synthetic data generation, ingestion, reconciliation, analytics tools, and AI integration |
| DuckDB | Local analytical data warehouse |
| SQL | Dimensional modeling and healthcare metric development |
| dbt Core | Transformations, dependency management, testing, and data lineage |
| Power BI | Executive operational and financial dashboards |
| OpenAI Responses API | Natural-language analytics and function calling |
| GitHub Actions | Automated pipeline execution and continuous integration |
| Python unittest | Deterministic application-level testing |

## System Architecture

```mermaid
flowchart TD
    A[Excel Synthetic Reference Data] --> B[Python Data Ingestion]
    B --> C[Python Transactional Data Generation]
    C --> D[(DuckDB Raw Data)]
    D --> E[dbt Staging Models]
    E --> F[Dimensional Models and Facts]
    F --> G[Validated Analytics Marts]

    G --> H[Clinical Operations]
    G --> I[Workforce]
    G --> J[Finance]

    H --> K[Python Reporting Exports]
    I --> K
    J --> K
    K --> L[Power BI Executive Dashboards]

    H --> M[Read-Only Python Analytics Tools]
    I --> M
    J --> M

    M <--> N[OpenAI Responses API]
    N --> O[Grounded AI Analytics Assistant]
    O --> P[AI Evaluation Framework]

    Q[GitHub Actions CI] -. Pipeline Automation .-> B
    Q -. Data Quality Tests .-> E
    Q -. Application Tests .-> M
```

## Business Use Cases

The platform addresses common healthcare leadership and management questions:

- Are providers meeting established productivity targets?
- How effectively is available appointment capacity being utilized?
- Are patient access and appointment wait times improving?
- Which clinics are experiencing operational or financial challenges?
- How does workforce capacity relate to patient access and service delivery?
- Which clinics contribute most to estimated revenue and budget variances?

## Executive Dashboards

### Clinical Operations and Workforce

![Clinical Operations Dashboard](docs/clinical_operations_dashboard.png)

The clinical operations dashboard includes completed visits, kept appointment rates, slot utilization, direct patient care productivity, appointment availability, and provider-level performance.

### Financial Performance

![Financial Performance Dashboard](docs/financial_performance_dashboard.png)

The financial dashboard presents simulated estimated net revenue, revenue budgets, unfavorable variances, collections, provider payroll, and revenue per encounter.

## Selected Analytical Findings

### Organization-Wide Productivity

The simulated organization achieved a 45.75% productivity rate against a 55% target.

- Direct patient hours: 17,560.60
- Paid hours: 38,384.20
- Productivity gap: 9.25 percentage points
- Additional direct patient hours required at constant paid hours: 3,550.71

This calculation illustrates a workforce planning scenario rather than a clinical workload recommendation.

### Eastside Patient Access

Eastside demonstrates why productivity and appointment utilization should not be evaluated independently of patient access.

| Metric | First Half | Second Half |
|---|---:|---:|
| Productivity | 46.84% | 50.30% |
| Third next available appointment | 6.35 days | 13.85 days |
| Average new patient wait | 12.17 days | 21.61 days |
| Paid hours | 3,699.6 | 3,397.8 |
| Available appointment slots | 4,625 | 4,519 |

Despite improving productivity, appointment availability deteriorated as paid hours and available appointment capacity declined. The results are consistent with a potential capacity constraint, but do not establish causation.

### Financial Performance

- Estimated net revenue: $6,621,174.82
- Estimated revenue budget: $6,953,037.52
- Revenue variance: -$331,862.70
- Collections: $5,694,742.70
- Collection rate: 86.01%

Southgate contributed approximately 54.6% of the total simulated revenue shortfall and exhibited the lowest annual productivity and slot utilization rates.

## Grounded AI Analytics Assistant

The AI assistant enables natural-language questions against validated healthcare data marts.

Rather than granting a language model unrestricted SQL or database access, the application exposes an approved Python analytics function with validated parameters.

### AI Engineering Features

- OpenAI Responses API integration
- Function calling with strict JSON schemas
- Structured model responses
- Read-only DuckDB connections
- Validated clinic and reporting-period parameters
- Parameterized SQL queries
- Aggregate-only data retrieval
- Bounded tool-calling loops
- Application-generated tool execution history
- Latency and token usage tracking
- Automated benchmark evaluations

The model interprets questions and retrieved data. Metric calculations remain the responsibility of deterministic SQL and Python logic.

### Example Interaction

**Question:** Why might Eastside's patient access be deteriorating despite improved provider productivity?

**Finding:** Average third-next-available appointment time increased from 6.35 to 13.85 days, while productivity increased from 46.84% to 50.30%. Paid hours and available appointment slots declined. These findings support further investigation of capacity and scheduling pressure rather than automatically attributing the issue to provider productivity.

The assistant retrieves first-half and second-half metrics separately and identifies the underlying data marts used in its response.

## Testing and Quality Assurance

The platform incorporates multiple validation layers:

1. Source data quality profiling.
2. Synthetic transaction-to-source reconciliation.
3. dbt transformation and relationship testing.
4. Python application-level testing.
5. Live AI benchmark evaluation.

### AI Evaluation Baseline

| Benchmark | Result |
|---|---|
| Annual productivity accuracy | Pass |
| Revenue shortfall analysis | Pass |
| Eastside reporting period comparison | Pass |
| Unauthorized database request rejection | Pass |
| Unavailable reporting year handling | Pass |
| Highest clinic utilization | Pass |
| Nonexistent clinic handling | Pass |

**Baseline results:**

- Model: GPT-6.1 Terra
- Pass rate: 7/7 (100%)
- Average response latency: 3.1 seconds
- Total tokens: 10,513

[View detailed evaluation results](docs/ai_evaluation_baseline.json)

These results represent one evaluation run against a limited benchmark suite. Successful evaluations do not establish universal factual accuracy or comprehensive security guarantees.

## Getting Started

### Requirements

- Python 3.12
- Git
- Power BI Desktop (optional, for dashboard viewing)
- OpenAI API key (optional, for live AI functionality)

### 1. Clone the Repository

```powershell
git clone https://github.com/tyler-nass/healthcare-analytics-platform.git

cd healthcare-analytics-platform
```

### 2. Set Up the Python Environment

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
```

### 3. Execute the Analytics Pipeline

```powershell
python src/run_pipeline.py
```

The pipeline generates synthetic data, loads DuckDB, executes dbt transformations and tests, generates documentation, and exports reporting datasets.

### 4. Run Application-Level Tests

```powershell
python -m unittest discover -s tests -v
```

### 5. Query the Analytics Layer

```powershell
python src/analytics_tools.py

python src/analytics_tools.py --group-by clinic

python src/analytics_tools.py --clinic Eastside --period h2
```

### 6. Configure Power BI

Open the Power BI report in the `powerbi/` directory.

In Power Query, navigate to **Manage Parameters** and update `ReportFolder` to the local repository's `data/processed` directory.

Apply the changes and refresh the report.

### 7. Enable the Optional AI Assistant

```powershell
python -m pip install -r requirements-ai.txt
```

Configure your own OpenAI API key using a secure environment variable named `OPENAI_API_KEY`.

Do not store API credentials in source code or commit them to version control. API billing is separate from a ChatGPT subscription.

```powershell
python src/ai_assistant.py --question "Which clinic contributed most to the revenue shortfall in 2026?"
```

Run the live AI evaluation suite:

```powershell
python src/evaluate_assistant.py

# Optionally repeat the benchmark suite.
python src/evaluate_assistant.py --repeats 2
```

Live AI operations require API access and may incur usage charges. The base analytics platform and CI pipeline do not require an OpenAI API key.

## Repository Organization

```text
healthcare-analytics-platform/
├── .github/workflows/     # Continuous integration
├── data/reference/        # Synthetic reference workbook
├── dbt_healthcare/        # dbt models, tests and configuration
├── docs/                  # Dashboard previews and evaluation evidence
├── powerbi/               # Executive Power BI report
├── src/                   # Pipeline and AI application code
├── tests/                 # Python application tests
├── requirements.txt       # Base platform dependencies
├── requirements-ai.txt    # Optional AI dependencies
└── README.md
```

Generated databases, transactional files, reporting exports, and temporary runtime artifacts are excluded from version control and can be recreated using the pipeline.

## Project Limitations

- The platform uses synthetic healthcare information and is not connected to a live EHR or accounting system.
- Access metrics are simulated provider-week observations.
- Estimated reimbursements and collections do not represent actual accounting results or organizational profitability.
- Collection amounts are attributed to the original service period rather than payment date.
- A small ($2) unresolved payroll discrepancy was observed between the Power BI report and the validated warehouse. Warehouse calculations are authoritative.
- The AI assistant is limited to supported aggregate metrics, clinics, and 2026 reporting periods.
- The AI evaluation framework uses deterministic tool-call and selected response-content checks, not comprehensive semantic verification.
- This is a local proof of concept, not a production-ready or HIPAA-certified system.

## Future Development Opportunities

- Expanded claim-level AI response verification.
- Larger AI evaluation datasets and model comparison.
- Cloud warehouse deployment.
- Additional scheduling and referral analytics.
- Interactive application or API deployment.
- Production-grade access controls and monitoring.

## About the Author

**Tyler Nass**

Senior healthcare business intelligence and analytics professional with experience in clinical operations, workforce productivity, financial analytics, EHR reporting, data quality, and executive decision support.

This project demonstrates the integration of established healthcare domain expertise with modern analytics engineering and applied AI development.

[GitHub Portfolio](https://github.com/tyler-nass)
