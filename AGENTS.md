# CSV Audit Cleaner — development rules

- Read SKILL.md, README.md, PROJECT_STATUS.md and references/input-contract.md before work.
- Maintain the existing deterministic audit path and preserve v0.1 regression tests. Never round money via binary floats, silently infer currency, units, mappings, fee basis, or missing order states.
- Work in an isolated feature branch. No direct development commits to main, force pushes, merging, public release, license selection, deployment, paid APIs or billing changes without owner approval. No changes to unrelated repositories.
- Use synthetic fixtures only; never commit or transmit private customer/order/courier records, credentials, or production exports. Outputs and logs can contain private data; adhere to local-only handling. Avoid executing embedded spreadsheet formulas.
- Keep modifications small, reversible and evidence-backed. Run the entry point and regression tests; add boundary and failure tests. Distinguish independently verified evidence from assumptions or unrun tests.
- Keep exact source lineage, input hashes, explicit mapping, original IDs/leading zeros and rejected rows. Never modify source data. Use fresh private outputs and mark uncertain results provisional.
- Update PROJECT_STATUS.md with exact branch/commit, acceptance criteria, test commands and actual results; open a reviewable PR. Do not declare production readiness.
