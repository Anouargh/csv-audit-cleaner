# Canonical gross CSV contract · report schema 0.1

These rules apply directly to `audit_cod.py`. For noncanonical CSV, first use the [explicit mapping dry run](../README.md#cod-001-synthetic-mapping-dry-run). It accepts configured headers, status labels, comma/semicolon/tab delimiters and dot/comma decimals. Only a successful complete preview produces canonical copies for this contract.

UTF-8 CSV (optional UTF-8 BOM), comma separated, exact headers in the order shown. One export window and one explicitly selected three-letter currency with two fractional decimal digits. ISO currency name is user-provided, not a validated FX lookup. No locale-dependent numbers, thousands separators, FX, refunds, reversals, negative values, bank transfers, fee deductions, taxes, or mixed currency. Gross COD principal already attributed to each order is required; net courier payout is not equivalent.

Orders:
```csv
order_id,status,amount,currency
0001,delivered,200.00,MAD
```

Remittances:
```csv
event_id,order_id,amount,currency
PAY001,0001,200.00,MAD
```

IDs are case-sensitive ASCII strings, 1–128 characters, beginning with a letter or digit, then letters, digits, underscores, periods, colons, or hyphens. This narrow grammar prevents spreadsheet formulas and preserves leading zeros. IDs outside it require an explicitly reviewed mapping; do not trim or transform them automatically. Amount grammar: nonnegative ordinary decimal with 1–12 integer digits and zero to two fractional digits; zero is allowed. Status exactly delivered, refused, cancelled or pending. Empty files with only headers are valid; missing headers, invalid UTF-8 or malformed quoting are fatal.

Repeated identical valid payload for the same unique ID is retained once with a duplicate flag. Any conflicting payload, invalid row sharing a valid ID, unknown order, non-delivered linked payment, or overpayment is a review exception. Conflicting IDs are excluded; amounts from excluded records are not silently treated as zero. The ledger is a valid-record subset and is explicitly provisional if any exception other than an exact duplicate exists. Physical CSV end-line numbers are recorded, including quoted multiline rows.

Outputs: audit.json with input SHA-256, row counts, accepted ID source line references and normalized amounts, exceptions, aggregate decimal strings; ledger.csv with one row per accepted order and explicitly separate per-order outstanding/overpayment plus a report-status column so provisional totals cannot be mistaken for final output. No customer names, addresses, emails, or secrets are required. Treat outputs as private. Import ID columns as text in spreadsheets. CSV does not preserve typed columns when a spreadsheet opens it automatically.

## Acceptance and limitations
- Original hashes must remain unchanged; outputs must use a new directory.
- Exact duplicates must not inflate totals; conflicts must be quarantined.
- Order 0001 delivered for 200 with 200 remitted, 0002 delivered for 300 with nothing remitted, 0003 refused for 150: delivered 500, remitted 200, outstanding 300, face refused 150 (not loss).
- Partial/overpayments must be per-order. Orphans and non-delivered remittances must be flagged.
- Gross principal logic only. No validation against a bank, courier, real merchant data, tax rules or profit calculation. No XLSX support in this MVP.
- This script reads in memory and limits input files to 20 MiB each and 100,000 rows each; larger exports need a separately tested streaming implementation.


The gross JSON version identifies the schema independently of the application release. All CSV readers preserve raw hashes and physical line references. They omit only trailing zero-field records from processed row counts and report a positive count as `ignored_trailing_empty_rows` on the affected source. This does not apply inside quoted fields. Interior blanks, whitespace and quoted empty values remain subject to validation.
