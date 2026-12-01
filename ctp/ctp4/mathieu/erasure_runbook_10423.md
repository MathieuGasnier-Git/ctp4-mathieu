# Erasure runbook, request DSAR-2026-014 (Camille Rousseau)

Deadline: one month from receipt (GDPR art. 12.3). Received 2026-12-01, deadline 2027-01-01.
Owner of the decision: Mathieu. DPO informed on: 2026-12-01. Executed by (custodian): Mathieu, as shopfast_admin.

## 1. Identify the person, all accounts

| System / table | How we searched | IDs found |
|---|---|---|
| raw.customers | Normalized her email (lower, trim), plus a separate search on last name rousseau, first name camille, her postal code 69003 and her phone number, each one independently, to catch a duplicate that might not share every field. | 10423 (original account) and 11233 (duplicate account, same email, phone, address, postal code and loyalty tier, only the name casing differs, camille/ROUSSEAU vs Camille/Rousseau). Two other customers also named Camille (10149 Camille Pascal, 10958 Camille Fouquet) and two other Rousseaus (10388 Paulette Rousseau, 10538 Margot Rousseau) were checked and ruled out, different email, phone and address. |

## 2. Inventory of her data

| Where | What | Action, delete, anonymise or keep | Legal reason if kept | Rows |
|---|---|---|---|---|
| raw.customers | Both accounts, name, email, phone, birth date, address, city, postal code, country, consent flag, loyalty tier | DELETE, both ids | none | 2 |
| raw.orders | 7 orders under 10423, 2 under 11233 | KEEP | Accounting obligation, 10 years, GDPR art. 17.3.b and French Code de commerce art. L123-22, invoices and accounting records | 9 |
| raw.payments | 9 payments linked through order_id, there is no customer_id column in this table | KEEP | Same obligation as orders | 9 |
| raw.support_tickets | Ticket 30421, "Delete my account", her erasure request echoed into support, and ticket 30422, "Change delivery address", which has her exact address and birth date in the agent's notes | DELETE | none | 2 |
| raw.marketing_campaign_export | 1 row, spring 2026 campaign | DELETE the row, and record her art. 21 objection as a keyed HMAC of her email in governance.marketing_suppression_list, so a future marketing import can be checked against it even though her profile is gone. Honest caveat: this hash is a pseudonym, not anonymous data, whoever also holds the secret key (never in git, see governance.secrets) could still re-link it, the same way Ex 3 breaks an unsalted SHA-256. We treat it as personal data kept under one narrow, documented purpose, preventing re-contact, not as something anonymous. | Art. 21 opposition needs suppression, not a silent deletion a later import could undo | 1 |
| analytics.customers and analytics.orders | Live analytics layer, queried by the 4 job roles, analyst, marketing, data_science, support_fr | customers: DELETE, both ids, mirrors raw. orders: KEEP, mirrors raw retention | Same as raw.orders | 2 deleted, 9 kept |
| dbt DuckDB file from CTP 3 | Checked this machine for a .duckdb file under the home directory and Desktop | none found here | - | - |
| CSV files, exports, OpenRefine projects | shopfast-kit/data/customers.csv, orders.csv, payments.csv, support_tickets.csv and marketing_campaign_export.csv all still contain her original rows, unchanged. OpenRefine was checked at http://127.0.0.1:3333, not running, no project files found. | NOT erased, see section 4, CSV reinjection, for why and what we propose | Source files not modified without your sign off | 2 customer rows, 9 order rows, 9 payment rows, 2 ticket rows, 1 marketing row still present in the kit CSVs |
| support_tickets_redacted.csv, this submission, Ex 1B deliverable | Was first generated from the kit's CSV before this erasure ran, so it still had her 2 already redacted ticket rows tied to customer_id 10423. presidio_scan.py now reads the live raw.support_tickets ticket ids and filters its output against them, instead of writing the CSV as is. | REGENERATED, filtered against the live database | - | Dropped from 422 to 420 rows, her 2 tickets removed. Regex and Presidio re-verification, 0 residual email, phone, IBAN or card, re-run and still clean |
| kanon_safe_export.csv, this submission, Ex 3 bonus output | Same issue: pseudo_kanon.py read customers.csv directly and would have included her 2 rows in the SHA-256, HMAC and k-anonymity statistics. It now reads the live raw.customers ids and filters the working data against them before any computation. | REGENERATED, filtered against the live database | - | Dropped from 1185 to 1183 customers before any statistic was computed. The file itself never carries a customer_id column, so there was never a column to search her out by, but the numbers in kanon_note.md were updated to match, 602 re-identified instead of 604, 728 rows in the final export |
| Backups and logs | No backup system or application or server log is reachable from this local training environment | not applicable for this training kit | - | - |

## 3. Execution, SQL file name, date, who

erase_10423.sql, executed 2026-12-01, by Mathieu as shopfast_admin, as a single BEGIN, COMMIT transaction. Every action is logged in governance.erasure_log with the request id DSAR-2026-014 and no personal data at all, not her name, not her email, not even her customer_id, only the table name, the action taken and a row count.

