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
