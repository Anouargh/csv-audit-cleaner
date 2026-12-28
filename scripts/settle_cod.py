"""Compare explicitly documented gross collections and deductions to net payouts."""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import audit_cod as audit

HEADERS = {
    "lines": "event_id,batch_id,order_id,period,kind,amount,currency",
    "payouts": "payout_id,batch_id,period,amount,currency",
}
KINDS = ("collection", "eligible_fee", "courier_paid_refund")


def identifier(value):
    return value if audit.ID.fullmatch(value) else None


def events(args, name, issues, blocked, links):
    """Record every claimed batch before deduplication, including invalid twins."""
    with getattr(args, name).open("rb") as stream:
        data = stream.read(audit.MAX_BYTES + 1)
    if len(data) > audit.MAX_BYTES:
        raise ValueError(f"{name}: file exceeds limit")
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    fields = HEADERS[name].split(",")
    if next(reader, None) != fields:
        raise ValueError(f"{name}: wrong or missing headers")
    groups = defaultdict(list)
    count = 0
    metadata = {}
    for line, row in audit.csv_records(reader, metadata):
        count += 1
        key = identifier(row[0]) if row else None
        batch = identifier(row[1]) if len(row) > 1 else None
        order = identifier(row[2]) if name == "lines" and len(row) > 2 else None
        if order:
            links[order].add(batch)
        errors = []
        if not key:
            errors.append("invalid_id")
        if not batch:
            errors.append("unidentified_batch")
        if len(row) != len(fields):
            errors.append("wrong_column_count")
        else:
            if row[-1] != args.currency:
                errors.append("currency_mismatch")
            if row[fields.index("period")] != args.period:
                errors.append("outside_period")
            if name == "lines":
                if not order:
                    errors.append("invalid_order_id")
                if row[4] not in KINDS:
                    errors.append("unsupported_kind")
            try:
                amount = audit.cents(row[-2])
                if not amount:
                    errors.append("nonpositive_amount")
            except ValueError:
                errors.append("invalid_amount")
        if errors:
            issues.append(dict(source=name, line=line, id=key, batch_id=batch,
                               code="invalid_row", reasons=errors))
            blocked.add(batch)
            payload = None
        else:
            payload = (batch, order, row[4] if name == "lines" else "paid", amount)
        if key:
            groups[key].append((line, batch, payload))

    valid = {}
    for key, rows in groups.items():
        lines = [r[0] for r in rows]
        values = {r[2] for r in rows}
        info = dict(source=name, id=key, lines=lines)
        if None in values or len(values) != 1:
            batches = {r[1] for r in rows}
            blocked.update(batches)
            issues.append(dict(info, code="quarantined_id", batches=sorted(batches - {None})))
            continue
        if len(rows) > 1:
            issues.append(dict(info, code="duplicate_equivalent"))
        batch, order, kind, amount = values.pop()
        valid[key] = dict(lines=lines, batch_id=batch, order_id=order,
                          kind=kind, amount=audit.money(amount))
    return dict(sha256=hashlib.sha256(data).hexdigest(), input_rows=count,
                valid_unique_ids=len(valid), valid_sources=valid, **metadata)


