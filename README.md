# CSV Audit Cleaner · v0.2.0-beta

**Which cash-on-delivery orders still have money outstanding?** Match order and courier CSVs locally, then trace each discrepancy back to the source rows.

Python 3.10+ · Standard library only · No network required · [MIT license](LICENSE)

The tool reconciles **gross COD principal** — the amount collected for each order before courier fees. It preserves leading zeros, counts equivalent duplicates once and quarantines conflicting IDs. Exact integer arithmetic keeps overpayments separate from amounts owed on other orders.

![Orders and courier CSVs pass through explicit mapping when needed, then an exact audit produces a ledger and JSON report.](docs/assets/workflow.svg)

## Try three synthetic orders

From the repository root, use fresh output paths for each run.

```sh
mkdir -m 700 local-reports
python scripts/audit_cod.py --orders fixtures/orders.csv --remittances fixtures/remittances.csv --currency MAD --out-dir local-reports/sample
```

Open `local-reports/sample/ledger.csv` for per-order balances and `audit.json` for totals, exceptions, source hashes and line references. Import IDs as text in spreadsheets.

![Of MAD 500 delivered, PAY001 covers MAD 200 for order 0001. Order 0002 has MAD 300 outstanding. Refused order 0003 has a face value of MAD 150.](docs/assets/example.svg)

The sample reports **MAD 500.00 delivered, 200.00 remitted and 300.00 outstanding**. The refused order’s MAD 150.00 face value measures neither cost nor financial loss. A complete audit can still show unpaid orders.

## COD-001 synthetic mapping dry run

For different headers or decimal conventions, start with the [mapping example](fixtures/mapping.json). Confirm exact column names, status meanings, currency, major units and gross basis. Choose comma, semicolon or tab per file and a decimal dot or comma. UTF-8 BOM is supported. The mapper cannot detect a plausible but incorrect declaration.

```sh
python scripts/map_cod.py --config fixtures/mapping.json --orders fixtures/export-orders.csv --remittances fixtures/export-payments.tsv --out-dir local-reports/map
```

Review `preview.json`. **Only after exit 0** and confirmation of the mapping, audit the canonical copies.

```sh
python scripts/audit_cod.py --orders local-reports/map/orders.csv --remittances local-reports/map/remittances.csv --currency MAD --out-dir local-reports/audit
```

This separate French and Spanish example settles order 0001 for MAD 200.10 with event 001, leaving MAD 0.00 outstanding and MAD 150.00 refused face value.

| Exit | Action |
| --- | --- |
| 0 | Review the complete result within the [input contract](references/input-contract.md). |
| 2 | Stop. Provisional totals cover a subset. Resolve exceptions before continuing. The mapper withholds canonical CSVs. CLI usage errors also return 2 without a report. |
| 1 | Check input or I/O errors and discard partial output. |

Match `preview_audit.issues` lines to `sources` records by `preview_line`. Use `source_end_line` and the original file’s SHA-256 to locate rejected rows. Preview audit hashes cover staged CSVs. The preview omits raw rows and unmapped columns.

## Use as an agent skill

In a compatible local agent, point to [SKILL.md](SKILL.md) and ask:

> Use csv-audit-cleaner on fixtures/orders.csv and fixtures/remittances.csv. Audit gross COD principal in MAD locally in a fresh private directory. Explain outstanding orders and flag provisional results.

## Limits and privacy

One two-decimal currency per run. CSV only, up to 20 MiB and 100,000 rows per source or staged file, processed in memory. No net payouts, fees, refunds, FX, XLSX, profit calculations or bank verification. This beta has been tested with synthetic data only.

Keep originals, mappings, reports and logs private. IDs and amounts remain visible. Never send sensitive data to an agent or service without authorization.

## Support

Run `python -m unittest discover -s tests -v` to check your setup. Use this repository’s Issues tab for bugs or questions. Include your Python version, expected result and a minimal synthetic example. Never attach real exports or reports.

If this tool genuinely helps your work, consider starring the repository.
