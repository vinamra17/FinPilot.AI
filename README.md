
<div align="center">

# ◈ FinPilot.AI

**Financial intelligence. Responsible data engineering.**

A privacy-first financial data workspace built with Python, SQL and Streamlit.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?style=flat-square&logo=sqlite)
![Streamlit](https://img.shields.io/badge/Interface-Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![Status](https://img.shields.io/badge/Status-Prototype-087F75?style=flat-square)

[Overview](#overview) · [Features](#features) · [Architecture](#architecture) · [Getting started](#getting-started) · [Testing](#testing)

</div>

---

## Overview

FinPilot.AI brings financial analytics and data pipeline operations into a single, local workspace. It transforms structured financial events into actionable insights through a persistent queue, validation, consent-aware processing and SQL analytics.

The project explores a simple question: how can financial data be made useful while limiting unnecessary exposure of sensitive information?

Built as an educational prototype, FinPilot.AI runs locally, requires no paid services and includes a synthetic dataset generator for safe experimentation.

## Features

| Workspace | Capabilities |
| --- | --- |
| **Overview** | Income, expenses, net cash flow, monthly trends, category breakdowns, moving-average forecasts and unusual spending indicators. |
| **Pipeline** | Persistent event queue, configurable batches, duplicate detection, simulated retries, failed-event replay and processing metrics. |
| **Privacy** | Member consent, field allowlisting, pseudonymous identifiers, consent revocation and privacy-filtered aggregate exports. |
| **Data sources** | Synthetic event generation, CSV ingestion and public currency reference rates through the Frankfurter API. |
| **Audit** | Operational activity logs, event counts and timestamps without financial payloads. |

## Architecture

```mermaid
flowchart TD
    A[Synthetic events] --> C[Validation and consent check]
    B[CSV import] --> C
    C --> D[Persistent SQLite queue]
    D --> E[Python batch processor]
    E -->|Success| F[Transaction storage]
    E -->|Simulated failure| G[Failed events]
    G -->|Replay| D
    F --> H[SQL analytics]
    F --> I[Privacy-filtered aggregates]
    H --> J[Streamlit workspace]
    I --> J
    E --> K[Operational metrics and audit]
    K --> J
    L[Frankfurter API] --> J
```

### Engineering decisions

- **Persistent queues:** pending events survive application restarts in SQLite.
- **Idempotent ingestion:** unique event IDs prevent repeated imports from creating duplicate records.
- **Micro-batching:** configurable batch sizes allow experimentation with processing overhead and latency.
- **Failure recovery:** simulated transient failures trigger up to three attempts with exponential delays; failed events can be replayed.
- **Transactional writes:** SQLite transactions group database changes and roll back on database errors.
- **Monetary precision:** financial amounts are stored as integer cents rather than floating-point values.
- **Data modeling:** five relational tables represent members, events, transactions, audit records and processing runs. Primary keys, foreign keys and a queue index support integrity and lookup efficiency.

## Privacy by design

FinPilot.AI applies several safeguards throughout the data lifecycle:

| Safeguard | Implementation |
| --- | --- |
| Consent enforcement | Consent is checked during ingestion and processing. |
| Data minimization | Only explicitly permitted fields are stored; extra CSV fields are discarded. |
| Pseudonymization | Members are represented by opaque tokens rather than direct identifiers. |
| Consent revocation | Processed transactions are deleted and financial payloads in the event queue are cleared. |
| Aggregate sharing | CSV exports omit member and event identifiers and suppress groups with fewer than three distinct consenting members. |
| Query safety | Parameterized SQL separates input values from query text. |

These controls reduce exposure but do not guarantee anonymity, secure erasure or regulatory compliance. Previously exported files and database backups are outside the revocation mechanism.

## Technology stack

| Technology | Role |
| --- | --- |
| Python | Ingestion, validation, processing and application logic |
| SQL / SQLite | Persistent storage, relational modeling and analytics |
| Streamlit | Interactive web interface |
| pandas | Tabular visualization |
| Requests | HTTP integration |
| Frankfurter | Public exchange-rate reference data |
| unittest | Automated core tests |

## Getting started

**Prerequisites:** Python 3.11 recommended, pip and a local copy of this repository.

Open a terminal in the project directory and create a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell, activate it with `.venv\Scripts\Activate.ps1` instead.

Install dependencies and launch the application:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open **http://localhost:8501** in your browser. The SQLite database is created automatically. No API key is required.

### Explore the workspace

1. Select **Generate 300 demo events** in the sidebar.
2. Open **Pipeline**, choose a batch size and select **Drain queue**.
3. Open **Overview** to explore financial analytics.
4. Generate another set of events, enable simulated failure and process one batch. Disable failure, replay failed events and drain the queue to explore recovery.
5. Open **Privacy** to revoke a member's consent and inspect the aggregate CSV export.
6. Open **Audit** to review operational activity.

### CSV input format

```csv
id,member,day,category,cents,kind
550e8400-e29b-41d4-a716-446655440000,EXISTING_MEMBER_TOKEN,2026-01-15,food,2599,expense
```

Replace `EXISTING_MEMBER_TOKEN` with a consented member token from the Privacy workspace. Event IDs must be valid UUIDs, dates must use ISO format, and amounts must be positive integer cents. Supported categories are `food`, `housing`, `transport`, `shopping`, `utilities`, `salary` and `other`. Transaction kinds are `income` and `expense`.

The Frankfurter integration is a separate read-only reference feed; it does not convert stored transactions or send member data to the API. Local processing remains available if the API is unavailable.

## Project structure

```text
FinPilot-AI/
├── .streamlit/
│   └── config.toml       # Interface theme
├── .gitignore            # Local file exclusions
├── app.py                # Streamlit workspace
├── pipeline.py           # Data processing and SQLite logic
├── test_pipeline.py      # Automated tests
├── requirements.txt      # Application dependencies
└── README.md             # Project documentation
```

## Testing

Run the core test suite from the project directory:

```bash
python -m unittest discover -v
```

The suite covers duplicate detection, invalid input, retry and replay, consent revocation, sensitive field exclusion, batch processing and aggregate export.

The Pipeline workspace also reports batch latency and attempted events per second. Compare equal-sized synthetic workloads to explore the effect of batch size. These measurements are local experiments, not production benchmarks.

## Scope and limitations

FinPilot.AI is a single-user, single-worker prototype using manually triggered micro-batches rather than a distributed streaming system. Retry behavior demonstrates simulated transient failures; real SQLite errors roll back the batch rather than being automatically retried.

Forecasting uses a simple three-completed-month average, and unusual spending indicators use a category-level maximum-to-mean threshold. The project does not use a generative AI model or machine learning.

There is no production authentication, encryption at rest, secure erasure or multi-user isolation. Use synthetic data only. Do not connect real bank accounts or upload personal financial records. Live API behavior and browser rendering require verification in the target environment.

## Development

Potential future improvements include stronger input validation, additional privacy testing, reproducible performance benchmarks and more robust recovery from database failures.

Feedback and suggestions are welcome through GitHub issues. This project was developed with AI-assisted coding tools and is intended for learning and experimentation.

---

<div align="center">

**FinPilot.AI** · Built around data integrity, transparency and responsible financial analytics.

</div>
