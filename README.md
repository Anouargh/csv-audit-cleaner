# CSV Audit Cleaner · Check invoices and courier settlement evidence

**v0.6.0-beta** · Python 3.10+ · [Release notes](RELEASE_NOTES.md) · [MIT license](LICENSE)

Have a courier export but no payout statement? **Check one CSV** gives you a local checklist of records to request and source lines to inspect. It never calculates a settlement from one file or confirms a bank payment.

## Check a PDF invoice · experimental

**English** — In the local interface choose **Check a PDF invoice**. Follow the [installation and synthetic walkthrough](references/invoice.md) for optional pypdf 6.21.4. Try the [two-page invoice](fixtures/invoice/table.pdf) with **Positioned table**, Dot, EUR and July 2031. One fixed six-column format and two pipe layouts are supported. A match checks printed arithmetic only. Request independent orders, adjustments and payouts.

**Français** — Choisissez **Check a PDF invoice** et suivez [l’exemple fictif](references/invoice.md). Pour le tableau à six colonnes, choisissez **Positioned table**, Dot, EUR et juillet 2031. Deux formats avec séparateurs sont aussi disponibles. Vérifiez les montants imprimés puis demandez les commandes, ajustements et preuves de versement. Aucun scan ni paiement vérifié.

**العربية** — اختر **Check a PDF invoice** واتبع [المثال الافتراضي](references/invoice.md). لجدول المثال ذي الأعمدة الستة اختر **Positioned table** ثم Dot وEUR ويوليو 2031. يتوفر أيضًا تنسيقان بفواصل نصية. لا يدعم الفحص الصور الممسوحة. تطابق الحسابات لا يثبت الدفع. اطلب سجلات الطلبات والتسويات وإثبات التحويل بشكل مستقل.

![Synthetic invoice check showing matching arithmetic and clearly unverified payment.](docs/assets/pdf-invoice.png)

## Quick start

1. From the extracted folder, run `py -3 scripts/local_ui.py` on Windows or `python3 scripts/local_ui.py` on macOS or Linux. Open the full address on the same computer. Keep it private.
2. Select **Check one CSV · what else do I need?** Try [waybills.csv](fixtures/readiness/waybills.csv), a synthetic example. Choose **UTF-8 / BOM** and **Comma**, then **Check evidence**.
3. Select **Download checklist** to save the [evidence checklist](references/readiness.md). For this example, request a store order ledger, itemized fees and refunds, and an independent payout statement. Stop the local server with Ctrl+C when finished.

**Français** — Lancez la commande ci-dessus et ouvrez l’adresse locale. Choisissez **Check one CSV**, sélectionnez le fichier fictif `waybills.csv`, puis **UTF-8 / BOM**, **Comma** et **Check evidence**. La liste indique les justificatifs à demander. Elle ne confirme aucun versement.

**العربية** — شغّل الأمر أعلاه وافتح العنوان المحلي. اختر **Check one CSV** وحدّد ملف المثال الافتراضي `waybills.csv`، ثم اختر **UTF-8 / BOM** و**Comma** واضغط **Check evidence**. تعرض القائمة المستندات المطلوبة ولا تؤكد وصول أي دفعة.

![Local check of two synthetic waybills. The checklist asks for separate delivery and payment evidence, itemized deductions and a settlement month.](docs/assets/check-one-csv.png)

We privately checked the original public ALMA Courier educational worksheet with fictional data. Its allocated receipt could not establish an independent payout. The worksheet is excluded from this package. **Actual merchant exports and carrier compatibility remain UNVERIFIED.**

## Compare three separate records

Once you have orders, courier detail and reported payouts, use the local interface to map and review them. No JSON editing or internet connection is required.

1. Choose **Net · map CSV columns visually**. Follow the [guided example](references/net-import.md) with [orders](fixtures/net-import/orders.csv), [movement detail](fixtures/net-import/lines.csv) or [shipment detail](fixtures/net-import/wide.csv), and [reported payouts](fixtures/net-import/payouts.csv). Choose exactly one detail file.
2. For this synthetic example, confirm January 2026, MAD and complete coverage. Review the preview before confirming. MAD 300 collected less 30 in fees and 40 in courier-paid refunds leaves 230 expected. The statement shows 200 paid, so **MAD 30 remains outstanding**. Stop the server with Ctrl+C.

**Scope.** Map one month and one two-decimal currency at a time. Long CSVs have one movement per row. Wide CSVs have one shipment per row with separate collection, fee and refund amounts, including explicit zeros for absent deductions. Both require stable IDs, full collections for delivered orders and independent payment records. Aggregate-only reports cannot establish these links. No carrier format has been verified. The comparison cannot verify bank receipts. The bundled examples use synthetic records.

![Local mapping wizard showing synthetic courier columns, explicit choices for movement type and amount, and a separate payout statement.](docs/assets/visual-mapping.png)

### Français

Lancez la commande ci-dessus, ouvrez l’adresse locale et choisissez **Net · map CSV columns visually**. Pour un seul mois et une seule devise à deux décimales, sélectionnez trois CSV distincts (commandes, détail du transporteur et relevé des versements). Associez les colonnes et les statuts, puis vérifiez l’aperçu. Utilisez une ligne par opération ou par envoi avec les montants de collecte, de frais et de remboursement séparés. Les exemples sont fictifs. Aucun format de transporteur n’est validé et l’outil ne vérifie pas les virements bancaires.

