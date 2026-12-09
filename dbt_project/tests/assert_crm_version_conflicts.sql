{{ config(severity='error') }}

{{ detect_payload_conflicts(
    ref('stg_crm_customers'),
    ['crm_customer_id', 'updated_at'],
    [
        'web_user_id', 'customer_name', 'email',
        'city', 'loyalty_id', 'loyalty_tier',
        'created_at'
    ]
) }}
