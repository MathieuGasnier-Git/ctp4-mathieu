-- CTP 4 - Exercise 2: ShopFast access policy
-- Check with: python test_access.py

DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'analyst')      THEN CREATE ROLE analyst NOLOGIN; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'marketing')    THEN CREATE ROLE marketing NOLOGIN; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'data_science') THEN CREATE ROLE data_science NOLOGIN; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'support_fr')   THEN CREATE ROLE support_fr NOLOGIN; END IF;
END $$;
GRANT analyst TO ana; GRANT marketing TO mkt; GRANT data_science TO ds; GRANT support_fr TO sup_fr;

-- TODO 2: revoke raw from PUBLIC, grant USAGE on analytics
REVOKE ALL ON SCHEMA raw FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA raw FROM PUBLIC;
GRANT USAGE ON SCHEMA analytics TO analyst, marketing, data_science, support_fr;

CREATE SCHEMA IF NOT EXISTS governance;
REVOKE ALL ON SCHEMA governance FROM PUBLIC;

-- TODO 3: masked view for analysts
CREATE OR REPLACE VIEW analytics.v_customers_masked AS
SELECT
    customer_id,
    left(first_name, 1)                               AS first_initial,
    regexp_replace(email, '^(.).*(@.*)$', '\1***\2')   AS email_masked,
    country_code,
    loyalty_tier,
    (birth_year / 10) * 10                             AS birth_decade
FROM analytics.customers;

GRANT SELECT ON analytics.v_customers_masked TO analyst;
GRANT SELECT ON analytics.orders TO analyst;

-- TODO 4: marketing audience view (consented, deliverable emails only)
CREATE OR REPLACE VIEW analytics.v_marketing_audience AS
SELECT customer_id, email, first_name, loyalty_tier
FROM analytics.customers
WHERE has_marketing_consent
  AND email ~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$';

GRANT SELECT ON analytics.v_marketing_audience TO marketing;

-- TODO 5: data science salted hash view
CREATE TABLE IF NOT EXISTS governance.secrets (name TEXT PRIMARY KEY, value TEXT NOT NULL);
INSERT INTO governance.secrets (name, value)
VALUES ('ds_hash_salt', md5(random()::text || clock_timestamp()::text))
ON CONFLICT (name) DO NOTHING;

CREATE OR REPLACE VIEW analytics.v_ds_churn_features AS
SELECT
    encode(sha256(convert_to(c.customer_id::text || ':' || s.value, 'UTF8')), 'hex') AS customer_pseudo_id,
    c.country_code,
    c.loyalty_tier,
    count(o.order_id)                    AS orders_count,
    coalesce(sum(o.total_amount_eur), 0) AS total_spent_eur,
    max(o.order_date)                    AS last_order_date
FROM analytics.customers c
LEFT JOIN analytics.orders o ON o.customer_id = c.customer_id
CROSS JOIN (SELECT value FROM governance.secrets WHERE name = 'ds_hash_salt') s
GROUP BY c.customer_id, c.country_code, c.loyalty_tier, s.value;

GRANT SELECT ON analytics.v_ds_churn_features TO data_science;

-- TODO 6: support_fr column grant + row level security
GRANT SELECT (customer_id, first_name, last_name, phone, country_code) ON analytics.customers TO support_fr;

ALTER TABLE analytics.customers ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS support_fr_france_only ON analytics.customers;
CREATE POLICY support_fr_france_only ON analytics.customers
    FOR SELECT TO support_fr
    USING (country_code = 'FR');
