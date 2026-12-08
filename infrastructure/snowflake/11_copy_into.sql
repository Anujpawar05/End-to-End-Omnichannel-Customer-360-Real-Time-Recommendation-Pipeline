-- Deployment template only.
-- Replace <BATCH_ID> with the verified manifest batch identifier.
-- Execute only the statement for the selected source.
-- Do not execute this template directly.

USE ROLE C360_INGEST;
USE WAREHOUSE C360_WH;
USE DATABASE CUSTOMER360;
USE SCHEMA RAW;

ALTER SESSION SET TIMEZONE = 'UTC';


-- WEB EVENTS

COPY INTO RAW_WEB_EVENTS (
    event_time,
    event_type,
    product_id,
    category_id,
    category_code,
    brand,
    price,
    user_id,
    user_session,
    source_system,
    is_synthetic,
    contract_version,
    batch_id,
    source_locator,
    source_occurrence_key,
    source_file_sha256,
    source_record_ordinal,
    warnings,
    staged_file,
    staged_row_number,
    ingested_at
)
FROM (
    SELECT
        t.$1,
        t.$2,
        t.$3,
        t.$4,
        t.$5,
        t.$6,
        t.$7,
        t.$8,
        t.$9,
        t.$10,
        t.$11::BOOLEAN,
        t.$12,
        t.$13,
        t.$14,
        t.$15,
        t.$16,
        t.$17::NUMBER(19,0),
        t.$18,
        METADATA$FILENAME,
        METADATA$FILE_ROW_NUMBER,
        CONVERT_TIMEZONE(
            'UTC', METADATA$START_SCAN_TIME
        )::TIMESTAMP_NTZ(6)
    FROM @CUSTOMER360.RAW.STG_WEB t
)
FILES = ('<BATCH_ID>/records.csv.gz')
ON_ERROR = ABORT_STATEMENT
FORCE = FALSE
PURGE = FALSE
LOAD_UNCERTAIN_FILES = FALSE;


-- CRM CUSTOMERS

COPY INTO RAW_CRM_CUSTOMERS (
    crm_customer_id,
    web_user_id,
    customer_name,
    email,
    city,
    loyalty_id,
    loyalty_tier,
    created_at,
    updated_at,
    source_system,
    is_synthetic,
    contract_version,
    batch_id,
    source_locator,
    source_occurrence_key,
    staged_file,
    staged_row_number,
    ingested_at
)
FROM (
    SELECT
        t.$1,
        t.$2,
        t.$3,
        t.$4,
        t.$5,
        t.$6,
        t.$7,
        t.$8,
        t.$9,
        t.$10,
        t.$11::BOOLEAN,
        t.$12,
        t.$13,
        t.$14,
        t.$15,
        METADATA$FILENAME,
        METADATA$FILE_ROW_NUMBER,
        CONVERT_TIMEZONE(
            'UTC', METADATA$START_SCAN_TIME
        )::TIMESTAMP_NTZ(6)
    FROM @CUSTOMER360.RAW.STG_CRM t
)
FILES = ('<BATCH_ID>/records.csv.gz')
ON_ERROR = ABORT_STATEMENT
FORCE = FALSE
PURGE = FALSE
LOAD_UNCERTAIN_FILES = FALSE;


-- POS TRANSACTIONS

COPY INTO RAW_POS_TRANSACTIONS (
    transaction_id,
    line_id,
    pos_customer_id,
    loyalty_id,
    store_id,
    product_id,
    quantity,
    unit_price,
    transaction_time,
    source_system,
    is_synthetic,
    contract_version,
    batch_id,
    source_locator,
    source_occurrence_key,
    source_file_sha256,
    source_record_ordinal,
    business_key,
    warnings,
    staged_file,
    staged_row_number,
    ingested_at
)
FROM (
    SELECT
        t.$1,
        t.$2,
        t.$3,
        t.$4,
        t.$5,
        t.$6,
        t.$7,
        t.$8,
        t.$9,
        t.$10,
        t.$11::BOOLEAN,
        t.$12,
        t.$13,
        t.$14,
        t.$15,
        t.$16,
        t.$17::NUMBER(19,0),
        t.$18,
        t.$19,
        METADATA$FILENAME,
        METADATA$FILE_ROW_NUMBER,
        CONVERT_TIMEZONE(
            'UTC', METADATA$START_SCAN_TIME
        )::TIMESTAMP_NTZ(6)
    FROM @CUSTOMER360.RAW.STG_POS t
)
FILES = ('<BATCH_ID>/records.csv.gz')
ON_ERROR = ABORT_STATEMENT
FORCE = FALSE
PURGE = FALSE
LOAD_UNCERTAIN_FILES = FALSE;


-- MOBILE EVENTS
-- Reconstruct the normalized JSON payload.

COPY INTO RAW_MOBILE_EVENTS (
    payload,
    source_system,
    is_synthetic,
    contract_version,
    batch_id,
    source_locator,
    source_occurrence_key,
    source_file_sha256,
    source_record_ordinal,
    business_key,
    warnings,
    staged_file,
    staged_row_number,
    ingested_at
)
FROM (
    SELECT
        OBJECT_CONSTRUCT(
            'event_id', t.$1,
            'app_user_id', t.$2,
            'email', NVL(t.$3::VARIANT, PARSE_JSON('null')),
            'session_id', t.$4,
            'event_type', t.$5,
            'product_id', t.$6::NUMBER(19,0),
            'price', t.$7::NUMBER(18,2),
            'device_type', t.$8,
            'event_time', t.$9
        )::VARIANT,
        t.$10,
        t.$11::BOOLEAN,
        t.$12,
        t.$13,
        t.$14,
        t.$15,
        t.$16,
        t.$17::NUMBER(19,0),
        t.$18,
        t.$19,
        METADATA$FILENAME,
        METADATA$FILE_ROW_NUMBER,
        CONVERT_TIMEZONE(
            'UTC', METADATA$START_SCAN_TIME
        )::TIMESTAMP_NTZ(6)
    FROM @CUSTOMER360.RAW.STG_MOBILE t
)
FILES = ('<BATCH_ID>/records.csv.gz')
ON_ERROR = ABORT_STATEMENT
FORCE = FALSE
PURGE = FALSE
LOAD_UNCERTAIN_FILES = FALSE;
