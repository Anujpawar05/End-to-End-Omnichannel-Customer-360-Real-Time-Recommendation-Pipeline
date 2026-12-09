{% macro detect_payload_conflicts(
    relation,
    key_columns,
    payload_columns
) %}

with distinct_payloads as (

    select distinct
        {{ key_columns | join(', ') }},
        {{ payload_columns | join(', ') }}
    from {{ relation }}

)

select
    {{ key_columns | join(', ') }},
    count(*) as payload_versions
from distinct_payloads
group by {{ key_columns | join(', ') }}
having count(*) > 1

{% endmacro %}
