{{ config(materialized='view') }}

select
    crm_customer_id,
    nullif(trim(web_user_id), '')::number(19,0) as web_user_id,
    customer_name,
    nullif(trim(email), '') as email,
    nullif(trim(city), '') as city,
    nullif(trim(loyalty_id), '') as loyalty_id,
    nullif(trim(loyalty_tier), '') as loyalty_tier,

    convert_timezone(
        'UTC',
        to_timestamp_tz(created_at)
    )::timestamp_ntz(6) as created_at,

    convert_timezone(
        'UTC',
        to_timestamp_tz(updated_at)
    )::timestamp_ntz(6) as updated_at,

    source_system,
    is_synthetic,
    contract_version,
    batch_id,
    source_locator,
    source_occurrence_key,
    staged_file,
    staged_row_number,
    ingested_at

from {{ source('raw', 'crm_customers') }}
