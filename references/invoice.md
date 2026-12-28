# Check a PDF invoice locally

This experimental check compares printed amounts with the text layer of three narrowly defined layouts. **It cannot establish that funds moved.** No provider or live merchant format has been validated. Use trusted files only. If the structure differs, request a complete itemized CSV. Never retype an estimate to force a match.

## Try the synthetic example

Only this workflow needs pypdf 6.21.4. If you choose to install it, create a virtual environment with `python3 -m venv .venv` (Windows `py -3 -m venv .venv`). Activate with `source .venv/bin/activate` or Windows PowerShell `.\.venv\Scripts\Activate.ps1`. With your approval, run `python -m pip install pypdf==6.21.4` from PyPI or use an approved offline wheel. Isolated workers ignore user-site packages. No network is used for checks.

Run `python scripts/local_ui.py`, open the private local address and select **Check a PDF invoice**. Choose [table.pdf](../fixtures/invoice/table.pdf), **Positioned table**, **Dot**, EUR and July 2031. Confirm full deliveries with delivery fees only and click **Check arithmetic**. Four synthetic deliveries across two pages show EUR 256.00 gross and EUR 13.01 fees. The printed and calculated net agree at EUR 242.99. No bank or merchant evidence was used.

```sh
python scripts/invoice.py fixtures/invoice/table.pdf --layout table --decimal dot --currency EUR --period 2031-07 --full-deliveries
```

### Fixed positioned table

This invented bilingual profile supports separately positioned text with proportional fonts. Each cell is one ASCII text operation. The checker uses exact coordinates in points from the lower left on 792 × 612 pages. No pipes, inferred boundaries, grid graphics, wrapped cells or unrecognized text. It rejects even a one-point shift. The underlying contract is intentionally narrow and cannot establish compatibility with any real invoice.

- Every page shows `Delivery invoice / Facture de livraison` at (32,564), `Currency EUR` at (32,530) and `Month 2031-07` at (337,530). Replace EUR and the month with the explicit declarations.
- At y=490 the six headings are Shipment, Customer / Client, Zone, Status, COD and Fee. Their x coordinates are 32, 137, 337, 450, 555 and 670 in that order.
- Use the same x positions for each delivery. Start at y=460 and step down by 25 to y=160 at most. One to thirteen contiguous rows per page. Customer and zone must be populated and are discarded. Status must be Delivered. Cell widths are bounded conservatively by character count times font size.
- On the final page only, print Gross COD, Delivery fees and Expected net at x=450 with amounts at x=670 on baselines 124, 98 and 72 respectively.
- Every page ends with `Delivery report / Rapport` at (32,32) and `Page 1/2` at (670,32), updating both numbers for the actual sequence.
- Report line numbers use logical table order. Metadata and headings count as lines 1 and 2. The first delivery is line 3. Page references include the first and last delivery baselines. Check visible pages against the report.

### Pipe example

Choose [example.pdf](../fixtures/invoice/example.pdf), **Shipment** layout, **Dot**, EUR and July 2031. Compare the printed labels with the settings and confirm only full deliveries with delivery fees. Select **Check arithmetic**. The JSON download contains aggregate amounts, file hash, declarations and line references. Keep it private.

Alternatively run from the repository root

```sh
python scripts/invoice.py fixtures/invoice/example.pdf --layout en --decimal dot --currency EUR --period 2031-07 --full-deliveries
```

Two synthetic deliveries sum to EUR 106.03. Fees total EUR 7.04, leaving EUR 98.99 expected. The report uses integer cents. For each total, a positive difference means the printed value exceeds the computed value.

- **matched** (exit 0) means all three comparisons agree. Independent order records, returns, adjustments and proof of payout are still needed.
- **discrepancy** (exit 2) gives printed minus computed differences. Investigate each one without assigning a cause.
- **incomplete** (exit 2) omits amounts. Check the page and text line if given. Exit 1 means an invalid declaration, unreadable path or size error.

## Pipe contracts

Every page starts with a literal line like `EUR|2031-07|1/2` followed by the selected header. The sequence must cover every page. Use ASCII with literal pipes, no surrounding spaces and one complete line per text operation. No visual grids, separate positioned cells, scanned pages or OCR. Layout and decimal are independent.

| Layout | Exact header | Required status | Final three labels in order |
| --- | --- | --- | --- |
| en | `Shipment\|Customer\|Status\|COD\|Delivery fee` | Delivered | Gross, Fees, Expected net |
| fr | `Envoi\|Client\|Statut\|Montant\|Frais de livraison` | Livre | Brut, Frais, Net attendu |

## Common validation and limits

At least one delivery per page. Use unique 1–40 character uppercase alphanumeric shipment references with optional internal hyphens. The second column is required but omitted from results. Status must match exactly. COD must be positive and the fee between zero and COD. In pipe layouts each footer line is label, pipe and amount, e.g. `Gross|106.03`. Use exactly two fractional digits with dot or comma, no grouping, signs or leading zeros except zero itself, up to ten whole digits. See `--help` for the supported two-decimal currencies. No partial deliveries, other deductions, returns or multiple months. The full-collection declaration cannot be independently checked here.

Maximum 2 MiB, 20 pages, 1,000 deliveries, 128 KiB decoded page content, 256 characters per line. The conservative PDF subset accepts plain Helvetica, Helvetica-Bold or Courier with explicit positions and at least 16 points between baselines. Even visually similar documents may be rejected. No attachments, hyperlinks, scripts, encrypted documents or incremental revisions. The isolated process has an eight-second timeout and a Linux-only 384 MiB address-space limit. This is not a security sandbox, visual authenticity check or protection against forged text layers. Review visible pages yourself.

The checker never writes source copies or generates settlement ledgers. It reports no names, shipment references, raw text or file paths. Downloads include financial totals and a potentially identifying hash. Never share sessions or reports publicly. For test generation only, use reportlab 4.4.9 alongside the pinned parser.
