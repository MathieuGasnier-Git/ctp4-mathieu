# CTP 4, Mathieu

Privacy and access control exercises for ShopFast.

Ex 1A: classification_matrix.csv, the 16 columns classified.
Ex 1B: presidio_scan.py scans the support tickets, support_tickets_redacted.csv is the result, precision_note.md has the numbers.
Ex 2: rbac.sql sets up the roles and views, test_access_output.txt is the test run.
Ex 3: pseudo_kanon.py does the SHA-256 vs HMAC attack and the k-anonymity part, kanon_note.md has the numbers.
Ex 4: erase_10423.sql erases customer 10423 and the duplicate account 11233, erasure_runbook_10423.md and ropa.csv go with it.
Ex 5: retention_policy.md.

Numbers: test_access.py passes 9/9. Marketing audience is 801 once null and malformed emails are excluded. SHA-256 re-identified 602 customers against the leaked list, HMAC re-identified 0. k-anonymity suppression dropped 455 rows to get k>=5. Both of Camille's accounts, 10423 and 11233, are erased, with a log that holds no personal data.

kanon_safe_export.csv is the anonymous k>=5 export from Ex 3.

Not committed: pii_findings.csv, pii_findings_tuned.csv, precision_annex_local.md, the sample review files, local run logs, .env, .venv.
