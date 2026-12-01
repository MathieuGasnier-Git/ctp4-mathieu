-- CTP 4 - Exercise 4: erase customer 10423 and duplicate account 11233 (DSAR-2026-014)

BEGIN;

CREATE SCHEMA IF NOT EXISTS governance;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS governance.erasure_log (
    log_id        BIGSERIAL PRIMARY KEY,
    request_id    TEXT NOT NULL,
    table_name    TEXT NOT NULL,
    action        TEXT NOT NULL,
    rows_affected INT  NOT NULL,
    executed_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    executed_by   TEXT NOT NULL DEFAULT current_user
);

CREATE TABLE IF NOT EXISTS governance.secrets (name TEXT PRIMARY KEY, value TEXT NOT NULL);
INSERT INTO governance.secrets (name, value)
VALUES ('marketing_suppression_key', md5(random()::text || clock_timestamp()::text))
ON CONFLICT (name) DO NOTHING;

CREATE TABLE IF NOT EXISTS governance.marketing_suppression_list (
    email_hmac      TEXT PRIMARY KEY,
    dsar_request_id TEXT NOT NULL,
    suppressed_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

DO $$
DECLARE
    v_count INT;
    v_salt  TEXT;
BEGIN
    SELECT value INTO v_salt FROM governance.secrets WHERE name = 'marketing_suppression_key';

    -- art 21: suppression hash, recorded before the customer row is deleted
    INSERT INTO governance.marketing_suppression_list (email_hmac, dsar_request_id)
    SELECT DISTINCT encode(hmac(lower(trim(email)), v_salt, 'sha256'), 'hex'), 'DSAR-2026-014'
    FROM raw.customers
    WHERE customer_id IN ('10423', '11233')
    ON CONFLICT (email_hmac) DO NOTHING;
    GET DIAGNOSTICS v_count = ROW_COUNT;
    INSERT INTO governance.erasure_log (request_id, table_name, action, rows_affected)
    VALUES ('DSAR-2026-014', 'governance.marketing_suppression_list', 'INSERT (art.21 suppression hash)', v_count);

    -- marketing export
    DELETE FROM raw.marketing_campaign_export WHERE customer_id IN ('10423', '11233');
    GET DIAGNOSTICS v_count = ROW_COUNT;
    INSERT INTO governance.erasure_log (request_id, table_name, action, rows_affected)
    VALUES ('DSAR-2026-014', 'raw.marketing_campaign_export', 'DELETE', v_count);

    -- support tickets
    DELETE FROM raw.support_tickets WHERE customer_id IN ('10423', '11233');
    GET DIAGNOSTICS v_count = ROW_COUNT;
    INSERT INTO governance.erasure_log (request_id, table_name, action, rows_affected)
    VALUES ('DSAR-2026-014', 'raw.support_tickets', 'DELETE', v_count);

    -- customers
    DELETE FROM raw.customers WHERE customer_id IN ('10423', '11233');
    GET DIAGNOSTICS v_count = ROW_COUNT;
    INSERT INTO governance.erasure_log (request_id, table_name, action, rows_affected)
    VALUES ('DSAR-2026-014', 'raw.customers', 'DELETE', v_count);

    -- orders and payments: kept, 10y accounting obligation
    SELECT count(*) INTO v_count FROM raw.orders WHERE customer_id IN ('10423', '11233');
    INSERT INTO governance.erasure_log (request_id, table_name, action, rows_affected)
    VALUES ('DSAR-2026-014', 'raw.orders', 'KEEP (10y accounting obligation, GDPR art.17.3.b + Code de commerce art.L123-22)', v_count);

    SELECT count(*) INTO v_count
    FROM raw.payments p JOIN raw.orders o ON o.order_id = p.order_id
    WHERE o.customer_id IN ('10423', '11233');
    INSERT INTO governance.erasure_log (request_id, table_name, action, rows_affected)
    VALUES ('DSAR-2026-014', 'raw.payments', 'KEEP (10y accounting obligation, GDPR art.17.3.b + Code de commerce art.L123-22)', v_count);

    -- mirror the same decisions in the analytics layer
    DELETE FROM analytics.customers WHERE customer_id IN (10423, 11233);
    GET DIAGNOSTICS v_count = ROW_COUNT;
    INSERT INTO governance.erasure_log (request_id, table_name, action, rows_affected)
    VALUES ('DSAR-2026-014', 'analytics.customers', 'DELETE', v_count);

    SELECT count(*) INTO v_count FROM analytics.orders WHERE customer_id IN (10423, 11233);
    INSERT INTO governance.erasure_log (request_id, table_name, action, rows_affected)
    VALUES ('DSAR-2026-014', 'analytics.orders', 'KEEP (mirrors raw.orders retention decision)', v_count);
END $$;

COMMIT;
