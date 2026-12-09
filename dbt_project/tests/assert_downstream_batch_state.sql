{{ config(severity='error') }}

with batch_states as (

    {{ downstream_batch_state() }}

)

select *
from batch_states
where batch_state like 'BLOCK_%'
