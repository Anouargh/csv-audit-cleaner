# Project status

## Baseline v0.1
Original archive CSV_Audit_Cleaner_COD_v0.1.zip SHA-256 c6a352794b3946d51d4abdf9a4d4a00b06027bdd629ca99a86f32ad95871191d.
Nine original files preserved unchanged. 14/14 synthetic unit tests rerun successfully on Python 3.12 before import into private GitHub. No real merchant validation, external model requests, security or license review, or publication.

## Next assignment — COD-001 (mapping and validation)
Goal: make the canonical CSV audit more accessible to global users without weakening deterministic reconciliation.

1. Add a local dry-run, explicitly configured column-mapping adapter for representative synthetic courier/order exports, including semicolon/tab delimiters, UTF-8 BOM, different header languages, explicit decimal conventions and leading-zero identifiers.
2. Require explicit interpretation of status, currency and gross-versus-net principal. Reject unresolved or ambiguous mapping; do not calculate net payouts or guess deductions. Keep input immutable; preserve source SHA-256, row provenance and accepted/rejected row counts.
3. Retain canonical behavior, statuses and outputs; add clear CLI/help, documented examples and synthetic tests. Check malformed files, conflicting IDs, locale ambiguity and spreadsheet-formula risks. Distinguish provisional results from complete audit.
4. Run the original 14 tests and all new tests from clean checkout plus a documented end-to-end demo. Report actual results and limitations. Deliver a feature branch and draft PR for review, not a merge.

Budget: zero paid services, no external API, no real records. Later work (not this task): net settlement/fees and refunds with separate contract; optional spreadsheet ingestion; security/license review; public release only after owner approval.

## COD-001 review evidence

Branch `development/cod-001` from local origin/main `6c82572b8686fd82563690f4c77dbf055614df1b`.
Implementation and fixtures at `e0a660531d9355dc34246ef1a01d5f57e09f17fb`. This follow-up records evidence only.

Python 3.12.14, clean detached worktree, `python -m unittest discover -s tests -v` passed 28/28 (14 unchanged regressions and 14 mapper CLI tests). Explicit multilingual mappings, BOM, three delimiters, exact decimals, zero-prefixed IDs, multiline provenance, malformed input, formulas, duplicate and shared-ID quarantine passed. Provisional runs withhold canonical files.

```sh
mkdir -m 700 local-reports
python scripts/map_cod.py --config fixtures/mapping.json --orders fixtures/export-orders.csv --remittances fixtures/export-payments.tsv --out-dir local-reports/map
python scripts/audit_cod.py --orders local-reports/map/orders.csv --remittances local-reports/map/remittances.csv --currency MAD --out-dir local-reports/audit
```

Both exited 0. Parsed audit.json equaled preview_audit including hashes. MAD 200.10 delivered and remitted, 0.00 outstanding, 150.00 refused face. Synthetic only. No validation of operator declarations, real exports, other Python versions or peak memory. Both source and normalized copies must fit existing limits. Gross principal only. Remote ref refresh returned HTTP 403 during setup. Awaiting independent review.

### COD-001 independent review follow-up

Local development/cod-001 fix 8cd4b3c55dd7424fc77987fc52bda6072401ed29 from f8f191ca2348e47596387f734c02d91e1e401da1. Removed raw row copies and unmapped headers. The formula test now checks rejection and omission instead of requiring raw text. Added a multiline ignored-note regression covering accepted, invalid and quarantined rows. Updated skill and contract guidance.

Clean detached worktree at the fix commit, `python -m unittest discover -s tests` passed 29/29. Repeated the three demo commands above. Both CLIs exited 0 and parsed audit.json matched preview_audit. Mapped IDs and amounts remain private. Independent external suite was not rerun here.

## v0.2.0-beta release candidate

- Accepted local COD-001 source on development/cod-001 at 84ee4bc39319d42daf0b80b921b9091ef3e030cb.
- Coordinator-reported private PR #1 revision be22bc05c315da67398b709a0f958fe5811af6a3. Remote state was not independently checked during offline preparation.
- Local release/v0.2.0-beta adds the MIT license, README, diagrams, social preview and this evidence only. The accompanying archive manifest identifies the candidate commit. No merge or public release has been performed here.

Python 3.12.14, `python -m unittest discover -s tests -v` passed 29/29. Ran the README sample with `python scripts/audit_cod.py --orders fixtures/orders.csv --remittances fixtures/remittances.csv --currency MAD --out-dir local-reports/sample` and both mapping demo commands above. All three exited 0. Original MAD totals were 500.00 delivered, 200.00 remitted, 300.00 outstanding and 150.00 refused face. Mapped audit matched the preview. All six README links resolved locally. Both SVGs parsed and rendered in Inkscape. The social preview is 1280 × 640. No live GitHub display, agent integration or real merchant data was tested.
