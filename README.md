# CSV Audit Cleaner · Review net courier settlements locally with CSV or XLSX

**v0.3.0-beta** · Python 3.10+ · [Release notes](RELEASE_NOTES.md) · [MIT license](LICENSE)

Open the local browser interface to see which cash-on-delivery payments are outstanding. Compare reported payouts with collections after eligible fees and courier-paid refunds, or review gross remittances by order. Trace exceptions back to the source records.

**Try a net example** uses synthetic data. The courier collected MAD 300. After MAD 30 in fees and MAD 40 in refunds, MAD 230 was expected. The reported payment was MAD 200, leaving **MAD 30 outstanding**.

![Local settlement review for synthetic batch B01 showing MAD 230 expected, 200 paid and 30 outstanding, with report downloads and source references.](docs/assets/net-review.png)

Net review requires [canonical orders, lines and payouts](references/settlement-contract.md) for **one month** and one two-decimal currency. CSV uses the Python standard library. Limited, values-only XLSX support requires optional openpyxl 3.1.5. The tool runs offline and cannot verify bank receipts. Testing has used synthetic records only.

## Quick start · Français · العربية

**English** — From the project folder run `python3 scripts/local_ui.py` (Windows: `py -3 scripts/local_ui.py`). Open the full printed address on the same computer and choose **Try a net example**. The synthetic example shows MAD 30 outstanding. Use one two-decimal currency per run. Keep files and the address private. Stop with Ctrl+C.

**Français** — Dans le dossier du projet, lancez `python3 scripts/local_ui.py` (Windows : `py -3 scripts/local_ui.py`). Ouvrez l’adresse complète sur le même ordinateur et cliquez sur **Try a net example**. Dans cet exemple fictif, il reste 30 MAD à recevoir. Utilisez une seule devise à deux décimales par analyse. Gardez les fichiers et l’adresse confidentiels. Pour arrêter, appuyez sur Ctrl+C.

**العربية** — من مجلد المشروع، شغّل `python3 scripts/local_ui.py` أو `py -3 scripts/local_ui.py` على ويندوز. افتح العنوان الكامل على الجهاز نفسه واختر **Try a net example**. في هذا المثال الافتراضي، يتبقى تحصيل 30 درهما مغربيا. استخدم عملة واحدة بمنزلتين عشريتين لكل عملية مراجعة. حافظ على خصوصية الملفات والعنوان. للإيقاف اضغط Ctrl+C.

## Choosing a currency

The examples use MAD. For a store collecting EUR, use EUR in every amount record and in the currency declaration. For a USD store, run a separate USD review. Each run requires one currency with two fractional digits. The tool checks matching three-letter codes but cannot verify currency conventions or convert amounts. Do not relabel amounts to change currencies.

## Open the local interface

From the extracted project folder, open a terminal. Run **`py -3 scripts/local_ui.py`** on Windows or **`python3 scripts/local_ui.py`** on macOS or Linux. Use Python 3.10 or later. Copy the **entire** printed address, including the part after `#`, into a browser on that same computer. Keep the terminal open. Refreshing clears access, so reopen the printed address if needed.

1. Choose **Try a net example** to see MAD 230 expected, 200 paid and 30 outstanding. The example replaces current selections.
2. For your own files, choose gross canonical, gross with mapping JSON, or net settlement. Use the [gross headers](references/input-contract.md) or [net templates](references/settlement-contract.md). Only the mapped option accepts custom CSV/TSV layouts. It produces a preview and, on success, canonical copies to review before a separate gross audit.
3. Select each file and, for Excel, its visible worksheet. Changing the worksheet clears prior results and requires fresh confirmations. Confirm the currency and payment basis. For net, confirm the month, eligible deductions and whether **all** orders, fees, refunds, collections and payouts are covered. Never confirm unknown terms.
4. Run the review. Complete describes the input contract, even when money remains outstanding. For provisional results inspect the full JSON before relying on any totals. Fatal means no report. Download reports and `sources.json` before changing inputs. Open CSV identifiers as text.
5. Close the tab and press Ctrl+C in the terminal. Keep the session link and downloads private. Use a trusted computer and a private download folder. Never expose the loopback port, share the link, or upload records to a remote preview.

The UI listens only on 127.0.0.1. It accepts 2 MiB per file, 64 KiB mapping JSON and 9 MiB per encoded request. It runs the same scripts in a temporary directory and removes temporary files after each normal request. Reports up to 16 MiB stay in the browser until downloaded or cleared. No telemetry or external assets. Local browser history, extensions, backups and downloaded files remain your responsibility.

### Optional Excel input

