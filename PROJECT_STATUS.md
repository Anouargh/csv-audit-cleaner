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

## COD-002 local review

Branch `development/cod-002` from local release tree `22421c8e8b6648c35d90ebf719436046e66fc7d2`. Implementation `55e1d866726263695524265659b91b74f2046516`. Existing gross scripts, fixtures and tests remain unchanged. Coordinator supplied public baseline dc7750c3ce4ea4f922938ddbdf262508ae5b8244. No remote check performed.

Clean worktree, Python 3.12.14, `python -m unittest discover -s tests` passed 55/55 (29 existing and 26 new). Ran all README shell blocks, including the following after creating local-reports.

```sh
python scripts/settle_cod.py --orders fixtures/settlement/orders.csv --lines fixtures/settlement/lines.csv --payouts fixtures/settlement/payouts.csv --period 2026-01 --currency MAD --basis gross-to-net --deductions eligible-fees-and-courier-refunds --coverage complete --out-dir local-reports/settlement
```

All four CLIs exited 0. B01 collected MAD 300 less 30 fees and 40 courier refunds, expected 230, paid 200, outstanding 30, refused face 150 separate. Synthetic only. Single month, one batch per order, full face collection required. No independent verification of coverage, eligibility or payment.

## COD-003 local review

Local branch `development/cod-003` from accepted COD-002 `e8b2a894cf1a509b3547c5f25c3bebac82bbeae6`. UI implementation `13e5f1b200aba3c33b3d130c2194ee34cdffc381`. No existing core script or test changed.

Clean Linux worktree, Python 3.12.14 and existing openpyxl 3.1.5. `python -m unittest discover -s tests` passed 65/65 (55 prior, 10 new). Includes loopback POST validation, source hashes, rejected workbooks and CSV operation without site packages. Ran `python scripts/local_ui.py` through headless Chromium with local Playwright. Exercised the synthetic demo (MAD 230 expected, 200 paid, 30 outstanding), incomplete coverage, canonical CSV, mapped text, gross and net XLSX sheet selection, JSON downloads and formula failure. Checked 390px layout width and captured the desktop example. Browser harness and screenshot are outside the source tree.

Synthetic only. No Windows, macOS, physical phone, live merchant, third-party security or full Excel interoperability testing. Restricted workbook subset only. Review candidate with no deployment.

## Historical plan after COD-003 (see COD-004 progress below)

These items remain proposals. Keep each change small and independently tested.

1. **Before the next beta** — Restrict original gross audit output permissions and test them across platforms. Specify handling of truly empty trailing rows while retaining malformed and whitespace-only records for review. Align version labels, report schema and regenerated demo evidence. Check permissions and runner budget before enabling CI for Python 3.10–3.13.
2. **International imports** — Specify opt-in Windows-1252 decoding, locale, decimal and grouping conventions, trimming and skipped header/footer rows. Test ambiguity, identifier preservation and source lineage. Add French and Arabic quick starts.
3. **Settlement coverage** — Design multi-month coverage, aging, explicit returns and exchanges, partial collections and tracking aliases. Require evidence for every allocation across batches and test unresolved cases.
4. **Regional templates** — Build Shopify, WooCommerce and multiple global carrier mappings from documented sample exports or authorized anonymized data only. Identify tested formats and regions precisely. Never invent verified templates or send real merchant information externally.
5. **Merchant exception export** — Provide a readable summary of exceptions, affected orders or batches, source references and follow-up steps. Preserve provisional status and minimize private details.

## COD-004 local hardening

Branch `development/cod-004` from a5622440aa0eafb692f3932f99c155da0b225455. Implementation ab41da5c9f9785dd006d55f8a44fc9f7bf57b4d2. Local evidence only. Completed the permission, trailing-record, evidence and worksheet changes plus English, French and Arabic quick starts. Other import and settlement extensions remain deferred.

Clean Linux checkout, Python 3.12.14 and openpyxl 3.1.5. `python -m unittest discover -s tests` passed 70/70, including owner-only gross directories under umask 000, overlapping hidden columns and all three CSV paths. Ran all four README CLI commands successfully and checked local README links. Headless Chromium exercised `python scripts/local_ui.py`, including switching sheets after a net result, clearing both confirmations, coverage, downloads and totals, and rejecting hidden columns C–F. Demo screenshot unchanged. Windows ACLs, macOS and other Python versions were not tested locally.

GitHub Actions **NOT_RUN**. Parsed workflow YAML and checked the 3.10–3.13 matrix locally. The job is restricted to public repositories on standard ubuntu-latest with a timeout and read-only contents. [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) lists standard hosted runners as free for public repositories. No billing or remote settings changed.

## v0.3.0-beta local release candidate

