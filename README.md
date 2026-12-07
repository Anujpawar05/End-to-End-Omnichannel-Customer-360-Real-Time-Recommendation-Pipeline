# Customer360

### Omnichannel Customer Data Platform & AI Feature Pipeline

Customer360 is an end-to-end data platform designed to unify customer interactions across e-commerce websites, CRM systems, physical stores and mobile applications.

It combines scalable data ingestion, cloud warehousing, customer identity resolution, dimensional modelling and analytics to create a trusted foundation for customer intelligence, personalization and AI applications.

The platform follows a batch-first ELT architecture, with a planned streaming extension for near-real-time customer updates.

> **Project Status:** Active Development. The following architecture describes the complete target platform. Implemented capabilities and measured results are documented below.

## What it does

- Integrates customer data from CSV files, PostgreSQL databases and JSONL event sources.
- Validates incoming records using structured data contracts and routes invalid records to quarantine.
- Uses deterministic identifiers, SHA-256 checksums and batch manifests for data lineage and replay-safe ingestion.
- Stores source data in AWS S3 and loads it into Snowflake through secure storage integration.
- Uses dbt for data standardization, incremental transformations and dimensional modelling.
- Resolves customer identities across web, CRM, mobile and offline channels.
- Maintains historical customer attributes using Slowly Changing Dimensions Type 2.
- Uses Apache Airflow for workflow orchestration, scheduling, retries and failure recovery.
- Produces governed analytical datasets for Power BI and AI feature engineering.
- Extends toward real-time processing using Kafka and Snowpipe Streaming.

## Architecture

```mermaid
flowchart TD
    subgraph Sources[Data Sources]
        WEB[REES46 Web Events]
        CRM[PostgreSQL CRM]
        POS[Offline POS CSV]
        APP[Mobile JSONL]
    end

    WEB --> ING[Python Ingestion Engine]
    CRM --> ING
    POS --> ING
    APP --> ING

    ING --> DQ[Data Validation and Lineage]

    DQ -->|Accepted| S3[AWS S3 RAW and Archive]
    DQ -->|Rejected| Q[S3 Quarantine]
    DQ --> M[Batch Manifests]

    S3 --> LOAD[Storage Integration and COPY INTO]
    M -.-> LOAD

    subgraph Warehouse[Snowflake Data Warehouse]
        RAW[RAW] --> STG[STAGING]
        STG --> INT[INTEGRATION - Identity Resolution]
        INT --> CORE[CORE - Dimensions and Facts]
        CORE --> MART[MARTS - Customer360 and AI Features]
        AUDIT[AUDIT - Monitoring and Quality]
    end

    LOAD --> RAW

    MART --> BI[Power BI Analytics]
    MART --> AI[AI Feature Pipeline]

    AI -.-> ML[Future Churn and Recommendation Models]

    AF[Apache Airflow] -.-> ING
    AF -.-> LOAD
    AF -.-> STG
    AF -.-> AUDIT
```

Python handles source extraction and validation, while Snowflake and dbt perform analytical transformations. Apache Airflow coordinates the workflow, Terraform manages AWS infrastructure definitions, and Docker provides a reproducible local development environment.

## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python | Data ingestion, validation and processing |
| SQL | Data transformation and analytical modelling |
| PostgreSQL | Operational CRM data source |
| AWS S3 | Raw data storage and archival |
| AWS IAM | Secure cloud access management |
| Snowflake | Cloud data warehouse |
| dbt Core | Transformations, incremental models and snapshots |
| Apache Airflow | Pipeline orchestration and monitoring |
| Terraform | Infrastructure as Code |
| Docker Compose | Containerized development environment |
| Power BI | Customer analytics and visualization |
| Kafka | Planned event streaming extension |
| Snowpipe Streaming | Planned streaming ingestion |
| Git & GitHub | Version control |
| GitHub Actions | Planned CI/CD |
| unittest / pytest | Automated testing |

## Data Sources

| Data Source | Format | Target Records |
| --- | --- | ---: |
| E-commerce web events | CSV | 10,000,000 |
| Customer CRM profiles | PostgreSQL | 100,000 |
| Offline POS transactions | CSV | 500,000 |
| Mobile application events | JSONL | 1,000,000 |
| **Total** | | **11,600,000** |

The project uses the [REES46 E-commerce Behavior Dataset](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store), whose original October 2019 file contains approximately 42.45 million real historical events.

Additional CRM, POS and mobile datasets are synthetically generated to simulate omnichannel business operations and controlled customer identity associations.

The synthetic data includes:

- 100,000 CRM customer profiles.
- 70,000 web-linked CRM identities.
- 30,000 synthetic-only CRM profiles.
- 121,903 shared product identifiers.
- 250,000 offline transactions across 20 simulated stores.
- 200,000 mobile application sessions.

Synthetic customer attributes are fictional and are not inferred real customer identities. Raw datasets and identity mappings are excluded from the repository.

## Data Ingestion and Reliability

The ingestion engine is designed to process large datasets efficiently without loading the entire source file into memory.

