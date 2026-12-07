# Customer360 - CRM Ingestion Pipeline

## 1. Objective

Implement reliable, incremental and replay-safe ingestion of
synthetic CRM customer records from PostgreSQL into the
Customer360 local S3-emulated storage layer.

## 2. Architecture

PostgreSQL CRM
    -> Incremental Extraction
    -> Immutable Source Archive
    -> Contract Validation
    -> Raw / Quarantine Publication
    -> Batch Manifest
    -> Checkpoint Verification and Commit

## 3. Implementation Components

| Module | Responsibility |
|---|---|
| crm_reader.py | Incremental extraction and pagination |
| crm_pipeline.py | Extraction and publication orchestration |
| crm_publisher.py | Archive, raw and quarantine publication |
| crm_serializer.py | Serialization and lineage metadata |
| crm_checkpoint.py | Checkpoint integrity and persistence |
| crm_contract.py | Schema and record validation |
| lineage.py | Deterministic record identity |
| storage.py | Storage and checksum utilities |

## 4. Extraction Strategy

- PostgreSQL read-only, repeatable-read transactions.
- Keyset pagination using updated_at and crm_customer_id.
- Timezone-aware UTC extraction boundaries.
- Inclusive upper cutoff.
- Incremental extraction with a 24-hour lookback.
- Streaming extraction in batches of 30,000 records.
- Dedicated CRM reader credentials.

The lookback supports bounded late-arriving updates and may
intentionally produce overlapping records between batches.

## 5. Batch Identity and Lineage

Deterministic batch identity incorporates source system,
contract version, previous watermark and extraction cutoff.

Record-level lineage distinguishes customer record versions
and supports downstream cross-batch deduplication.

Legitimate customer updates must remain available for
downstream SCD Type 2 processing.

## 6. Storage Layout

    local_staging/
        source_archive/crm/<batch_id>/records.csv.gz
        source_archive/crm/<batch_id>/receipt.json
        raw/crm/<batch_id>/records.csv.gz
        quarantine/crm/<batch_id>/records.csv.gz
        manifests/crm/<batch_id>.json
        checkpoints/crm.json

Published batch objects are immutable by pipeline policy.
SHA-256 checksums support integrity verification and replay.

Local storage emulates the intended AWS S3 storage layout.
No live AWS resources are used.

## 7. Data Quality Controls

- CRM schema and contract validation.
- Required attribute validation.
- Timestamp validation and UTC normalization.
- Null preservation for optional attributes.
- Accepted and rejected record reconciliation.
- Archive, raw and quarantine record count verification.
- Manifest and archive receipt integrity verification.
- Checkpoint advancement blocked when quality gates fail.

## 8. Checkpoint Management

The checkpoint stores:

- Source system.
- Committed batch identity.
- Composite watermark.
- Manifest SHA-256 checksum.

Checkpoint persistence uses atomic file replacement.
Checkpoint replay validates committed object integrity.

Empty batches preserve the previous watermark.
Checkpoint advancement prevents watermark regression.

Checkpoint commit is currently a separate operation from
the extraction and publication CLI.

## 9. Replay and Recovery

- Deterministic batch identity supports safe retry.
- Existing published objects are verified during replay.
- Checkpoint replay does not change committed checkpoint bytes.
- Cross-environment compressed object checksums matched.
- Repeated execution preserved published file paths and content.

## 10. Verified Results

Verification date: 2026-12-07

| Metric | Result |
|---|---|
| Baseline CRM records | 100,000 |
| Incremental extraction records | 100,000 |
| Incremental accepted records | 100,000 |
| Incremental rejected records | 0 |
| Incremental acceptance rate | 100% |
| Unit tests passed | 62/62 |
| Unit test execution time | 0.368 seconds |
| Checkpoint advancement | PASSED |
| Checkpoint replay | PASSED |
| Empty-batch publication | PASSED |
| Empty-batch watermark preservation | PASSED |
| Cross-environment reproducibility | PASSED |
| Full pipeline publication replay | PASSED |
| Published file content immutability | PASSED |
| Temporary files verified before cleanup | 10 |

## 11. Verified Incremental Checkpoint

Batch ID:
0d6243f2bed93a67e2a270e30ae51abbae78c3b88ca2566619b390ac91763b41

Watermark timestamp:
2019-09-03T00:00:00.000000+00:00

Watermark customer ID:
CRM0000003

## 12. Security and Cost Controls

- Dedicated read-only database access.
- Interactive password entry during manual execution.
- No credentials embedded in source code.
- Isolated Docker execution for verification.
- Read-only permanent storage mounts during live re-extraction.
- No paid cloud infrastructure.

## 13. Known Limitations

- CRM source records are synthetic.
- PostgreSQL is a mutable source; historical replay may differ
  if source records change.
- The 24-hour lookback does not guarantee capture of arbitrarily
  late updates or every intermediate customer version.
- Empty-source testing used a simulated empty iterator.
- Downstream warehouse deduplication and SCD Type 2 processing
  remain separate implementation responsibilities.
- Local filesystem immutability is enforced by application
  behaviour rather than cloud object-lock policies.
- Production-scale concurrency and cloud deployment have not
  been validated by these tests.

## 14. Implementation Status

CRM extraction, publication, checkpoint management and
local replay verification are complete.

Temporary transfer workspaces have been removed after
verification against permanent staging.

Airflow orchestration and downstream warehouse integration
remain subject to the approved project roadmap.
