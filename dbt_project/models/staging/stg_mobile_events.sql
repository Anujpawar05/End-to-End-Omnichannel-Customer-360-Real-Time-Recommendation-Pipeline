{{ config(materialized='view') }}

select
    payload:event_id::varchar as event_id,
    payload:app_user_id::varchar as app_user_id,

    case
        when is_null_value(payload:email) then null
        else nullif(trim(payload:email::varchar), '')
    end as email,

    payload:session_id::varchar as session_id,
    payload:event_type::varchar as event_type,
    payload:product_id::number(19,0) as product_id,
    payload:price::number(18,2) as price,
    payload:device_type::varchar as device_type,

    convert_timezone(
        'UTC',
        to_timestamp_tz(payload:event_time::varchar)
    )::timestamp_ntz(6) as event_time,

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

from {{ source('raw', 'mobile_events') }}
