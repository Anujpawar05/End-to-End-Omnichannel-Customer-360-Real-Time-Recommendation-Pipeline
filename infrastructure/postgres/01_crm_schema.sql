CREATE SCHEMA IF NOT EXISTS crm;

CREATE TABLE IF NOT EXISTS crm.customers (
    crm_customer_id TEXT PRIMARY KEY,
    web_user_id BIGINT UNIQUE CHECK (web_user_id > 0),
    customer_name TEXT NOT NULL,
    email TEXT UNIQUE,
    city TEXT,
    loyalty_id TEXT UNIQUE,
    loyalty_tier TEXT,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,

    CHECK (updated_at >= created_at)
);

CREATE INDEX IF NOT EXISTS idx_customers_incremental
ON crm.customers (updated_at, crm_customer_id);

GRANT USAGE ON SCHEMA crm TO crm_reader;
GRANT SELECT ON crm.customers TO crm_reader;