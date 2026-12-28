# One-file evidence check

Select **Check one CSV · what else do I need?** in the [local interface](../README.md#open-the-local-interface). Choose a trusted CSV or TSV, its encoding and delimiter. Run **Check evidence** and download the private checklist. The bundled [waybill example](../fixtures/readiness/waybills.csv) uses UTF-8 and a comma.

Or run this from the project folder:

```sh
python scripts/readiness.py fixtures/readiness/waybills.csv --encoding utf-8-sig --delimiter comma
```

Exit 2 with JSON means more evidence is needed. Command usage errors also exit 2 without JSON. Exit 1 means the file could not be inspected. The checker never issues clearance, computes a balance, writes records or sends data to the mapper.

## How to read the result

The check looks for the documented waybill labels, three worksheet labels for deductions, adjustment and allocated receipt, or an exact canonical header. Other layouts use a generic checklist. Label matches are prompts for review. They cannot establish a provider, monetary meaning or completeness. The checker records the original SHA-256, format, row count and physical end lines for flags. Column names, values and file paths are omitted. Inspect the original locally for blank cells, mismatched widths or formula-like prefixes. A blank optional note can trigger a flag. Never execute untrusted spreadsheet content.

Limits are 2 MiB, 10,000 processed records and 2–80 distinct printable headers of up to 100 characters. Select utf-8-sig (with or without BOM), cp1252 or cp1256 and comma, semicolon or tab. Only trailing zero-field records are ignored and counted. This structural check does not validate IDs, money or dates. The original importer still requires explicit mapping and confirmation. Do not manufacture missing fields or allocate cycle totals across orders.

| Evidence needed for the custom net importer | Why a waybill listing or worksheet can fall short |
| --- | --- |
| Store orders with stable IDs, face amounts and delivery states | A shipment can reappear in later corrections. A financial state is distinct from delivery. |
| Posted movements or explicit shipment components by order and batch | A deduction total cannot distinguish eligible fees, courier-paid refunds and adjustments. Never infer zero deductions. |
| Independent executed payout records with stable payment IDs and batch links | A cycle, expected net, allocated receipt or remitted label alone cannot substantiate payment. |
| One settlement month and currency across all three sources | Delivery, booking, eligibility and follow-up dates do not establish the settlement period. |

## Evidence and limits

**All provider compatibility remains UNVERIFIED.** No authorized merchant exports were available. The following links document concepts. The project distributes only synthetic fixtures.

- [ALMA Courier educational example](https://www.almacourier.com/blog/cod-reconciliation-workbook). The [fictional worksheet](https://www.almacourier.com/blog/templates/cod-reconciliation.csv) checked privately has ten columns and one row. Its PKR 2,000 gross less 200 deductions gives an expected 1,800. Its allocated receipt also says 1,800. A zero difference cannot verify a bank credit. The check requested order links, itemized deductions and independent payment evidence. A blank follow-up date was flagged separately. The original worksheet is excluded.
- [BharatShip remittance documentation](https://bharatship.com/kb/setup-cod-remittance). The waybill fixture uses twelve documented labels with invented records and column order. It is not a complete export specification. A cycle summary's wallet advances and delivered-to-RTO reversals must stay outside eligible fees and courier-paid refunds. The preflight requests independent payment and deduction detail.
- [Delhivery](https://help.delhivery.com/docs/cod-remittance) describes references and underlying waybills. [Shadowfax](https://shadowfax.in/blogs/cod-remittance-settlement-cycle) distinguishes wallet entries, returns and bank verification. Neither reference establishes a tested import template here.

## Separate synthetic PKR comparison

This exercise reproduces the **article’s two-shipment arithmetic**, independently of the one-row worksheet. January 2026, all IDs, event rows, dispositions and complete coverage are synthetic assumptions. For this exercise only, the delivery charges qualify as fees. The article’s comparison amount is modeled as a synthetic statement value. No bank transaction is supplied or verified.

Choose **Net · custom CSV with mapping JSON** and use [orders](../fixtures/readiness/orders.csv), [lines](../fixtures/readiness/lines.csv), [payouts](../fixtures/readiness/payouts.csv) and the [generic mapping](../fixtures/net-import/mapping.json). Confirm PKR, January 2026, complete coverage and the example assumptions. Inspect the preview before confirming. The [CLI alternative](net-import.md) uses the same files and declarations.

PKR 2,400 + 1,600 collected less 210 + 190 fees gives 3,600 expected. The comparison statement shows 3,450, leaving **PKR 150 unexplained**. Request supporting evidence. Do not invent a fee or a prior-period adjustment to close the difference.
