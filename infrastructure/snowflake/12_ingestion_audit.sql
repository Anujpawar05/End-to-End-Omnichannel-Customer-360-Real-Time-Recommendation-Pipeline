USE ROLE C360_ADMIN;
USE DATABASE CUSTOMER360;
USE SCHEMA AUDIT;

CREATE TABLE IF NOT EXISTS INGESTION_BATCH_AUDIT (
    source_system           VARCHAR NOT NULL,
    batch_id                VARCHAR(64) NOT NULL,
    contract_version        VARCHAR NOT NULL,

    target_table            VARCHAR NOT NULL,
    object_key              VARCHAR NOT NULL,
    object_sha256           VARCHAR(64) NOT NULL,
    object_size_bytes       NUMBER(19,0) NOT NULL,

    expected_records        NUMBER(19,0) NOT NULL,
    loaded_records          NUMBER(19,0) NOT NULL,
    rejected_records        NUMBER(19,0) NOT NULL,

    load_status             VARCHAR NOT NULL,
    copy_query_id           VARCHAR,

    completed_at            TIMESTAMP_NTZ(6) NOT NULL,

    CONSTRAINT PK_INGESTION_BATCH_AUDIT
        PRIMARY KEY (source_system, batch_id)
);

GRANT SELECT, INSERT
ON TABLE INGESTION_BATCH_AUDIT
TO ROLE C360_INGEST;

GRANT SELECT
ON TABLE INGESTION_BATCH_AUDIT
TO ROLE C360_TRANSFORM;
