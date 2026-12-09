select *
from {{ ref('stg_web_events') }}
where product_id <= 0
   or category_id <= 0
   or user_id <= 0
   or price < 0
