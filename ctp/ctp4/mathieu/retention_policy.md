# ShopFast data retention policy, draft

Version 0.1. Owner: Data Engineering lead. Approved by DPO on: ______. Review every 12 months.

## 1. Purpose and scope

This policy exists so ShopFast only keeps personal data for as long as it actually needs it, GDPR art. 5.1.e, storage limitation. It covers the ShopFast Postgres database, schemas raw, analytics and governance, the kit's source CSV files, and the backups and logs around them. It follows what Ex 4, erasing customer 10423, actually found in the data, so the periods below match the reasons given in erasure_runbook_10423.md and ropa.csv.

## 2. Retention schedule

| Data category | Example tables | Retention period | Starts from | Legal or business reason | Action at the end |
|---|---|---|---|---|---|
| Customer account | raw.customers | 3 years of inactivity | Last order or last login | Business necessity, an inactive account has no remaining service purpose, plus CNIL's general 3 year guidance for the commercial relationship window | Anonymise, keep an aggregate trace if still useful, or delete |
| Orders and invoices | raw.orders, raw.payments | 10 years | Order or invoice date | Legal obligation, French Code de commerce art. L123-22, accounting records, which GDPR art. 17.3.b recognises as a valid reason to refuse an otherwise valid erasure request | Delete, after optional archival for the last 1 to 2 years of the window |
| Support tickets | raw.support_tickets | 3 years after ticket closure | Ticket closed or resolved date | Business necessity, covers the realistic window for a warranty claim or a dispute about the exchange. No single statute sets a specific period for support logs, so this is a proportionality choice, not a hard legal minimum | Delete |
| Marketing lists | raw.marketing_campaign_export | 3 years after the last contact with the prospect or customer for marketing purposes | Last marketing interaction, open, click, or last order if also a customer | CNIL recommendation for commercial prospection data | Delete, or ask for fresh consent to keep marketing |
| Analytics aggregates | marts, analytics.v_* views | Indefinite once truly aggregated and k-anonymous, see Ex 3, k>=5, no direct identifier. Otherwise follows the source table above | Not applicable for aggregates, source retention otherwise | Aggregated, k-anonymous statistics are no longer personal data under GDPR, so storage limitation does not apply to them | None needed once anonymous. Delete or refresh row level marts when the source record is deleted |
| Logs and backups | DB backups, access and connection logs | Backups, 30 days rolling. Access and security logs, 12 months | Backup creation date, or log entry date | Business continuity for backups, CNIL guidance on reasonable log retention for security purposes | Automatic overwrite or deletion for backups, automatic purge for logs |

## 3. Legal hold

A legal hold suspends the normal deletion or anonymisation schedule above for a specific customer, order, or dataset, when there is an active dispute, audit, or law enforcement request that needs the data kept longer than usual.

Who can place or lift a hold: the DPO and Legal counsel, jointly. Engineering cannot place a hold on its own, and cannot lift one without DPO sign off.

How it is recorded: a row in a governance.legal_hold register, with the scope, for example a customer_id or a table, the reason, who requested it, the start date, an expected review date, and the date it was lifted. Any purge or erasure job, including a re-run of something like erase_10423.sql, must check this register first and skip anything under an active hold, logging that it was skipped and why, still with no personal data in the log itself, the same as governance.erasure_log.

A hold does not cancel an erasure right permanently, it only pauses the specific action until the hold is reviewed and lifted.

## 4. Roles, RACI

| Activity | DPO | Data Engineering | Business or Data Owner | Legal counsel |
|---|---|---|---|---|
| Define retention periods | R | C | C | A |
| Approve the policy | A | C | I | C |
| Run the purge or anonymisation job | I | R | I | I |
| Check or audit that the policy is applied | A | C | I | I |
| Place or lift a legal hold | A | I | I | R |

R is responsible, does the work. A is accountable, signs off. C is consulted. I is informed.

## 5. Evidence

Every automated purge, anonymisation or erasure run writes one row per action to governance.erasure_log, the table name, the action taken, the row count, the timestamp, the executing role. This is the same pattern used for the manual DSAR in Ex 4, just triggered on a schedule instead of by a customer request. The log never stores the data subject's name, email or customer_id, only the request or job id, so it can be kept indefinitely as proof the policy was applied, without becoming a new store of personal data itself. Legal holds are evidenced the same way, in governance.legal_hold.