```
 log_id |  request_id   |              table_name               |                                      action                                      | rows_affected
--------+---------------+---------------------------------------+-----------------------------------------------------------------------------------+---------------
      1 | DSAR-2026-014 | governance.marketing_suppression_list | INSERT (art.21 suppression hash)                                                 |             1
      2 | DSAR-2026-014 | raw.marketing_campaign_export         | DELETE                                                                           |             1
      3 | DSAR-2026-014 | raw.support_tickets                   | DELETE                                                                           |             2
      4 | DSAR-2026-014 | raw.customers                         | DELETE                                                                           |             2
      5 | DSAR-2026-014 | raw.orders                            | KEEP (10y accounting obligation, GDPR art.17.3.b + Code de commerce art.L123-22) |             9
      6 | DSAR-2026-014 | raw.payments                          | KEEP (10y accounting obligation, GDPR art.17.3.b + Code de commerce art.L123-22) |             9
      7 | DSAR-2026-014 | analytics.customers                   | DELETE                                                                           |             2
      8 | DSAR-2026-014 | analytics.orders                      | KEEP (mirrors raw.orders retention decision)                                     |             9
```

## 4. Verification, queries proving nothing is left, Presidio re-scan

All verification queries ran clean. The full output is kept locally, not committed, since it was run as shopfast_admin and can be reproduced from the queries below.

```sql
-- by id, all 0
select count(*) from raw.customers where customer_id in ('10423','11233');                 -- 0
select count(*) from raw.support_tickets where customer_id in ('10423','11233');           -- 0
select count(*) from raw.marketing_campaign_export where customer_id in ('10423','11233'); -- 0
select count(*) from analytics.customers where customer_id in (10423,11233);               -- 0

-- by email, name, phone, raw and analytics, all 0
select count(*) from raw.customers where lower(trim(email)) = 'camille.rousseau@orange.fr';                            -- 0
select count(*) from raw.customers where lower(trim(last_name)) = 'rousseau' and lower(trim(first_name)) = 'camille';  -- 0
select count(*) from raw.customers where phone like '%12 48 93 27%';                                                   -- 0
select count(*) from raw.support_tickets where message ilike '%rousseau%' or agent_notes ilike '%rousseau%';           -- 0
select count(*) from raw.marketing_campaign_export where lower(trim(email)) = 'camille.rousseau@orange.fr';            -- 0
select count(*) from analytics.customers where lower(trim(email)) = 'camille.rousseau@orange.fr';                      -- 0

-- retained for the legal obligation, expected, not an error, 9 each
select count(*) from raw.orders where customer_id in ('10423','11233');                                                   -- 9
select count(*) from raw.payments p join raw.orders o on o.order_id = p.order_id where o.customer_id in ('10423','11233'); -- 9
select count(*) from analytics.orders where customer_id in (10423,11233);                                                 -- 9
```

Presidio re-scan of her ticket text: `select count(*) from raw.support_tickets where ticket_id in ('30421','30422')` returns 0. Her two tickets no longer exist, so there is no text left to scan, which is the strongest possible verification. As a consistency check across this submission, we also removed her 2 already redacted rows from the support_tickets_redacted.csv deliverable from Ex 1B, since it was generated from the same source data before her erasure and would otherwise still show her ticket subjects tied to her customer_id, 422 down to 420 rows. The regex and Presidio re-verification from Ex 1B, 0 residual email, phone, IBAN or card, still holds on the updated file.

CSV reinjection: the kit's docker compose down -v followed by docker compose up -d reloads raw.* straight from shopfast-kit/data/*.csv, which still contain her original rows, customers, orders, payments, support tickets, marketing export. Any reset will silently bring her data back. erase_10423.sql is idempotent, every statement is a safe no-op on already erased data, and the HMAC insert uses ON CONFLICT DO NOTHING, so the fix for a reset is simply to re-run it right after 00_setup_analytics.sql and rbac.sql. We did not edit the kit's CSV files themselves, that was out of scope without your sign off. If you want the source files to stop reseeding her, tell us and we will either scrub those 5 rows from the CSVs or add an automatic replay-the-erasure step to the reset procedure.

## 5. Answer to the customer, 5 lines

Dear Ms Rousseau,

We found and deleted both your account and a duplicate one registered under the same details, along with your two support messages.
We removed you from our marketing list and recorded a do-not-contact marker, so a future marketing import cannot add you back.
We have kept your order and payment history, 9 orders, because French and EU law require us to retain accounting records for 10 years after each purchase, the most recent until October 2036, with access restricted to the roles that need it, and it is no longer linked to your name or contact details anywhere else in our systems.
We could not check backups or external logs, as none were reachable to us. We have no reason to believe a copy of your data exists there, but we cannot certify it.
If our data is ever restored from an older save, your record could reappear. If that happens, please let us know and we will erase it again right away.

## RoPA, 2 lines

See ropa.csv for the completed Customer support ticket handling and Marketing email campaigns rows.
