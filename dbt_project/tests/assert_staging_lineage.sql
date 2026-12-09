{% set models = [
    'stg_web_events',
    'stg_crm_customers',
    'stg_pos_transactions',
    'stg_mobile_events'
] %}

{% for model in models %}

select
    '{{ model }}' as staging_model,
    source_system,
    batch_id,
    source_occurrence_key
from {{ ref(model) }}
where contract_version is null
   or contract_version <> '1.0'
   or source_locator is null
   or trim(source_locator) = ''
   or batch_id is null
   or not regexp_like(batch_id, '[0-9a-f]{64}')
   or source_occurrence_key is null
   or not regexp_like(source_occurrence_key, '[0-9a-f]{64}')
   or staged_file is null
   or trim(staged_file) = ''
   or staged_row_number is null
   or staged_row_number <= 0
   or ingested_at is null

{% if not loop.last %} union all {% endif %}

{% endfor %}
