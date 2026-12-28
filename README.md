# CSV Audit Cleaner — COD

Private development baseline v0.1. A reusable, local-first AI agent skill for deterministic cash-on-delivery order and courier remittance reconciliation. No API, external dependencies or paid services required.

Start with [SKILL.md](SKILL.md) and [the input contract](references/input-contract.md). Python 3.10+.

```sh
python -m unittest discover -s tests -v
python scripts/audit_cod.py --orders fixtures/orders.csv --remittances fixtures/remittances.csv --currency MAD --out-dir my-new-report
```

The sample is synthetic: delivered principal MAD 500, remitted MAD 200, outstanding MAD 300 and refused face value MAD 150 (not a loss). See `demo-output/` for the sample outputs. Exit 0 is complete within the contract, 2 provisional and 1 fatal.

This is not production-ready accounting software. The current contract is strict CSV and gross COD principal only, not XLSX, locale normalization, net courier payouts, taxes, profits or bank reconciliation.

The next scoped development task is in [PROJECT_STATUS.md](PROJECT_STATUS.md). No public release or license has been approved.
