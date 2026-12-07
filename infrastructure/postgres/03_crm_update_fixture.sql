DO $$
DECLARE
    affected_rows INTEGER;
BEGIN
    UPDATE crm.customers
    SET
        loyalty_tier = CASE
            WHEN loyalty_tier = 'Gold' THEN 'Silver'
            ELSE 'Gold'
        END,
        updated_at = TIMESTAMPTZ '2019-09-03 00:00:00+00'
    WHERE crm_customer_id IN (
        'CRM0000001',
        'CRM0000002',
        'CRM0000003'
    )
    AND updated_at = TIMESTAMPTZ '2019-09-01 00:00:00+00';

    GET DIAGNOSTICS affected_rows = ROW_COUNT;

    IF affected_rows <> 3 THEN
        RAISE EXCEPTION
            'Expected 3 updates, found %', affected_rows;
    END IF;

    RAISE NOTICE 'Updated % customers', affected_rows;
END $$;