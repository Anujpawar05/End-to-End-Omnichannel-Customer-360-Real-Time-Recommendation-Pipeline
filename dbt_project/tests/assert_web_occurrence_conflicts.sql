{{ config(severity='error') }}

{{ detect_payload_conflicts(
    ref('stg_web_events'),
    ['source_occurrence_key'],
    [
        'event_time', 'event_type', 'product_id',
        'category_id', 'category_code', 'brand',
        'price', 'user_id', 'user_session'
    ]
) }}