Branch `release/v0.3.0-beta` from bbfd6dc6f6f74648e9aa468b68b5e74982c7c661. Documentation and assets at 4f0d1519088ac0dc3297a7357a4022233d18da0e. This follow-up records evidence only. Scripts, UI code, tests, fixtures, gross diagrams, workflow and MIT license are unchanged.

Clean Linux worktree, Python 3.12.14 and openpyxl 3.1.5. `python -m unittest discover -s tests` passed 70/70. All four README CLI commands exited 0. All local README links resolved. Inspected the 1340 × 1051 synthetic Chromium capture and the 1280 × 640 social preview against batch B01 (MAD 300 gross, 30 fees, 40 refunds, 230 expected, 200 paid, 30 outstanding). GitHub Actions **NOT_RUN**. No remote publication or live GitHub rendering verified. Pending final release decision.

## COD-005 local review

Branch `development/cod-005` from ff07f01d0b5a79196aacf7f077981bd5fb64a1c5. Implementation aefb9034ffc9887038e3dc823a996d4d149a9610. The coordinator identified published v0.3.0-beta as 9efee564e2686000dd6ef7f2d473d4e56ddbaded. That object was unavailable locally. Updated the two release labels from the supplied history. No remote changes.

Clean Linux worktree, Python 3.12.14, `python -m unittest discover -s tests` passed 96/96 (70 previous and 26 new). Replayed all README commands and the [custom net CLI example](references/net-import.md) with preview and digest confirmation. Canonical and imported batches and totals matched exactly. MAD 300 collected less 30 fees and 40 courier refunds, 230 expected, 200 recorded, 30 outstanding. A mixed-locale regression exposed acceptance of dot decimals in comma mode during development. Explicit whole-digit validation fixed it.

Ran `python scripts/local_ui.py` in headless Chromium. Verified custom net preview, confirmation, downloaded settlement, incomplete coverage block and existing gross CSV, mapping, XLSX, worksheet reset and hidden-column checks. Synthetic long-format CSV only. Provider templates UNVERIFIED. No live bank, customer, Windows, macOS or hosted CI testing. No publication.

## COD-006 local review

Branch `development/cod-006` from 52c68fa6c69d4a06d6c8b0f6b023e250bac6e511. Implementation 8fe1e6836b14eb9b1ff72be0e01aa02390b1c523. Baseline COD-005 archive SHA-256 b4bdc615b6ab7b9b5c6c178e7106bca9b3b5c7c5cbe857ed66043cfe78074853 passed 96/96 after fresh extraction. Clean candidate worktree, Linux Python 3.12.14, `python -m unittest discover -s tests` passed 108/108. New HTTP tests cover authenticated inspection, header and label limits, privacy, duplicate assignments, explicit zero deductions, locale, invalid evidence, stale settings and shipment lineage.

Ran `python scripts/local_ui.py` with local headless Chromium and synthetic CSVs. Mapped three files from scratch without JSON for movement rows at 1360px and shipment rows at 390px. Confirmed by keyboard, downloaded both settlements (MAD 30 outstanding), saved and reused each mapping. Changing decimal settings cleared old downloads and coverage. Duplicate assignments were blocked and an HTML-like header rendered as text. Earlier gross, XLSX and saved-JSON flows also passed. The screenshot and local Playwright harness were kept outside the source tree.

The editor shows selected labels locally. Selecting the wrong category may display sensitive text. A saved mapping intentionally contains source headers and labels. No provider compatibility verified. No physical device, live data, bank, remote CI or independent security testing. No publication.

## v0.4.0-beta local release candidate

Branch `release/v0.4.0-beta` from COD-006 `23a6074fa89fa883cd86853e85207b7e99c5cf00`. Documentation and assets at `e8292d0f425195dc7a50f896ec7d3816593d9f41`. This follow-up records evidence. Only README.md, RELEASE_NOTES.md, PROJECT_STATUS.md, the visual mapping screenshot and the social preview differ from COD-006.

- The coordinator confirmed public v0.3 CI passed on Python 3.10–3.13. Independent COD-005 review accepted 96 suite tests plus 10 adverse cases.
- COD-006 reported 108/108 local tests. Independent review pending at packaging. Candidate GitHub Actions **NOT_RUN**. No remote publication.
- Fresh Linux worktree with Python 3.12.14 and openpyxl 3.1.5 passed `python -m unittest discover -s tests` (108/108). The four README commands exited 0 and local README links resolved. Reviewed the original 1360 × 1697 synthetic Chromium screenshot and new 1280 × 640 preview locally. No live GitHub rendering or carrier validation.

- Independent COD-006 review subsequently accepted 49/49 members, 108/108 suite tests plus 9 additional wide-format adverse cases. Final release-candidate review verified 50/50 archive member hashes, unchanged executable/test/fixture bytes and 108/108 tests. Independent graphical Chromium NOT_RUN; Codex observed the graphical flow. Provider and bank verification remain out of scope.
