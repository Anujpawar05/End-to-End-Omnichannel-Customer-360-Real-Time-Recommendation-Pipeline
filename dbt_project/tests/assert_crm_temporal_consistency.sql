select *
from {{ ref('stg_crm_customers') }}
where updated_at < created_at
   or web_user_id <= 0
