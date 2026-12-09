{{ config(severity='error') }}

select
    p.product_sk,
    p.product_id,
    p.attribute_source

from {{ ref('dim_product') }} p

where p.product_id is not null
and (

    (
        p.attribute_source = 'web'

        and not exists (
            select 1
            from {{ ref('int_web_events') }} w
            where w.product_id = p.product_id
              and w.category_id
                  is not distinct from p.category_id
              and w.category_code
                  is not distinct from p.category_code
              and w.brand
                  is not distinct from p.brand
        )
    )

    or

    (
        p.attribute_source is null

        and exists (
            select 1
            from {{ ref('int_web_events') }} w
            where w.product_id = p.product_id
        )
    )

)