### Ingestion Workflow

```mermaid
flowchart TD
    A[Source Data] --> B[SHA-256 Verification]
    B --> C[Streaming Batch Extraction]
    C --> D[Contract Validation]
    D -->|Valid| E[RAW Records]
    D -->|Invalid| F[Quarantine Records]
    E --> G[Gzip Compression]
    F --> G
    G --> H[Integrity and Count Verification]
    H --> I[Batch Manifest Publication]
    I --> J[Cloud Storage and Warehouse Loading]
```

### Reliability Features

- **Batch Processing:** Processes records in bounded batches of 100,000.
- **Data Lineage:** Tracks source file identity, record position and occurrence keys.
- **Idempotency:** Identical ingestion retries verify existing outputs instead of creating duplicate files.
- **Data Quality:** Validates timestamps, identifiers, event types, prices and source contracts.
- **Quarantine:** Preserves rejected records with their original values and rejection reasons.
- **Compression:** Uses gzip-compressed files to reduce storage and transfer requirements.
- **Batch Manifests:** Tracks record counts, file sizes, checksums and publication status.
- **Incremental Processing:** Uses a planned composite timestamp and customer-ID watermark strategy with a 24-hour overlap window.
- **Failure Recovery:** Uses deterministic batch identities and manifest-last publication.

## Data Warehouse Design

The Snowflake warehouse follows a layered architecture with six dedicated schemas.

| Schema | Responsibility |
| --- | --- |
| RAW | Original source records and ingestion metadata |
| STAGING | Data cleaning and standardization |
| INTEGRATION | Cross-channel customer identity resolution |
| CORE | Dimension and fact tables |
| MARTS | Business-ready analytical datasets |
| AUDIT | Pipeline execution and data quality monitoring |

### Dimensional Model

```mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FACT_EVENTS : customer
    DIM_PRODUCT ||--o{ FACT_EVENTS : product
    DIM_CHANNEL ||--o{ FACT_EVENTS : channel
    DIM_DATE ||--o{ FACT_EVENTS : date

    DIM_CUSTOMER ||--o{ FACT_TRANSACTIONS : customer
    DIM_PRODUCT ||--o{ FACT_TRANSACTIONS : product
    DIM_CHANNEL ||--o{ FACT_TRANSACTIONS : channel
    DIM_DATE ||--o{ FACT_TRANSACTIONS : date
    DIM_STORE ||--o{ FACT_TRANSACTIONS : store

    DIM_CUSTOMER ||--o{ FACT_SESSIONS : customer
    DIM_CHANNEL ||--o{ FACT_SESSIONS : channel
    DIM_DATE ||--o{ FACT_SESSIONS : date
```

### Dimension Tables

- `dim_customer`
- `dim_product`
- `dim_channel`
- `dim_date`
- `dim_store`

### Fact Tables

- `fact_events`
- `fact_transactions`
- `fact_sessions`

### Analytical Marts

- `mart_customer_360`
- `mart_customer_segments`
- `mart_customer_features`

The dimensional model uses shared dimensions to support consistent customer analytics across multiple business processes.

## Customer Identity Resolution

One of the core objectives of Customer360 is to resolve fragmented customer identities into unified customer profiles.

```mermaid
flowchart TD
    W[Web User ID] --> B[Customer Identity Bridge]
    C[CRM Customer ID] --> B
    P[POS Loyalty ID] --> B
    A[Mobile Email] --> B

    B --> G[Unified Customer Identity]
    G --> H[Customer Dimension - SCD Type 2]
    H --> M[Golden Customer Profile]

    M --> S[Customer Segmentation]
    M --> F[AI Feature Engineering]
    M --> R[Customer Analytics]
```

The planned identity-resolution process uses deterministic matching based on controlled source identifiers.

Conflicting or ambiguous identities remain unresolved instead of being incorrectly merged.

Slowly Changing Dimensions Type 2 preserves historical changes in customer attributes, while point-in-time feature generation prevents future-data leakage.

## Pipeline Orchestration

Apache Airflow is the orchestration layer responsible for coordinating the planned end-to-end pipeline.

```mermaid
flowchart LR
    A[Extract Sources] --> B[Validate Data]
    B --> C[Publish to S3]
    C --> D[Load Snowflake]
    D --> E[Run dbt Models]
    E --> F[Identity Resolution]
    F --> G[Data Quality Tests]
    G --> H[Publish Analytical Marts]
```

The workflow is designed to support:

- Scheduled and manual pipeline execution.
- Task dependencies and controlled retries.
- Incremental data extraction.
- Backfills and historical reprocessing.
- Failure recovery and checkpoint management.
- Data quality gates before analytical publication.
- Execution logging and audit records.

## Analytics and AI Applications

Customer360 provides the data foundation for several business applications.

### Customer Analytics

- Unified customer profiles.
- Cross-channel engagement analysis.
- Customer behavior and session analysis.
- Purchase funnel analysis.
- Product and customer segmentation.
- Recency, frequency and monetary analysis using appropriately defined measures.

### AI Feature Engineering

