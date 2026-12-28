# Net courier settlement contract

Use `scripts/settle_cod.py` only with independently identified inputs for one settlement month. It compares supplied records. It cannot confirm bank receipt, contractual eligibility or completeness. Never pass net payouts to the gross audit.

## Required declarations

- `--period YYYY-MM` is the common settlement month, with an agreed month-end cutoff and time zone. Supply only orders in scope. Orders have no date field, so the operator must confirm their period. Each line and payout must carry the exact same month. No opening balances, prior-period refunds, carryovers or payouts attributed across months.
- `--currency MAD` selects one uppercase three-letter currency using two decimals. Substitute the agreed code. Use major units and exact [canonical ID and amount rules](input-contract.md). No FX or rounding.
- `--basis gross-to-net` confirms collections are gross COD principal and payout amounts are net amounts actually reported paid to the merchant.
- `--deductions eligible-fees-and-courier-refunds` confirms every deduction is documented, eligible and chargeable once to the merchant in that batch. No assumed rates, netted collections, merchant-paid refunds, taxes or inferred charges.
- `--coverage complete` asserts all in-scope orders, collections, fees, refunds and payouts through cutoff are supplied, including explicit confirmation of empty ledgers. Missing payout events then mean zero paid. If any ledger may be incomplete, use `--coverage incomplete`. This withholds all batch comparisons. If semantics are unknown, stop and obtain evidence.

## Inputs

Exact header order, UTF-8 with optional BOM, comma CSV, at most 20 MiB and 100,000 rows per file. Read in memory. Each input has its own case-sensitive ID namespace.

| File | Header and meaning |
| --- | --- |
| [Orders](../fixtures/settlement/orders.csv) | `order_id,status,amount,currency` uses the canonical order contract. Only delivered orders may have lines. Refused, cancelled and pending face values stay separate. |
| [Lines](../fixtures/settlement/lines.csv) | `event_id,batch_id,order_id,period,kind,amount,currency` records one positive amount per event. Use `collection`, `eligible_fee` or `courier_paid_refund`. The courier must have paid the customer for a refund to qualify. |
| [Payouts](../fixtures/settlement/payouts.csv) | `payout_id,batch_id,period,amount,currency` records one positive net payment per event. Multiple distinct partial payouts add together. No zero placeholders. |

One order can have multiple events in one batch. Collections must be positive and sum exactly to the delivered face. A missing collection is provisional. Cumulative refunds cannot exceed that order's collections. A batch can contain multiple orders. For each eligible batch:

```text
expected_net = collection - eligible_fee - courier_paid_refund
paid         = sum of batch payouts
outstanding  = max(expected_net - paid, 0)
overpayment  = max(paid - expected_net, 0)
```

Never offset balances between batches. A partial payout leaves an outstanding balance. An overpayment stays visible and triggers review. A negative expected net is unsupported and quarantined. Zero expected net is valid.

## Review settlement.json

- `valid_order_faces` includes valid orders even if their settlement is excluded. `inputs` records SHA-256 of original bytes, counts and validated IDs with physical CSV end lines. Valid events may still be quarantined at batch level. Use `issues` and original files for rejected rows. No raw rows are copied.
- Equivalent repeats of an ID count once after decimal normalization. A conflicting or invalid twin quarantines the ID and every linked batch. This includes orders claimed across batches. Unknown or non-delivered orders, unsupported events, malformed rows, currency or month mismatches and unmatched payouts quarantine affected batches. An event without an identifiable batch blocks all comparisons. Invalid encoding, headers, strict CSV parser errors or limits are fatal.
- `batches` and `compared_totals` cover only comparable batches. Totals are null when none qualify. A provisional report is partial. Resolve issues against the original evidence before relying on results.
- Exit 0 means complete within these declarations, 2 means provisional or invalid CLI usage, 1 means fatal input/output failure. Use a fresh private directory each time. Discard partial output after failure. Keep IDs, hashes, amounts and reports private.
