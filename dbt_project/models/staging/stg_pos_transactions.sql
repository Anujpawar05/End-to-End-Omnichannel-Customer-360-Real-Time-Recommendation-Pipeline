{{ config(materialized='view') }}

select
    transaction_id,
    line_id,
    pos_customer_id,
    nullif(trim(loyalty_id), '') as loyalty_id,
    store_id,

    product_id::number(19,0) as product_id,
    quantity::number(19,0) as quantity,
    unit_price::number(18,2) as unit_price,

    convert_timezone(
        'UTC',
        to_timestamp_tz(transaction_time)
    )::timestamp_ntz(6) as transaction_time,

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

from {{ source('raw', 'pos_transactions') }}
