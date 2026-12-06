-- Data quality checks
SELECT
    COUNT(*) AS total_customers,
    COUNT(DISTINCT crm_customer_id) AS unique_customers,
    COUNT(DISTINCT web_user_id) AS unique_web_users,
    COUNT(DISTINCT email) AS unique_emails,
    COUNT(DISTINCT loyalty_id) AS unique_loyalty_ids,
    COUNT(*) FILTER (
        WHERE updated_at < created_at
    ) AS invalid_timestamps,
    COUNT(*) FILTER (
        WHERE email IS NULL
        OR email NOT LIKE '%@example.invalid'
    ) AS invalid_emails
FROM crm.customers;

-- Effective reader privileges
SELECT
    has_table_privilege(
        'crm_reader', 'crm.customers', 'SELECT'
    ) AS can_read,
    has_table_privilege(
        'crm_reader', 'crm.customers', 'INSERT'
    ) AS can_insert,
    has_table_privilege(
        'crm_reader', 'crm.customers', 'UPDATE'
    ) AS can_update,
    has_table_privilege(
        'crm_reader', 'crm.customers', 'DELETE'
    ) AS can_delete,
    has_table_privilege(
        'crm_reader', 'crm.customers', 'TRUNCATE'
    ) AS can_truncate;