### العربية

شغّل الأمر أعلاه وافتح العنوان المحلي، ثم اختر **Net · map CSV columns visually**. حدّد ثلاثة ملفات CSV منفصلة للطلبات وتفاصيل شركة التوصيل وكشف الدفعات، لشهر واحد وبعملة واحدة ذات منزلتين عشريتين. اربط الأعمدة وحدّد معاني الحالات وراجع المعاينة قبل التأكيد. استخدم صفًا لكل حركة، أو صفًا لكل شحنة مع فصل مبالغ التحصيل والرسوم والمبالغ المستردة. الأمثلة افتراضية. لم نتحقق من توافق أي تنسيق خاص بشركة توصيل، ولا تتحقق الأداة من وصول الأموال إلى البنك.

## Choosing a currency

The examples use MAD. For a store collecting EUR, use EUR in every amount record and in the currency declaration. For a USD store, run a separate USD review. Each run requires one currency with two fractional digits. The tool checks matching three-letter codes but cannot verify currency conventions or convert amounts. Do not relabel amounts to change currencies.

## Open the local interface

From the extracted project folder, open a terminal. Run **`py -3 scripts/local_ui.py`** on Windows or **`python3 scripts/local_ui.py`** on macOS or Linux. Use Python 3.10 or later. Copy the **entire** printed address, including the part after `#`, into a browser on that same computer. Keep the terminal open. Refreshing clears access, so reopen the printed address if needed.

1. Choose **Try a net example** to see MAD 230 expected, 200 paid and 30 outstanding. The example replaces current selections.
2. For your own files, choose gross canonical, gross with mapping JSON, or net settlement. Use the [gross headers](references/input-contract.md) or [net templates](references/settlement-contract.md). For custom CSV/TSV layouts choose the matching gross or net mapping option. Select **Net · map CSV columns visually** to create a mapping without writing JSON. Gross mapping produces canonical copies for a separate gross audit. Net mapping requires preview and confirmation.
3. Select each file and, for Excel, its visible worksheet. Changing the worksheet clears prior results and requires fresh confirmations. Confirm the currency and payment basis. For net, confirm the month, eligible deductions and whether **all** orders, fees, refunds, collections and payouts are covered. Never confirm unknown terms.
4. Run the review. Complete describes the input contract, even when money remains outstanding. For provisional results inspect the full JSON before relying on any totals. Fatal means no report. Download reports and `sources.json` before changing inputs. Open CSV identifiers as text.
5. Close the tab and press Ctrl+C in the terminal. Keep the session link and downloads private. Use a trusted computer and a private download folder. Never expose the loopback port, share the link, or upload records to a remote preview.

The UI listens only on 127.0.0.1. It accepts 2 MiB per file, 64 KiB mapping JSON and 9 MiB per encoded request. It runs the same scripts in a temporary directory and removes temporary files after each normal request. Reports up to 16 MiB stay in the browser until downloaded or cleared. No telemetry or external assets. Local browser history, extensions, backups and downloaded files remain your responsibility.

### Optional Excel input

The visual mapper accepts custom delimited text only. For Excel, choose a canonical gross or net workflow.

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

## Reuse a private CSV mapping

Choose **Net · map CSV columns visually** and pick three files. Assign each column or explicitly ignore it, define the source labels, then review the preview before confirming. The [guided example](references/net-import.md) supports a row per movement or a row per shipment with separate gross, fee and refund amounts. Both require a separate payout statement.

The synthetic example yields MAD 230 expected and MAD 200 reported paid. Use **Save private mapping JSON** on the preview to reuse your choices with **Net · custom CSV with mapping JSON**. Keep that file private because it includes source headers and category labels. Incomplete evidence, unknown statuses and repeated references block export. Provider templates remain **UNVERIFIED**.

## Compare net courier settlements separately

Use this opt-in command only after confirming the [settlement contract](references/settlement-contract.md). It reads three canonical CSVs directly. Keep payouts out of the gross audit and mapper. Run from the repository root with a fresh output directory.

```sh
python scripts/settle_cod.py --orders fixtures/settlement/orders.csv --lines fixtures/settlement/lines.csv --payouts fixtures/settlement/payouts.csv --period 2026-01 --currency MAD --basis gross-to-net --deductions eligible-fees-and-courier-refunds --coverage complete --out-dir local-reports/settlement
```

Create the private `local-reports` parent first as shown above. In `settlement.json`, batch B01 shows MAD 300 delivered and collected, minus 30 eligible fees and 40 refunded by the courier. Expected net is **MAD 230**, reported paid is **MAD 200**, and **MAD 30 remains outstanding**. Refused face value of MAD 150 stays separate.

Use `--coverage incomplete` if any order, fee, refund, collection or payout evidence may be missing. This stops comparisons and produces a provisional report. Keep the JSON private. It contains identifiers and amounts.

[View the synthetic settlement screenshot](docs/assets/net-review.png).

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
