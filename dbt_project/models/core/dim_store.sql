{{ config(
    materialized='table',
    schema='CORE'
) }}

with stores as (

    select distinct store_id
    from {{ ref('int_pos_transactions') }}
    where store_id is not null

)

select
    sha2('pos:store:' || store_id, 256) as store_sk,
    store_id,
    true as is_synthetic

from stores

union all

select
    sha2('unknown:store', 256),
    null::varchar,
    null::boolean
