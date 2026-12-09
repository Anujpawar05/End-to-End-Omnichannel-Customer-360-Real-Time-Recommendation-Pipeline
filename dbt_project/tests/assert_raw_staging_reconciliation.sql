{% set mappings = [
    ('web', 'web_events', 'stg_web_events'),
    ('crm', 'crm_customers', 'stg_crm_customers'),
    ('pos', 'pos_transactions', 'stg_pos_transactions'),
    ('mobile', 'mobile_events', 'stg_mobile_events')
] %}

with reconciliation as (

    {% for channel, raw_table, staging_model in mappings %}

    select
        '{{ channel }}' as source_system,
        coalesce(r.batch_id, s.batch_id) as batch_id,
        coalesce(r.record_count, 0) as raw_count,
        coalesce(s.record_count, 0) as staging_count
    from (
        select batch_id, count(*) as record_count
        from {{ source('raw', raw_table) }}
        group by batch_id
    ) r
    full outer join (
        select batch_id, count(*) as record_count
        from {{ ref(staging_model) }}
        group by batch_id
    ) s on r.batch_id = s.batch_id

    {% if not loop.last %} union all {% endif %}

    {% endfor %}
)

select *
from reconciliation
where raw_count <> staging_count
