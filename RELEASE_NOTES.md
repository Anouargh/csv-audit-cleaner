# v0.3.0-beta · Release notes

Review gross remittances by order or compare net courier settlements by batch in a local browser. The interface accepts CSV and selected worksheets from plain XLSX files, shows provisional results and exports reports with source references.

- Compare one month of canonical orders, collections, eligible fees, courier-paid refunds and payouts. Outstanding balances and overpayments stay separate by batch.
- Select visible worksheets explicitly. Changing sheets clears previous results and confirmations. Excel requires optional openpyxl 3.1.5.
- CSV reports record ignored trailing empty rows. Gross audit directories request owner-only permissions on POSIX.

[Try the synthetic example](README.md). Evidence is limited to synthetic records. The tool cannot verify bank receipts or the completeness of supplied ledgers.
