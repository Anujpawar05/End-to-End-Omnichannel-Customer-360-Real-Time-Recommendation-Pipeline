{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='source_occurrence_key',
    schema='INTEGRATION',
    on_schema_change='fail',
    full_refresh=false
) }}

{{ incremental_source_records(
    ref('stg_web_events'),
    'web',
    ['source_occurrence_key']
) }}
