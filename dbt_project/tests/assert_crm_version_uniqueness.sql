{{ config(severity='error') }}

select
    crm_customer_id,
    updated_at,
    count(*) as version_count
from {{ ref('int_crm_versions') }}
group by crm_customer_id, updated_at
having count(*) > 1
