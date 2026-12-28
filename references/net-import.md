# Import custom courier CSVs

This development feature accepts three distinct, nonempty exports and an explicit mapping. Build it in the browser or use a [JSON mapping](../fixtures/net-import/mapping.json). It converts to the existing [settlement contract](settlement-contract.md) without changing its arithmetic. Use a trusted local folder. The example is synthetic. **All named provider templates are UNVERIFIED.**

## Visual walkthrough without JSON

Open the [local interface](../README.md#open-the-local-interface) and select **Net · map CSV columns visually**. Choose orders.csv, either lines.csv or [wide.csv](../fixtures/net-import/wide.csv), and payouts.csv from fixtures/net-import. Use the three tabs to map the files.

1. Select UTF-8 / BOM and no grouping for these samples. Orders use semicolons and decimal commas. Detail and payouts use commas and decimal dots. For detail select one row per movement (lines.csv) or shipment (wide.csv).
2. Choose **Read column names** for each file. Assign every source column once. Only ignore unrelated data. Never ignore money, adjustments or states to make a file pass.
3. Choose **Read selected labels** after checking your status and movement selections. This displays distinct values from those columns locally. Choose each label’s documented meaning. The editor takes no default decisions.

| Source | Example choices |
| --- | --- |
| All | Store ref → Order ID where present, CCY → Currency, Month → Month, Run → Batch ID where present |
| Orders | Fulfilment → Status (Handed over → Delivered, Declined → Refused), Value → Amount, Note → Ignore |
| Both detail layouts | Posted → Status (Y → Posted movement), Waybill → Ignore because these samples already have stable event and order keys |
| Movement detail | Movement → Event ID, Value → Amount, Entry → Movement type (Cash → Gross collection, Service → Eligible fee, Customer return paid by courier → Courier-paid refund) |
| Shipment detail | Shipment entry → Event ID, Gross → Gross collection, Fee → Eligible fee, Refund → Courier-paid refund |
| Payouts | Transfer reference → Payment ID, State → Status (Sent → Executed payment), Net sent → Amount |

For this synthetic example confirm MAD, January 2026, complete coverage, gross collections, net payouts and eligible deductions. Preview and review the full import.json. Choose **Confirm import and compare payouts**. Expect MAD 30 outstanding. Changing files, assignments or settings invalidates the previous result. Changing conventions requires rereading headers.

**Privacy.** Keep the editor screen private. The editor accepts 5–80 distinct headers up to 100 characters, and at most 32 distinct labels of up to 80 characters per selected category. No raw source rows are displayed. Selecting the wrong category column can expose its labels on screen. Only choose **Save private mapping JSON** if you intend to store headers (including ignored ones) and category labels. To reuse the file select **Net · custom CSV with mapping JSON**. Recheck the meanings on every new export.

## Shipment layout

The lines specification replaces the top-level kind dictionary within lines with `"layout": "wide"`. Within columns replace kind and amount with `collection`, `eligible_fee` and `courier_paid_refund`. Each source row requires a unique stable shipment event ID of at most 126 canonical characters, batch and order IDs, posted state, currency, month, positive gross collection and both deduction amounts. Each absent deduction must be an explicit numeric zero. Blank fields, inferred amounts and aggregate-only evidence are unsupported.

The importer prefixes the original event ID with `C:`, `F:` or `R:` for collection, fee and refund. It checks uniqueness before writing each event. Only positive amounts generate lines. In import.json the original ID, source end line, explicit zeros and generated events with canonical line numbers stay together. The same one-month, full delivered collection and independent payment requirements apply.

## Saved mapping and CLI sample

In the local UI choose **Net · custom CSV with mapping JSON**. Select [orders](../fixtures/net-import/orders.csv), [lines](../fixtures/net-import/lines.csv), [payouts](../fixtures/net-import/payouts.csv) and the JSON above. Choose MAD, January 2026 and complete coverage. Confirm gross collections, net payouts and eligible deductions for this example. Preview the rows and check the full import.json before confirming. Batch B01 has MAD 300 collected, 30 fees, 40 courier-paid refunds, 230 expected, 200 recorded and 30 outstanding. Refused face is MAD 150.

For the CLI, from the repository root with fresh output paths:

```sh
python scripts/import_net.py --orders fixtures/net-import/orders.csv --lines fixtures/net-import/lines.csv --payouts fixtures/net-import/payouts.csv --config fixtures/net-import/mapping.json --period 2026-01 --currency MAD --basis gross-to-net --deductions eligible-fees-and-courier-refunds --coverage complete --out-dir local-reports/import-preview
```

Create the private parent first if absent. Review the original exports, mapping and import.json. Check all column positions (one-based), ignored fields, event IDs, amounts, normalized states and links. After review repeat the same command, replacing the output path with `local-reports/import-confirmed` and adding `--confirm` followed by the printed 64-character digest. The digest binds the original file bytes, config, declarations and staged evidence. It detects changes between steps and does not authenticate a reviewer.

- Exit 0 at preview means ready for review. No settlement or CSVs are exported. The engine runs canonical validation privately.
- Mapping exceptions block the **entire** import (exit 2). Read exceptions.txt and locate affected source rows in import.json. Resolve issues in a separate reviewed copy or request better evidence. Never delete a repeated payment solely to make the import pass.
- Successful confirmation writes three canonical CSVs, import.json and settlement.json. The latter uses canonical line numbers. Match these to `canonical_line` and original physical `source_end_line` per file. Original SHA-256 and staged CSV hashes are distinct. An overpayment on a valid mapping still produces a provisional settlement (exit 2).
- CLI usage errors also exit 2. Fatal I/O errors exit 1. Keep IDs, reports, config and originals private. Import spreadsheet IDs as text.

## Adapt the example

1. Map each canonical key to a distinct exact source header. List every unused header explicitly in `ignore`. Never ignore a possible deduction, adjustment, state or independent payment fact. Only the operator can verify meaning. Extra, missing or repeated headers block the import. No raw rows or ignored cells are copied into reports.
2. Provide a month (YYYY-MM) and matching currency on **every** row. Map order states explicitly to delivered, refused, cancelled or pending. Use the original stable order key on each line. If the detail has only waybills, obtain a verified crosswalk first. No automatic aliases or allocation from batch totals.
3. For the movement layout supply one positive posted movement per line with a stable event ID, batch ID and order ID. Map line states to `posted` and kinds to `collection`, `eligible_fee` or `courier_paid_refund` only where documented. No tariffs, inferred deductions, merchant-paid refunds, partial collections or unsupported deductions. Explicit complete coverage asserts all charges and refunds are present.
4. Supply a separate statement with actual positive payments. Map only executed transfer states to `paid`. Distinct partial payments need distinct payout IDs. Never derive paid amounts from expected net, shipment status or a batch total without payout evidence. Do not use the importer for a header-only payout ledger. Use the canonical contract if a genuinely empty ledger is verified. No bank validation.
5. The movement layout preserves original IDs. The shipment layout uses the prefixes documented above. Every repeated ID within a file blocks the import, including exact repeats. Resolve the evidence before retrying. One order can have multiple distinct movements within one batch.
6. Per file select `utf-8-sig` (UTF-8 with or without BOM), `cp1252` or `cp1256`, a comma, semicolon or tab delimiter, and a dot or comma decimal. Use `none` for grouping or select the other separator. Grouped numbers require strict three-digit groups and exactly two decimal digits, such as `1.234,56`. A lone `1.234` is rejected. Ungrouped amounts allow up to two decimal digits. Use ASCII digits in major units. No trimming, guessing or FX.
7. Limits are 10,000 data records per file, 20 MiB per CLI CSV, 64 KiB UTF-8 JSON and the smaller [UI limits](../README.md#open-the-local-interface). Custom mapping is CSV/TSV only.

## Workflow evidence

The synthetic headers were designed for this project. The supplied public documentation describes workflow concepts, without establishing a complete verified export schema.

- [Amazon Shipping India](https://shipping.amazon.in/blog/cod-reconciliation-for-online-sellers) discusses matching waybills, batches and fees across separate evidence sources.
- [Delhivery](https://help.delhivery.com/docs/cod-remittance) describes remittance references, dates, bank references, statuses and underlying shipments.
- [Ninja Van Singapore](https://www.ninjavan.co/en-sg/dashboard-guide/features/how-do-i-generate-reports) describes COD and fee reporting.
- [Velocity](https://www.velocity.in/shipping-faq/reports/) describes CSV exports with order, waybill, state and fee information.

A provider-specific mapping needs an official schema or sample, or an authorized anonymized export, plus independent verification. No merchant data is required for this example.
