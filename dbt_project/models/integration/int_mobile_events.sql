{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='business_key',
    schema='INTEGRATION',
    on_schema_change='fail',
    full_refresh=false
) }}

{{ incremental_source_records(
    ref('stg_mobile_events'),
    'mobile',
    ['business_key']
) }}