The feature pipeline is designed to generate reusable customer-level features such as:

- Purchase frequency.
- Customer recency.
- Session activity.
- Product interaction history.
- Channel preferences.
- Customer engagement metrics.

These features can support future churn prediction and personalized product recommendation models.

### Streaming Extension

```mermaid
flowchart LR
    A[Historical Event Replay] --> B[Apache Kafka]
    B --> C[Snowpipe Streaming]
    C --> D[Snowflake]
    D --> E[Customer Profile Updates]
    E --> F[Analytics and AI Features]
```

The streaming architecture is a future extension of the batch platform. Real-time ingestion and recommendation serving are not yet implemented.

## Security and Governance

The platform incorporates security and governance throughout its architecture.

- Private AWS S3 storage.
- SSE-S3 encryption and HTTPS enforcement.
- Restricted IAM policies.
- Secure Snowflake storage integration.
- Role-based access control.
- Read-only PostgreSQL extraction privileges.
- Environment-based credential management.
- Data lineage and audit logging.
- Warehouse resource monitoring and automatic suspension.
- Separation of real and synthetic data.

Cloud security configurations are prepared locally. Deployment and runtime enforcement remain pending.

## Project Structure

```text
Customer360/
│
├── airflow/
│   ├── Dockerfile
│   └── requirements-dbt.lock
│
├── dbt_project/
│   └── dbt_project.yml
│
├── infrastructure/
│   ├── postgres/
│   ├── snowflake/
│   └── terraform/
│
├── src/
│   ├── data_generator/
│   ├── ingestion/
│   ├── validation/
│   └── utils/
│
├── tests/
│   └── unit/
│
├── docs/
│   ├── architecture/
│   └── data_dictionary/
│
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

Additional modules for identity resolution, dbt models, Airflow DAGs, dashboards, streaming, machine learning and CI/CD will be added as development progresses.

## Performance Benchmarks

The local web ingestion engine has been tested at four different data volumes.

| Records | Batches | Execution Time | Records/sec |
| ---: | ---: | ---: | ---: |
| 10,000 | 1 | 11.04 s | 906 |
| 100,000 | 1 | 13.80 s | 7,246 |
| 1,000,000 | 10 | 42.37 s | 23,602 |
| **10,000,000** | **100** | **335.24 s** | **29,829** |

### Benchmark Environment

- Intel Core i5-12450HX
- 16 GB RAM
- Windows development environment
- Python
- 100,000-record ingestion batches

### Verified Results

- Successfully processed 10 million historical web events.
- Reconciled 100 ingestion batch manifests.
- Zero rejected records in the 10M benchmark.
- Verified identical-run replay safety.
- Loaded and validated 100,000 PostgreSQL CRM profiles.
- Generated and validated 1.6 million synthetic source records.
- Passed all 25 automated unit tests.

These are measured local ingestion results, not cloud warehouse or streaming performance measurements.

## Running Locally

### Run Automated Tests

```bash
python -m unittest discover -s tests/unit -v
```

### Prepare Source Data

Download the original October 2019 REES46 dataset under its applicable usage terms and place it at:

```text
rees46/2019-Oct.csv
```

Generate the local source fixtures and checksum inventory:

```bash
python src/data_generator/extract_web_users.py
python src/data_generator/generate_crm.py
python src/data_generator/extract_product_catalog.py
python src/data_generator/generate_pos.py
python src/data_generator/generate_mobile.py
python src/data_generator/validate_sources.py
python src/data_generator/validate_identity.py
python src/data_generator/create_source_manifest.py
```

### Execute Web Ingestion

```bash
python -m src.ingestion.web_pipeline --limit 10000
```

### Run the 10 Million Record Benchmark

```bash
python -m src.ingestion.web_pipeline --limit 10000000 --staging-dir rees46/benchmarks/10m
```

The current web ingestion engine can run without AWS or Snowflake accounts. The local staging filesystem must support hard links. Full container bootstrap and cloud deployment require additional configuration.

## Development Status

| Component | Status |
| --- | --- |
| System architecture and data modelling | Designed |
| Local development infrastructure | Completed |
| Synthetic source generation | Completed |
| PostgreSQL CRM setup | Completed |
| Web ingestion pipeline | Implemented |
| Data validation and quarantine | Implemented for web ingestion |
| Replay safety and benchmarking | Implemented and tested |
| AWS and Snowflake configuration | Prepared |
| Incremental CRM ingestion | In Development |
| POS and mobile ingestion | Planned |
| Cloud deployment | Planned |
| dbt transformations | Planned |
| Customer identity resolution | Planned |
| End-to-end Airflow orchestration | Planned |
| Power BI and AI features | Planned |
| Kafka and Snowpipe Streaming | Future Extension |
| Churn and recommendation models | Future Extension |

## Author

**Anuj Pradeep Pawar**

Independent Data Engineering Portfolio Project

[GitHub Profile](https://github.com/Anujpawar05)

---

Built with a focus on scalable data engineering, customer intelligence, data quality, reliability and reproducible infrastructure.
