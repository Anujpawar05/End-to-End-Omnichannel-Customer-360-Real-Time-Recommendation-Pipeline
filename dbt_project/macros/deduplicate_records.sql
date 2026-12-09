{% macro deduplicate_records(relation, partition_columns) %}

select *
from {{ relation }}

qualify row_number() over (
    partition by {{ partition_columns | join(', ') }}
    order by
        ingested_at asc,
        batch_id asc,
        staged_file asc,
        staged_row_number asc
) = 1

{% endmacro %}
