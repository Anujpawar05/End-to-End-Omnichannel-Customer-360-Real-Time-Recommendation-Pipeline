{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key=['crm_customer_id', 'updated_at'],
    schema='INTEGRATION',
    on_schema_change='fail',
    full_refresh=false
) }}

{{ incremental_source_records(
    ref('stg_crm_customers'),
    'crm',
    ['crm_customer_id', 'updated_at']
) }}
