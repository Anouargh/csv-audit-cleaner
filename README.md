# CSV Audit Cleaner — COD

Private development baseline v0.1. A reusable, local-first AI agent skill for deterministic cash-on-delivery order and courier remittance reconciliation. No API, external dependencies or paid services required.

Start with [SKILL.md](SKILL.md) and [the input contract](references/input-contract.md). Python 3.10+.

```sh
python -m unittest discover -s tests -v
python scripts/audit_cod.py --orders fixtures/orders.csv --remittances fixtures/remittances.csv --currency MAD --out-dir my-new-report
```

The sample is synthetic: delivered principal MAD 500, remitted MAD 200, outstanding MAD 300 and refused face value MAD 150 (not a loss). See `demo-output/` for the sample outputs. Exit 0 is complete within the contract, 2 provisional and 1 fatal.

This is not production-ready accounting software. The audit requires strict canonical CSV. The optional mapper accepts explicitly configured CSV layouts. Both paths require gross COD principal and exclude XLSX, net payouts, taxes, profits and bank reconciliation.

The next scoped development task is in [PROJECT_STATUS.md](PROJECT_STATUS.md). No public release or license has been approved.

## COD-001 synthetic mapping dry run

From a fresh checkout, run these commands once with Python 3.10+ and new output paths.

```sh
mkdir -m 700 local-reports
python scripts/map_cod.py --config fixtures/mapping.json --orders fixtures/export-orders.csv --remittances fixtures/export-payments.tsv --out-dir local-reports/map
python scripts/audit_cod.py --orders local-reports/map/orders.csv --remittances local-reports/map/remittances.csv --currency MAD --out-dir local-reports/audit
```

Expect both commands to print `complete_within_contract`. Order 0001 settles with event 001 for MAD 200.10. Order 0002 has refused face value MAD 150.00.

Copy [the JSON example](fixtures/mapping.json) for other synthetic layouts. Confirm both exports use major units and gross COD principal before declaring the basis. Specify one currency and map its column in both files. Map every canonical field to a distinct exact header. Additional named columns are ignored. Headers must be unique, printable and free of surrounding whitespace. Set each delimiter to `,`, `;` or `\t`, and decimal to `.` or `,`. Quote decimal commas in comma CSV. UTF-8 BOM is optional. No grouping, rounding or automatic status translation occurs. List exact source states and their [canonical meanings](references/input-contract.md). A wrong but plausible declaration cannot be detected.

Review `preview.json` first. It binds source and config bytes by SHA-256. Match preview audit lines to each source's `records[].preview_line` and physical `source_end_line`. Preview hashes cover staged canonical bytes. Invalid values use empty placeholders internally so conflicting IDs stay quarantined. Accepted counts include equivalent duplicate rows and structurally valid unmatched payments. The audit counts unique IDs separately. The preview omits unmapped headers and cells and stores no raw rows. Find rejected records in the original using the source hash and physical end line. Match preview lines to `preview_audit.issues` for reasons and quarantined IDs. Keep all files private because the mapping, IDs, states and amounts remain visible.

Exit 0 also writes canonical copies for the second command. Exit 2 with a provisional preview withholds both CSVs until exceptions are resolved. Fatal mapping, parsing or I/O errors exit 1. CLI usage errors exit 2 without a preview. Discard partial output after failure. Source and staged files each inherit the audit size and row limits. Processing is in memory and uses Python's strict CSV reader.
