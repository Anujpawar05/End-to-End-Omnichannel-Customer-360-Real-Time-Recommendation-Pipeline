{{ config(severity='error') }}

with expected as (

    select product_id
    from {{ ref('int_web_events') }}

    union

    select product_id
    from {{ ref('int_pos_transactions') }}

    union

    select product_id
    from {{ ref('int_mobile_events') }}

),

actual as (

    select product_id
    from {{ ref('dim_product') }}
    where product_id is not null

),

missing as (

    select product_id from expected
    except
    select product_id from actual

),

unexpected as (

    select product_id from actual
    except
    select product_id from expected

),

unknown_member as (

    select count(*) as member_count
    from {{ ref('dim_product') }}
    where product_id is null
      and product_sk = sha2('unknown:product', 256)
      and category_id is null
      and category_code is null
      and brand is null
      and attribute_source is null

)

select
    'MISSING_PRODUCT' as failure_type,
    count(*) as failure_count
from missing
having count(*) > 0

union all

select
    'UNEXPECTED_PRODUCT',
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
    'INVALID_PRODUCT_METADATA',
    count(*)
from {{ ref('dim_product') }}
where (
    product_id is not null
    and (
        product_id <= 0
        or product_sk <> sha2(
            'product:' || product_id::varchar, 256
        )
        or (
            attribute_source is null
            and (
                category_id is not null
                or category_code is not null
                or brand is not null
            )
        )
    )
)
or (
    product_id is null
    and product_sk <> sha2('unknown:product', 256)
)
having count(*) > 0
