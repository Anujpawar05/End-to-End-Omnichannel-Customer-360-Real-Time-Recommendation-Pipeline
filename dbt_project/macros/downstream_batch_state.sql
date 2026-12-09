{% macro downstream_batch_state() %}

with ingestion as (

    select
        source_system,
        batch_id,
        count(*) as audit_count,
        min(contract_version) as contract_version,
        min(object_sha256) as object_sha256,
        min(expected_records) as expected_records,
        min(loaded_records) as loaded_records,
        min(load_status) as load_status
    from {{ source('audit', 'ingestion_batch_audit') }}
    group by source_system, batch_id

),

downstream as (

    select
        source_system,
        batch_id,
        count(*) as audit_count,
        min(contract_version) as contract_version,
        min(object_sha256) as object_sha256,
        min(processed_records) as processed_records,
        min(publication_id) as publication_id
    from {{ source('audit', 'downstream_batch_audit') }}
    group by source_system, batch_id

)

select
    coalesce(i.source_system, d.source_system) as source_system,
    coalesce(i.batch_id, d.batch_id) as batch_id,
    i.contract_version,
    i.object_sha256,
    i.expected_records,
    d.publication_id,

    case
        when coalesce(i.audit_count, 0) > 1
          or coalesce(d.audit_count, 0) > 1
            then 'BLOCK_DUPLICATE'

        when i.audit_count is null
            then 'BLOCK_ORPHAN'

        when i.source_system not in ('web', 'crm', 'pos', 'mobile')
          or i.contract_version <> '1.0'
          or not regexp_like(i.batch_id, '[0-9a-f]{64}')
          or not regexp_like(i.object_sha256, '[0-9a-f]{64}')
          or i.expected_records < 0
          or i.loaded_records <> i.expected_records
          or not (
              (i.expected_records > 0 and i.load_status = 'LOADED')
              or
              (i.expected_records = 0 and i.load_status = 'SKIPPED_EMPTY')
          )
            then 'BLOCK_INVALID'

        when d.audit_count is null
            then 'PENDING'

        when i.contract_version <> d.contract_version
          or i.object_sha256 <> d.object_sha256
          or i.expected_records <> d.processed_records
          or not regexp_like(d.publication_id, '[0-9a-f]{64}')
            then 'BLOCK_CONFLICT'

        else 'PROCESSED'
    end as batch_state

from ingestion i

full outer join downstream d
    on i.source_system = d.source_system
   and i.batch_id = d.batch_id

{% endmacro %}