def compare(args):
    if not re.fullmatch("[A-Z]{3}", args.currency):
        raise ValueError("expected three uppercase currency letters")
    if not re.fullmatch("[1-9][0-9]{3}-(0[1-9]|1[0-2])", args.period):
        raise ValueError("expected YYYY-MM")
    issues = []
    orders, meta = audit.load(args.orders, audit.ORDER_FIELDS, args.currency, "orders", issues)
    inputs = {"orders": meta}
    blocked = set()
    links = defaultdict(set)
    for name in HEADERS:
        inputs[name] = events(args, name, issues, blocked, links)

    by_order = defaultdict(Counter)
    paid = Counter()
    batches = defaultdict(Counter)
    for event in inputs["lines"]["valid_sources"].values():
        by_order[event["order_id"]][event["kind"]] += audit.cents(event["amount"])
    for event in inputs["payouts"]["valid_sources"].values():
        paid[event["batch_id"]] += audit.cents(event["amount"])

    faces = Counter()
    for oid, (status, face) in orders.items():
        faces[status + "_face"] += face
        if status == "delivered" and oid not in links:
            issues.append(dict(code="missing_collection", order_id=oid))
    for oid, claimed in links.items():
        amounts = by_order[oid]
        reasons = []
        if len(claimed) != 1 or None in claimed:
            reasons.append("ambiguous_batch")
        if oid not in orders:
            reasons.append("unmatched_or_quarantined_order")
        else:
            status, face = orders[oid]
            if status != "delivered":
                reasons.append("non_delivered")
            if not amounts["collection"] or amounts["collection"] != face:
                reasons.append("collection_face_mismatch")
        if amounts["courier_paid_refund"] > amounts["collection"]:
            reasons.append("over_refund")
        if reasons:
            blocked.update(claimed)
            issues.append(dict(code="unsupported_order", order_id=oid,
                               batches=sorted(claimed - {None}), reasons=reasons))
        else:
            batch = next(iter(claimed))
            batches[batch].update(amounts)
            batches[batch]["delivered_face"] += face

    known = {batch for claimed in links.values() for batch in claimed}
    for batch in sorted(set(paid) - known):
        issues.append(dict(code="unmatched_payout", batch_id=batch))
        blocked.add(batch)
    if args.coverage != "complete" or None in blocked:
        issues.append(dict(code="incomplete_coverage" if args.coverage != "complete"
                           else "unallocated_invalid_event"))
        blocked.update(known | set(paid))

    results = {}
    totals = Counter()
    for batch, amounts in sorted(batches.items()):
        if batch in blocked:
            continue
        net = amounts["collection"] - amounts["eligible_fee"] - amounts["courier_paid_refund"]
        if net < 0:
            blocked.add(batch)
            issues.append(dict(code="negative_expected_net", batch_id=batch))
            continue
        actual = paid[batch]
        if actual > net:
            issues.append(dict(code="overpayment", batch_id=batch))
        values = {kind: amounts[kind] for kind in (*KINDS, "delivered_face")}
        values.update(expected_net=net, paid=actual, outstanding=max(net - actual, 0),
                      overpayment=max(actual - net, 0))
        results[batch] = {k: audit.money(v) for k, v in values.items()}
        totals.update(values)

    provisional = any(i["code"] != "duplicate_equivalent" for i in issues)
    return dict(status="provisional" if provisional else "complete_within_contract",
                assumptions={k: getattr(args, k) for k in
                             ("currency", "period", "coverage", "basis", "deductions")},
                inputs=inputs, issues=issues, quarantined_batches=sorted(blocked - {None}),
                valid_order_faces={s + "_face": audit.money(faces[s + "_face"])
                                   for s in sorted(audit.STATUSES)},
                batches=results, compared_totals={k: audit.money(v) for k, v in totals.items()}
                if results else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("orders", "lines", "payouts", "out-dir"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--period", required=True, help="single settlement month YYYY-MM")
    parser.add_argument("--currency", required=True, help="one two-decimal currency")
    parser.add_argument("--coverage", required=True, choices=["complete", "incomplete"],
                        help="complete asserts all orders, events and payouts through month end")
    parser.add_argument("--basis", required=True, choices=["gross-to-net"])
    parser.add_argument("--deductions", required=True, choices=["eligible-fees-and-courier-refunds"])
    args = parser.parse_args()
    try:
        report = compare(args)
        args.out_dir.mkdir(mode=0o700)
        with (args.out_dir / "settlement.json").open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2)
            stream.write("\n")
        print(report["status"])
        return 2 if report["status"] == "provisional" else 0
    except (OSError, ValueError, csv.Error) as exc:
        print(f"Settlement failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
