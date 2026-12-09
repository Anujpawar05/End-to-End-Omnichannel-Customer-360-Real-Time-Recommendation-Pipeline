{{ config(severity='error') }}

{{ detect_payload_conflicts(
    ref('stg_mobile_events'),
    ['business_key'],
    [
        'event_id', 'app_user_id', 'email',
        'session_id', 'event_type', 'product_id',
        'price', 'device_type', 'event_time'
    ]
) }}
