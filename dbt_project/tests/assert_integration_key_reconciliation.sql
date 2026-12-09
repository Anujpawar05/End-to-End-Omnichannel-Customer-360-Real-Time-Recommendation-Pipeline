{% set mappings = [
    ('stg_web_events', 'int_web_events',
        ['source_occurrence_key']),
    ('stg_crm_customers', 'int_crm_versions',
        ['crm_customer_id', 'updated_at']),
    ('stg_pos_transactions', 'int_pos_transactions',
        ['business_key']),
    ('stg_mobile_events', 'int_mobile_events',
        ['business_key'])
] %}

with batch_states as (

    {{ downstream_batch_state() }}

),

{% for staging, integration, keys in mappings %}

expected_{{ loop.index }} as (

    select distinct
        {% for key in keys %}
            s.{{ key }}{% if not loop.last %},{% endif %}
        {% endfor %}

    from {{ ref(staging) }} s

    inner join batch_states b
        on s.source_system = b.source_system
       and s.batch_id = b.batch_id

    where b.batch_state in ('PENDING', 'PROCESSED')

),

missing_{{ loop.index }} as (

    select {{ keys | join(', ') }}
    from expected_{{ loop.index }}

    except

    select {{ keys | join(', ') }}
    from {{ ref(integration) }}

),

unexpected_{{ loop.index }} as (

    select {{ keys | join(', ') }}
    from {{ ref(integration) }}

    except

    select {{ keys | join(', ') }}
    from expected_{{ loop.index }}

)

{% if not loop.last %},{% endif %}

{% endfor %}

{% for staging, integration, keys in mappings %}

select
    '{{ integration }}' as model_name,
    'MISSING_KEYS' as failure_type,
    count(*) as failure_count
from missing_{{ loop.index }}
having count(*) > 0

union all

select
    '{{ integration }}' as model_name,
    'UNEXPECTED_KEYS' as failure_type,
    count(*) as failure_count
from unexpected_{{ loop.index }}
having count(*) > 0

{% if not loop.last %} union all {% endif %}

{% endfor %}
