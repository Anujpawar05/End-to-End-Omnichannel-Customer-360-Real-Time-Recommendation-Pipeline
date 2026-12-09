{{ config(
    materialized='table',
    schema='CORE'
) }}

with product_ids as (

    select product_id
    from {{ ref('int_web_events') }}

    union

    select product_id
    from {{ ref('int_pos_transactions') }}

    union

    select product_id
    from {{ ref('int_mobile_events') }}

),

web_attributes as (

    select
        product_id,
        category_id,
        category_code,
        brand

    from {{ ref('int_web_events') }}

    qualify row_number() over (
        partition by product_id
        order by
            (
                iff(category_code is not null, 1, 0)
                + iff(brand is not null, 1, 0)
            ) desc,
            event_time desc,
            source_occurrence_key asc
    ) = 1

)

select
    sha2(
        'product:' || p.product_id::varchar, 256
    ) as product_sk,

    p.product_id,
    w.category_id,
    w.category_code,
    w.brand,

    case
        when w.product_id is not null then 'web'
        else null
    end as attribute_source

from product_ids p

left join web_attributes w
    on p.product_id = w.product_id

union all

select
    sha2('unknown:product', 256),
    null::number(19,0),
    null::number(19,0),
    null::varchar,
    null::varchar,
    null::varchar
