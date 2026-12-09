{{ config(severity='error') }}

select
    source_occurrence_key,
    is_zero_price,
    is_missing_session

from {{ ref('stg_web_events') }}

where is_zero_price is distinct from (price = 0)

   or is_missing_session is distinct from (
       user_session is null
   )

   or is_zero_price is distinct from (
       coalesce(
           array_contains(
               'ZERO_PRICE'::variant,
               as_array(try_parse_json(warnings))
           ),
           false
       )
   )

   or is_missing_session is distinct from (
       coalesce(
           array_contains(
               'MISSING_SESSION'::variant,
               as_array(try_parse_json(warnings))
           ),
           false
       )
   )

   or typeof(try_parse_json(warnings))
       is distinct from 'ARRAY'