CSV needs no package installation. For Excel, the tested reader is **openpyxl 3.1.5**. Only if you choose to install it, use a virtual environment and the official Python Package Index via `python3 -m pip install --index-url https://pypi.org/simple openpyxl==3.1.5` (Windows uses `py -3` in place of `python3`). Installation requires internet. Running the tool does not.

Use a plain, values-only `.xlsx` with the canonical header in row 1, consecutive visible rows, visible required columns and no extra columns. Store IDs, periods and labels as text. Numeric IDs may have lost zeros and are rejected. Use plain dot-decimal amounts with at most two decimals. The importer reads stored numeric tokens, so it cannot recover information already rounded by Excel. Use trusted files only.

The restricted reader rejects macros, formulas even with cached results, links, merged cells and unsupported workbook parts anywhere in the file. Workbook limits include 64 ZIP parts, 8 MiB expanded, 26 columns and 5,000 data rows per sheet. Selected cells must be nonempty, single-line and at most 1,024 characters. Converted CSV must fit 2 MiB. For unsupported layouts export a reviewed CSV. The source download separates workbook SHA-256 and worksheet from converted CSV SHA-256. CSV line N corresponds to worksheet row N, including the header.

## Try three synthetic orders

The gross audit reconciles **gross COD principal** — the amount collected for each order before courier fees. It preserves leading zeros, counts equivalent duplicates once and quarantines conflicting IDs. Exact integer arithmetic keeps overpayments separate from amounts owed on other orders.

![Orders and courier CSVs pass through explicit mapping when needed, then an exact audit produces a ledger and JSON report.](docs/assets/workflow.svg)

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

## Compare net courier settlements separately

Use this opt-in command only after confirming the [settlement contract](references/settlement-contract.md). It reads three canonical CSVs directly. Keep payouts out of the gross audit and mapper. Run from the repository root with a fresh output directory.

```sh
python scripts/settle_cod.py --orders fixtures/settlement/orders.csv --lines fixtures/settlement/lines.csv --payouts fixtures/settlement/payouts.csv --period 2026-01 --currency MAD --basis gross-to-net --deductions eligible-fees-and-courier-refunds --coverage complete --out-dir local-reports/settlement
```

Create the private `local-reports` parent first as shown above. In `settlement.json`, batch B01 shows MAD 300 delivered and collected, minus 30 eligible fees and 40 refunded by the courier. Expected net is **MAD 230**, reported paid is **MAD 200**, and **MAD 30 remains outstanding**. Refused face value of MAD 150 stays separate.

Use `--coverage incomplete` if any order, fee, refund, collection or payout evidence may be missing. This stops comparisons and produces a provisional report. Keep the JSON private. It contains identifiers and amounts.

## Use as an agent skill

In a compatible local agent, point to [SKILL.md](SKILL.md) and ask:

> Use csv-audit-cleaner on fixtures/orders.csv and fixtures/remittances.csv. Audit gross COD principal in MAD locally in a fresh private directory. Explain outstanding orders and flag provisional results.

## Limits and privacy

One two-decimal currency per run. The command-line engines read CSV, up to 20 MiB and 100,000 rows per source or staged file, processed in memory. The gross audit excludes net payouts, fees and refunds. Neither workflow handles FX, profit calculations or bank verification. This project has been tested with synthetic data only.

Keep originals, mappings, reports and logs private. IDs and amounts remain visible. Never send sensitive data to an agent or service without authorization.

## Reading the evidence

The gross report’s `version` value `0.1` identifies the report schema independently of software releases. The [demo outputs](demo-output/README.md) are historical. To reproduce current results, run the examples above in a fresh folder.

Only completely empty physical CSV records at the end of a file are ignored. Each affected input reports `ignored_trailing_empty_rows` alongside `input_rows` (processed records). Look under `sources` for mapped files and `inputs` for direct audits and settlements. An absent count means zero. The original hash includes all bytes. Ignored records still count toward the row limit. An ordinary final newline terminates the last record. Interior blank records, whitespace, quoted empty fields and delimiter-only records still trigger review. Invalid quoting can stop parsing entirely.

Use a new private output directory for every command. On POSIX the tools request owner-only directory permissions (0700). On Windows verify the folder’s access controls yourself. Git ignore rules cannot protect files from local readers.

## Support

Run `python -m unittest discover -s tests -v` to check your setup. The [saved demo test log](demo-output/TEST_RESULTS.txt) records the historical v0.1 baseline only. Use this repository’s Issues tab for bugs or questions. Include your Python version, expected result and a minimal synthetic example. Never attach real exports or reports.

If this tool genuinely helps your work, consider starring the repository.
