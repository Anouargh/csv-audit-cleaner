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
