{% macro incremental_source_records(
    relation,
    source_name,
    key_columns
) %}

with batch_states as (

    {{ downstream_batch_state() }}

),

committed_records as (

    select s.*
    from {{ relation }} s

    inner join batch_states b
        on s.source_system = b.source_system
       and s.batch_id = b.batch_id

    where b.source_system = '{{ source_name }}'
      and b.batch_state in ('PENDING', 'PROCESSED')
      and not exists (
          select 1
          from batch_states
          where batch_state like 'BLOCK_%'
      )

),

affected_keys as (

    select distinct
        {{ key_columns | join(', ') }}
    from committed_records s

    {% if is_incremental() %}

    where exists (
        select 1
        from batch_states b
        where b.source_system = s.source_system
          and b.batch_id = s.batch_id
          and b.batch_state = 'PENDING'
    )

    {% endif %}

),

affected_records as (

    select s.*
    from committed_records s

    inner join affected_keys k
        on
        {% for key in key_columns %}
            s.{{ key }} = k.{{ key }}
            {% if not loop.last %} and {% endif %}
        {% endfor %}

)

{{ deduplicate_records('affected_records', key_columns) }}

{% endmacro %}
