{% macro pending_batches() %}

with batch_states as (

    {{ downstream_batch_state() }}

)

select
    source_system,
    batch_id,
    contract_version,
    object_sha256,
    expected_records
from batch_states
where batch_state = 'PENDING'
  and not exists (
      select 1
      from batch_states
      where batch_state like 'BLOCK_%'
  )

{% endmacro %}
