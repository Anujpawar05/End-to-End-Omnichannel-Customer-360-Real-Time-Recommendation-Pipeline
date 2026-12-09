{% set mappings = [
    ('web', 'web_events'),
    ('crm', 'crm_customers'),
    ('pos', 'pos_transactions'),
    ('mobile', 'mobile_events')
] %}

with raw_counts as (

    {% for channel, raw_table in mappings %}

    select
        '{{ channel }}' as source_system,
        batch_id,
        count(*) as raw_count
    from {{ source('raw', raw_table) }}
    group by batch_id

    {% if not loop.last %} union all {% endif %}

    {% endfor %}

),

audit as (

    select
        source_system,
        batch_id,
        count(*) as audit_count,
        sum(expected_records) as expected_records,
        sum(loaded_records) as loaded_records,

        sum(
            case
                when expected_records > 0
                     and load_status = 'LOADED'
                     and loaded_records = expected_records
                     then 0

                when expected_records = 0
                     and load_status = 'SKIPPED_EMPTY'
                     and loaded_records = 0
                     then 0

                else 1
            end
        ) as invalid_status_count

    from {{ source('audit', 'ingestion_batch_audit') }}
    group by source_system, batch_id

)

select
    coalesce(r.source_system, a.source_system) as source_system,
    coalesce(r.batch_id, a.batch_id) as batch_id,
    coalesce(r.raw_count, 0) as raw_count,
    a.audit_count,
    a.expected_records,
    a.loaded_records,
    a.invalid_status_count

from raw_counts r

full outer join audit a
    on r.source_system = a.source_system
   and r.batch_id = a.batch_id

where a.audit_count is null
   or a.audit_count <> 1
   or a.invalid_status_count <> 0
   or coalesce(r.raw_count, 0) <> a.expected_records
   or coalesce(r.raw_count, 0) <> a.loaded_records
