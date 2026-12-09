# Customer360 - Transformation Pipeline

## 1. Objective

Transform validated source records into typed staging models,
incrementally reconciled integration models and reusable
dimensional warehouse tables.

## 2. Architecture

RAW -> STAGING -> INTEGRATION -> CORE -> MARTS

AUDIT provides batch reconciliation and downstream processing
state management.

## 3. Technology

- dbt Core: 1.12.8
- dbt Snowflake adapter: 1.12.6
- Python: 3.13.9 (local regression environment)
- Snowflake: target warehouse
- Docker: isolated development environment
- Apache Airflow: orchestration platform

## 4. Source Inventory

| Source | Published Records | Data Origin |
|---|---:|---|
| Web | 10,000 | Real historical REES46 |
| CRM | 200,000 | Synthetic |
| POS | 500,000 | Synthetic |
| Mobile | 1,000,000 | Synthetic |
| Total | 1,710,000 | Mixed |

Six dbt sources are registered: four raw tables and two
audit tables.

## 5. Staging Layer

Materialization: views.

- stg_web_events
- stg_crm_customers
- stg_pos_transactions
- stg_mobile_events

Responsibilities:

- Explicit numeric and timestamp conversion.
- UTC timestamp normalization.
- Nullable attribute normalization.
- Mobile VARIANT attribute extraction.
- Source metadata and lineage preservation.
- Web zero-price and missing-session quality flags.

## 6. Incremental Integration Layer

Materialization: incremental merge.

| Model | Merge Key |
|---|---|
| int_web_events | source_occurrence_key |
| int_crm_versions | crm_customer_id, updated_at |
| int_pos_transactions | business_key |
| int_mobile_events | business_key |

Incremental selection uses committed ingestion batches and
downstream processing state rather than event-time watermarks.

Affected keys retrieve historical committed observations.
Deterministic deduplication preserves the earliest ingested
observation.

Conflicting business payloads are detected through mandatory
data tests before merge execution.

Automatic full refresh is disabled. Schema changes fail
rather than silently modifying existing integration tables.

## 7. Reusable Macros

- downstream_batch_state
- pending_batches
- deduplicate_records
- detect_payload_conflicts
- incremental_source_records
- generate_schema_name

## 8. Downstream Audit Ledger

CUSTOMER360.AUDIT.DOWNSTREAM_BATCH_AUDIT

The ledger records successfully published downstream batches
with publication identity, source checksum, record count,
contract version and completion timestamp.

Batch states:

- PENDING
- PROCESSED
- BLOCK_DUPLICATE
- BLOCK_ORPHAN
- BLOCK_INVALID
- BLOCK_CONFLICT

Blocking audit states suppress pending batch selection.
Orchestration must enforce mandatory error tests before
executing transformations.

Empty batches require downstream acknowledgment.

## 9. Independent Dimensions

Materialization: tables.

| Dimension | Expected Members Including Unknown |
|---|---:|
| dim_channel | 5 |
| dim_date | 32 |
| dim_store | 21 |
| dim_product | 121,529 |

Surrogate keys use deterministic SHA-256 values, except
date_key, which uses numeric YYYYMMDD representation.

Each dimension includes a reserved unknown member.

Expected member counts were calculated locally from the
published source data, not from Snowflake execution.

## 10. Product Catalog

- Distinct web products: 4,148
- Distinct POS products: 119,814
- Distinct mobile products: 98,284
- Products shared across all three channels: 3,244
- Consolidated distinct products: 121,528
- Products without published web observations: 117,380
- Products with multiple observed attribute combinations: 0

Web attribute precedence:

1. Greater non-null attribute completeness.
2. Most recent event timestamp.
3. Ascending source occurrence key.

Missing catalog attributes remain NULL.

The consolidated product dimension is not a historical
point-in-time product catalog.

## 11. Data Quality Verification

| Metric | Verified Result |
|---|---:|
| Published records inspected | 1,710,000 |
| Activity records profiled | 1,510,000 |
| Signed 64-bit identifier checks | 1,670,000 |
| Timestamp precision checks | 1,910,000 |
| Identifier overflow | 0 |
| Excess timestamp precision | 0 |
| Web zero-price records | 11 |
| Web missing sessions | 0 |
| Web missing category code | 3,277 |
| Web missing brand | 1,442 |
| Distinct POS stores | 20 |

Calendar coverage: 2019-10-01 through 2019-10-31.

## 12. Testing Results

| Test Category | Result |
|---|---|
| Python regression suite | 171 passed |
| Python regression execution time | 0.99 seconds |
| Local incremental behavioural checks | 13 passed |
| dbt generic tests | 91 registered |
| dbt singular tests | 19 registered |
| Total dbt tests | 110 registered |

Local behavioural checks exercised rendered SQL macros with
synthetic fixtures using SQLite-compatible SQL adaptations.

dbt parsing verified model registration, source dependencies,
schema routing, materialization and mandatory test severity.

Registered dbt tests have not been executed in Snowflake.

## 13. Security and Cost Controls

- No cloud resources provisioned.
- No Snowflake connections established.
- Cloud expenditure: INR 0.
- Credentials and profiles excluded from Git.
- Source datasets excluded from Git.
- Generated dbt artifacts excluded from Git.
- Preserve real and synthetic data provenance.
- No fabricated product or store attributes.

## 14. Known Limitations

- Snowflake SQL and MERGE runtime behaviour remain unverified.
- Production schema routing requires final configuration.
- Mandatory pre-merge checks and existing-target uniqueness
  checks require orchestration integration.
- Stable run-level batch selection and single-writer execution
  require orchestration enforcement.
- Atomic downstream publication and recovery remain pending.
- Future input contract enforcement requires continued testing.
- Product attribute enrichment is limited by the published
  web sample.
- Local behavioural checks are not persistent regression tests.
- Customer-dependent dimensions and facts remain pending.

## 15. Implementation Status

Implemented and locally verified:

- Four staging models.
- Four incremental integration models.
- Four independent dimensions.
- Six reusable macros.
- Six registered sources.
- Downstream audit DDL.
- 110 registered dbt data tests.

Pending identity resolution:

- bridge_customer_identity
- dim_customer (SCD2)
- fact_events
- fact_transactions
- fact_sessions

The local independent transformation checkpoint does not
represent complete warehouse deployment or full Phase 05
functional completion.

Verification date: 2026-12-09.
