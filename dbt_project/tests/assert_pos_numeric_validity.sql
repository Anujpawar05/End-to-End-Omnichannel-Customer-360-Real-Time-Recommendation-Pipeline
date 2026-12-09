select *
from {{ ref('stg_pos_transactions') }}
where product_id <= 0
   or quantity <= 0
   or unit_price < 0
