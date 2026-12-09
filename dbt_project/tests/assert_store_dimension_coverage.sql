{{ config(severity='error') }}

with expected as (

    select distinct store_id
    from {{ ref('int_pos_transactions') }}
    where store_id is not null

),

actual as (

    select store_id
    from {{ ref('dim_store') }}
    where store_id is not null

),

missing as (

    select store_id from expected
    except
    select store_id from actual

),

unexpected as (

    select store_id from actual
    except
    select store_id from expected

),

unknown_member as (

    select count(*) as member_count
    from {{ ref('dim_store') }}
    where store_id is null
      and store_sk = sha2('unknown:store', 256)
      and is_synthetic is null

)

select
    'MISSING_STORE' as failure_type,
    count(*) as failure_count
from missing
having count(*) > 0

union all

select
    'UNEXPECTED_STORE',
    count(*)
from unexpected
having count(*) > 0

union all

select
    'INVALID_UNKNOWN_MEMBER',
    member_count
from unknown_member
where member_count <> 1

union all

select
    'INVALID_STORE_METADATA',
    count(*)
from {{ ref('dim_store') }}
where (
    store_id is not null
    and (
        is_synthetic is distinct from true
        or store_sk <> sha2('pos:store:' || store_id, 256)
        or trim(store_id) = ''
    )
)
or (
    store_id is null
    and (
        store_sk <> sha2('unknown:store', 256)
        or is_synthetic is not null
    )
)
having count(*) > 0
