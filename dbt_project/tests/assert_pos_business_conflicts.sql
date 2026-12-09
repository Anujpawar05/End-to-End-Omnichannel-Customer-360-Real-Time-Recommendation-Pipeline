{{ config(severity='error') }}

{{ detect_payload_conflicts(
    ref('stg_pos_transactions'),
    ['business_key'],
    [
        'transaction_id', 'line_id', 'pos_customer_id',
        'loyalty_id', 'store_id', 'product_id',
        'quantity', 'unit_price', 'transaction_time'
    ]
) }}
