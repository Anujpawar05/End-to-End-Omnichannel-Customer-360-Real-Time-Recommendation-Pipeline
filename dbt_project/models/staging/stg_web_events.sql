{{ config(materialized='view') }}

select
    convert_timezone(
        'UTC',
        to_timestamp_tz(event_time)
    )::timestamp_ntz(6) as event_time,

    event_type,
    product_id::number(19,0) as product_id,
    category_id::number(19,0) as category_id,

    nullif(trim(category_code), '') as category_code,
    nullif(trim(brand), '') as brand,

    price::number(18,2) as price,
    user_id::number(19,0) as user_id,

    nullif(trim(user_session), '') as user_session,

    source_system,
    is_synthetic,
    contract_version,
    batch_id,
    source_locator,
    source_occurrence_key,
    source_file_sha256,
    source_record_ordinal,
    warnings,
    price::number(18,2) = 0 as is_zero_price,
    nullif(trim(user_session), '') is null as is_missing_session,
    staged_file,
    staged_row_number,
    ingested_at

from {{ source('raw', 'web_events') }}
