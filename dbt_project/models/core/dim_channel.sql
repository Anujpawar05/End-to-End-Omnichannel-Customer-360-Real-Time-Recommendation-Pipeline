{{ config(
    materialized='table',
    schema='CORE'
) }}

with channels as (

    select 'web' as channel_name
    union all
    select 'mobile'
    union all
    select 'pos'
    union all
    select 'crm'
    union all
    select 'unknown'

)

select
    sha2('channel:' || channel_name, 256) as channel_sk,
    channel_name
from channels
