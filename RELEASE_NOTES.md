# v0.6.0-beta · Release notes

**Check a PDF invoice** locally for three narrowly defined text layouts: two explicit pipe layouts and one fixed six-column positioned table. The optional pinned pypdf parser checks printed gross, delivery fees and expected net using exact minor units. It supports repeated headings and footers across pages and gives scoped page/line findings; incomplete inputs suppress amounts.

- [Try the synthetic two-page example](references/invoice.md). EUR 256.00 collected less EUR 13.01 fees leaves EUR 242.99 expected. A match checks document arithmetic only.
- No OCR, general PDF table recognition, unsupported adjustments, or independent payout verification. No actual merchant records are included. Carrier compatibility remains **UNVERIFIED**.
- 140 independent synthetic tests passed; source documents remain private and local.

# v0.5.0-beta · Release notes

**Check one CSV** in the local browser or run `scripts/readiness.py` to see what evidence is still needed. The downloadable checklist includes a file hash, structural findings and flagged physical lines. It omits raw headers and cell values. A single file never produces a settlement.

- [Try the synthetic waybill example](references/readiness.md). Keep delivery and payment states separate, and request itemized deductions and an independent payout statement.
- The original public ALMA educational worksheet was checked privately and is excluded from the package. Its allocated receipt does not prove bank payment.
- A separate three-ledger simulation shows PKR 3,600 expected and 3,450 reported, leaving 150 unexplained. No adjustment is assumed.

Actual merchant formats and carrier compatibility remain **UNVERIFIED**. No bank receipt was verified.

# v0.4.0-beta · Release notes

Map three CSV exports in a local browser without writing JSON. Choose the order, courier detail and payout columns, define statuses and transaction types, then review the normalized records before exporting. Save a private mapping to reuse with the existing JSON workflow.

- Choose one movement per row or one shipment per row with explicit collection, eligible fee and courier-paid refund amounts.
- Missing evidence, unknown labels and repeated references block the import. Resolve exceptions before confirming.
- Keep the mapping private. It contains source headers and category labels.

[Try the synthetic walkthrough](references/net-import.md). One month and one two-decimal currency per review. Custom mapping accepts CSV or TSV. Excel requires canonical inputs. Carrier compatibility remains unverified and the tool cannot confirm bank receipt.

# v0.3.0-beta · Release notes

Review gross remittances by order or compare net courier settlements by batch in a local browser. The interface accepts CSV and selected worksheets from plain XLSX files, shows provisional results and exports reports with source references.

- Compare one month of canonical orders, collections, eligible fees, courier-paid refunds and payouts. Outstanding balances and overpayments stay separate by batch.
- Select visible worksheets explicitly. Changing sheets clears previous results and confirmations. Excel requires optional openpyxl 3.1.5.
- CSV reports record ignored trailing empty rows. Gross audit directories request owner-only permissions on POSIX.

[Try the synthetic example](README.md). Evidence is limited to synthetic records. The tool cannot verify bank receipts or the completeness of supplied ledgers.
