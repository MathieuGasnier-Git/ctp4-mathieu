# CTP 4, Privacy Security and Access Control, Mathieu

## Files

| File | Exercise | What it is |
|---|---|---|
| `classification_matrix.csv` | Ex 1A | 16 column classification of customers, payments, support_tickets: category, level, who sees it in clear, masking rule |
| `presidio_scan.py` | Ex 1B | Script: baseline scan, tuning (TODO 2 to 5), anonymisation |
| `support_tickets_redacted.csv` | Ex 1B | Anonymised support tickets, 422 minus 2 equals 420 rows. presidio_scan.py checks the live raw.support_tickets table and drops any ticket that no longer exists there, so Camille's 2 tickets (erased in Ex 4) are removed automatically on every re-run |
| `precision_note.md` | Ex 1B | Short precision note, before and after tuning |
| `precision_annex_local.md` | Ex 1B | Full detail behind the note: the 20 DATE_TIME and 20 PERSON findings judged one by one. Not committed, kept local for your own review |
| `rbac.sql` | Ex 2 | Roles, masked and filtered views, salted hash view, row level security. Idempotent |
| `test_access_output.txt` | Ex 2 | Output of test_access.py after rbac.sql: 9/9 all tests pass |
| `pseudo_kanon.py` | Ex 3 | SHA-256 vs HMAC re-identification attack, k-anonymity generalisation and suppression |
| `kanon_note.md` | Ex 3 | Short note on when an export is anonymous enough to leave ShopFast |
| `erase_10423.sql` | Ex 4 | Single transaction erasing customer 10423 and its duplicate account 11233 |
| `erasure_runbook_10423.md` | Ex 4 | Full runbook: inventory, decisions, log, verification queries, 5 line answer to Camille |
| `ropa.csv` | Ex 4 | 2 completed RoPA lines, support and marketing |
| `retention_policy.md` | Ex 5 | Retention schedule, legal hold rule, RACI |

Not committed, see .gitignore: pii_findings.csv and pii_findings_tuned.csv (real shaped PII findings), the sample_datetime_20 and sample_person_20 and check_ambiguous files (manual review samples, first pass and second pass), run.log and score_dist.log and verify_redacted.log (local run logs), precision_annex_local.md, .env, .venv.

kanon_safe_export.csv is committed. It carries no direct identifier (no customer_id) and every row has k>=5 on its quasi identifiers, so it is the anonymised output Ex 3 was asked to produce, not raw data.

## Three short notes

Ex 1B, Presidio precision. We checked DATE_TIME over the whole population, not just a sample, because a real birth date has a clear YYYY-MM-DD shape: 62/62 in agent_notes are real (100%), 0/539 in message are real (0%), combined 62/601 = 10.3%. A first 20 item sample mixing both columns landed on 4/20 = 20% by chance, which fits that split and does not contradict it. Tuning removed DATE_TIME from message only (we removed the entity, we did not just raise the threshold) and kept it in agent_notes. Since 0 of the 539 message hits were ever real, this cost no recall here, but on data where message did hold a real date, the same change would have silently missed it. For PERSON, a first sample was 90% precise and a second, independent sample from the tuned run was 85% (17/20, combined 35/40 = 87.5%), which makes sense since PERSON was never retuned. score_threshold stayed at 0.4 the whole time: every entity type scores the same value every time in this data (phone numbers always score exactly 0.40), so raising the threshold cannot tell a good PERSON hit from a bad one, it would only drop every phone number, which is a mistake we made once and fixed. Full detail in precision_note.md and precision_annex_local.md.

Ex 3, k-anonymity. A plain SHA-256 of an email re-identified 602 of the 1183 live customers (after Ex 4 erased Camille's 2 accounts) against 600 leaked emails. More than 600 because 32 of the leaked emails belong to a customer with a duplicate account, matching 2 rows each, while 30 leaked emails do not match anyone at all (538x1 + 32x2 + 30x0 = 602). A keyed HMAC re-identified 0. On the postal_code plus birth_year plus loyalty_tier export, 91.2% of rows were unique (k=1). Only generalising all the way to country plus decade, then suppressing groups with k<5, made every remaining row safe, at the cost of 455 of 1183 rows (38.5%). Full detail in kanon_note.md.

Ex 2, what an analyst could still learn about Camille (10423), before her Ex 4 erasure. Before erase_10423.sql ran, querying analytics.v_customers_masked as ana for customer_id 10423 and 11233 both returned the same thing: first initial C, email masked c***@orange.fr, country FR, loyalty tier gold, birth decade 1990, identical on every masked field. Joined to analytics.orders, which analyst can read directly, the analyst also saw her full order history by customer_id, 9 orders with dates and amounts. So an analyst could not read her name, real email, phone or address, but could strongly suspect the two ids were the same person since every masked field matched, and could reconstruct her whole purchase history. Masking protects identity fields, not behaviour. After Ex 4, both ids and the link between those 9 orders and a name are gone from analytics.customers. The orders themselves stay, for the legal retention, now visible to the analyst only as anonymous rows.

## Why v_marketing_audience returns 801, not 814

The view's WHERE has_marketing_consent filter never excluded customers who cannot actually receive an email. Here is the exact breakdown, queried directly on analytics.customers as it stands now (1231 rows, after Ex 4 erased 10423 and 11233):

| | count |
|---|---|
| total analytics.customers | 1231 |
| consenting (has_marketing_consent) | 836 |
| consenting with a NULL or empty email | 24 |
| consenting with a malformed email (no @ plus domain, for example markus.flantz@ or honore.besson@@proton.me) | 11 |
| consenting with a valid, deliverable email | 801 |
| check: 24 + 11 + 801 | 836, correct |

The same breakdown on the kit's customers.csv before Ex 4 (1233 rows, Camille's 2 accounts still there) gives 838 consenting, 24 null, 11 malformed, 803 valid. 2 of those 803 are Camille's own accounts, both consenting, both with a well formed email, so 803 - 2 = 801, exactly matching the live figure.

A NULL email gets grouped together by GROUP BY, so 24 unrelated customers with no email at all can look like 24 duplicate accounts at first glance. They are not. We decided that a malformed email cannot receive a campaign either, so it belongs in the same exclude bucket as a NULL one, not left in. rbac.sql now filters on has_marketing_consent and a regex that the email must match (a regex match on a NULL value is false by itself, so this also covers the NULL case). 801 is the number the data gives, it does not depend on the 814 figure mentioned in class. We checked the real breakdown instead of adjusting the fix to match that number, and 814 does not correspond to any filter we can defend here: 814 is just 838 minus the 24 null emails, while still counting the 11 malformed ones as reachable, which they are not.

## Notes on the environment

Ran locally against the shopfast-kit Postgres container (Docker Desktop). The SHOPFAST_KIT_DIR environment variable, default ~/Desktop/CTP 4/shopfast-kit, points presidio_scan.py and pseudo_kanon.py at the kit, since this submission folder is not a sibling of shopfast-kit the way the original 04_CTP4 folder was. SHOPFAST_HMAC_SECRET must be exported before running pseudo_kanon.py, it is never hardcoded or committed.

No gap was found between classification_matrix_template.csv and the real schema. All 16 template columns, including address, exist exactly as named in raw.customers, raw.payments and raw.support_tickets.
