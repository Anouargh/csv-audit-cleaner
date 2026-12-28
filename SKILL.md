---
name: csv-audit-cleaner
description: Review cash-on-delivery orders against gross courier remittances or compare net settlements by batch. Use canonical CSV, explicit gross or net CSV mapping or the local browser interface for CSV and plain XLSX. Check one courier CSV for missing evidence or a narrowly supported text PDF invoice for printed arithmetic. Preserve source references and flag discrepancies; never infer an independent bank payout.
---

# CSV Audit Cleaner — COD

Choose the workflow from the evidence. Confirm gross versus net before processing. Require one two-decimal currency per run, such as EUR, USD or MAD. Keep the original amounts and currency codes. Never infer the currency from a country, language or sample. This tool does not perform FX conversion or certify accounts.

## Local browser option

For interactive CSV or plain XLSX review, follow the [local interface guide](README.md#open-the-local-interface). Start `scripts/local_ui.py` with Python on the user's trusted computer only. Never forward the port or share the session URL. CSV works without optional packages. Excel requires openpyxl 3.1.5, a visible worksheet explicitly selected for each input, canonical headers and text IDs. Do not install dependencies without approval. Custom gross and net mapping is text-only. Keep the actual reports and sources.json together privately. Match worksheet rows to CSV lines and distinguish original and converted hashes. Stop on fatal errors and resolve provisional exceptions. Close the tab and stop the server after review.

## One text PDF invoice

Follow the [invoice contract](references/invoice.md) in **Check a PDF invoice** or run `scripts/invoice.py`. Select the fixed six-column positioned table only for matching coordinates, or the explicit English or French pipe layout. Never infer columns from customer text. Require exact page structure, labels, month, currency, decimal and confirmation of full deliveries with delivery fees only. Stop on incomplete evidence or unexplained differences. A match checks document arithmetic only. Never create independent records from this source. Request original orders, adjustments and independent payout evidence. Do not expose personal fields or install the optional parser without approval.

## One courier CSV

Use the [readiness check](references/readiness.md) before mapping when only one source is available. Ask for the encoding and delimiter. Review flags by original physical line and explain which additional ledgers the merchant needs. Never treat matching headers as provider validation, allocate a cycle summary or count an allocated receipt as proof of payment. Do not upload data or infer missing facts.

## Custom net CSV import

For custom net reports use [the import guide](references/net-import.md) with `scripts/import_net.py` or the net mapping UI. Offer the visual mapping wizard for users without JSON. Require explicit column assignments, ignored fields, conventions and label meanings. In shipment layout require explicit zeros for absent deductions. Warn that saving mappings includes source headers and labels. Require distinct orders, posted transaction detail and executed payout evidence. Confirm the mapping, ignored columns, month, currency, deductions and full coverage. Stop on ambiguity or incomplete evidence. Review import.json with the user before confirming the exact digest. A clean preview alone does not authorize a settlement conclusion. Keep exceptions.txt private. Named provider templates are unverified.

## Net settlement only

When the user explicitly requests net comparison, follow the [settlement contract](references/settlement-contract.md) and the [settlement command](README.md#compare-net-courier-settlements-separately). Use `scripts/settle_cod.py` with canonical orders, lines and payouts in a fresh private location. Never feed net payments to the gross workflow. Confirm month, coverage of all ledgers, currency, gross collections, eligible fees and courier-paid refunds. Stop if meanings are unresolved. Use incomplete coverage for missing evidence. Keep records and reports local and private.

Read `settlement.json`. Explain expected net, reported paid, outstanding and overpayments by batch separately. Do not claim bank verification. Exit 0 is complete within the declarations. On 2 stop for provisional issues or CLI usage errors. On 1 discard partial output and resolve the failure. Do not send payment instructions.

## Gross COD only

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
