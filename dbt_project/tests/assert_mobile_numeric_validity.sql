select *
from {{ ref('stg_mobile_events') }}
where product_id <= 0
   or price < 0
