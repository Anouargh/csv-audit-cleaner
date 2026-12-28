---
name: csv-audit-cleaner
description: Audit and reconcile e-commerce cash-on-delivery order CSVs against courier remittance CSVs using deterministic local arithmetic, preserving source files and identifying duplicates, conflicts, missing payments, and overpayments. Use for COD data-quality and settlement review, not tax filing or general accounting certification.
---

# CSV Audit Cleaner — COD

Use this skill to produce a reproducible, inspectable reconciliation, not to guess what messy records mean. This first release supports canonical CSV inputs for orders and **gross COD principal** remittances; it is not a generic Excel cleaner, profit calculator, payment service, or accounting certification.

1. Read [input contract](references/input-contract.md). Confirm the order ID, event ID, currency, meaning of status, and whether payments are gross COD principal rather than net amounts after fees. If source headers differ, map them explicitly into separate canonical copies after agreeing on ambiguous fields. Never convert identifiers into numbers or infer a missing amount, currency, or status.
2. For sensitive records use only the user's authorized local workflow. Do not send files, rows, or even audit logs to external models/services absent authorization. Use synthetic fixtures when testing. Never overwrite inputs.
3. For noncanonical CSV, copy [the mapping example](fixtures/mapping.json) and confirm exact headers, delimiter and decimal separator per file, status translations, currency, major units and gross principal. Never guess. Stop for clarification if any setting is uncertain. Run locally in a fresh private directory, for example with the synthetic exports below.

```sh
python scripts/map_cod.py --config fixtures/mapping.json --orders fixtures/export-orders.csv --remittances fixtures/export-payments.tsv --out-dir my-new-preview
```

Keep the configuration and preview private. They can reveal identifiers and amounts. On exit 2 stop and review provisional issues in `preview.json` against original source lines, or correct CLI usage if no preview was produced. On exit 1 stop and discard partial output. Only after exit 0 and review of the complete preview, run the audit below using `my-new-preview/orders.csv` and `my-new-preview/remittances.csv` with the confirmed currency.

For already canonical files, run the audit directly in a fresh private output directory:

```sh
python scripts/audit_cod.py --orders fixtures/orders.csv --remittances fixtures/remittances.csv --currency MAD --out-dir my-new-report
```

Exit 0 means complete within this narrow input contract; 2 means a provisional report with exceptions; 1 means a fatal input/output failure. Do not relabel an incomplete report as a full reconciliation. Read `audit.json` and `ledger.csv` and explain exceptions in the user's language. In a spreadsheet import ID columns as text to preserve leading zeros.

4. Report delivered principal, linked remitted principal, outstanding amounts, overpayments and refused/cancelled/pending face amounts separately. Never subtract an overpayment from another order's outstanding balance. Do not call the face amount of a refused order a financial loss; costs and margins are not included.
5. Have the user resolve conflicts and supply missing evidence before claiming final reconciliation. Keep source hashes, canonical inputs, and output report together in an authorized private location. Do not modify external accounting systems, send payment instructions, or publish.

Run the synthetic self-check with `python -m unittest discover -s tests -v` from the skill folder. Test coverage and known limits are documented in [input contract](references/input-contract.md).
