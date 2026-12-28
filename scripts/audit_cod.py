#!/usr/bin/env python3
"""Local deterministic COD audit, report schema 0.1. Python 3.10+; standard library only."""
import argparse, csv, hashlib, io, json, re, sys
from collections import defaultdict
from pathlib import Path
from decimal import Decimal

ORDER_FIELDS = ["order_id", "status", "amount", "currency"]
PAY_FIELDS = ["event_id", "order_id", "amount", "currency"]
STATUSES = {"delivered", "refused", "cancelled", "pending"}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
AMOUNT = re.compile(r"[0-9]{1,12}(?:\.[0-9]{1,2})?\Z")
MAX_BYTES = 20 * 1024 * 1024
MAX_ROWS = 100_000

def cents(v):
    if not AMOUNT.fullmatch(v):
        raise ValueError("invalid_amount")
    return int(Decimal(v) * 100)

def money(c):
    return f"{c // 100}.{c % 100:02d}"

def csv_records(reader, metadata):
    """Defer zero-field records until the next record proves they are interior."""
    pending = []
    for count, row in enumerate(reader, 1):
        if count > MAX_ROWS:
            raise ValueError("too many rows")
        if not row:
            pending.append(reader.line_num)
            continue
        for line in pending:
            yield line, []
        pending.clear()
        yield reader.line_num, row
    if pending:
        metadata["ignored_trailing_empty_rows"] = len(pending)


def load(path, fields, currency, source, issues):
    with path.open("rb") as f:
        data = f.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"{source}: file exceeds limit")
    digest = hashlib.sha256(data).hexdigest()
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    if next(reader, None) != fields:
        raise ValueError(f"{source}: wrong or missing headers")
    groups = defaultdict(list)
    n = 0
    metadata = {}
    for line, row in csv_records(reader, metadata):
        n += 1
        key = row[0] if row and ID.fullmatch(row[0]) else None
        errors = []
        if len(row) != len(fields):
            errors.append("wrong_column_count")
        else:
            if key is None:
                errors.append("invalid_id")
            if row[-1] != currency:
                errors.append("currency_mismatch")
            try:
                amount = cents(row[-2])
            except ValueError:
                errors.append("invalid_amount")
            if source == "orders" and row[1] not in STATUSES:
                errors.append("invalid_status")
            if source == "remittances" and not ID.fullmatch(row[1]):
                errors.append("invalid_order_id")
        if errors:
            issues.append({"source":source,"line":line,"id":key,"code":"invalid_row","reasons":errors})
            if key is not None:
                groups[key].append((line,None))
        else:
            # Normalized amount has identical mathematical meaning, not a guessed repair.
            groups[key].append((line,(row[1],amount)))
    valid = {}
    accepted_sources = {}
    for key, entries in sorted(groups.items()):
        lines = [line for line,_ in entries]
        vals = {v for _,v in entries}
        if None in vals or len(vals) != 1:
            issues.append({"source":source,"id":key,"lines":lines,"code":"quarantined_id"})
        else:
            value = next(iter(vals))
            valid[key] = value
            accepted_sources[key] = {"lines": lines, "amount": money(value[1]), ("status" if source == "orders" else "order_id"): value[0]}
            if len(entries) > 1:
                issues.append({"source":source,"id":key,"lines":lines,"code":"duplicate_equivalent"})
    return valid, {**metadata,"sha256":digest,"input_rows":n,"accepted_unique_ids":len(valid),"accepted_sources":accepted_sources}

def reconcile(orders_path, remits_path, currency):
    if not re.fullmatch(r"[A-Z]{3}",currency):
        raise ValueError("currency must be exactly three uppercase ASCII letters")
    issues = []
    orders, meta_o = load(orders_path, ORDER_FIELDS, currency,"orders",issues)
    remits, meta_r = load(remits_path, PAY_FIELDS, currency,"remittances",issues)
    received = defaultdict(int)
    for event,(oid,amount) in sorted(remits.items()):
        if oid not in orders:
            issues.append({"source":"remittances","id":event,"order_id":oid,"code":"unmatched_order"})
        elif orders[oid][0] != "delivered":
            issues.append({"source":"remittances","id":event,"order_id":oid,"code":"non_delivered_order"})
        else:
            received[oid] += amount
    provisional = any(x["code"] != "duplicate_equivalent" for x in issues)
    rows = []
    totals = dict(delivered=0, remitted=0, outstanding=0, overpayment=0, refused_face=0, cancelled_face=0, pending_face=0)
    for oid,(status,amount) in sorted(orders.items()):
        paid = received.get(oid,0)
        if status == "delivered":
            due = max(0,amount-paid); excess = max(0,paid-amount)
            totals["delivered"] += amount; totals["remitted"] += paid
            totals["outstanding"] += due; totals["overpayment"] += excess
            if excess:
                issues.append({"source":"ledger","id":oid,"code":"overpayment","amount":money(excess)})
                provisional = True
            state = "overpayment" if excess else "settled" if due == 0 else "partial" if paid else "unremitted"
        else:
            totals[status+"_face"] += amount
            due = excess = 0; state = "not_applicable"
        rows.append({"order_id":oid,"status":status,"face_amount":money(amount),"currency":currency,
                     "linked_remitted":money(paid),"outstanding":money(due),"overpayment":money(excess),"subset_state":state})
    report_status = "provisional" if provisional else "complete_within_contract"
    for row in rows:
        row["report_status"] = report_status
    assert totals["delivered"] - totals["remitted"] == totals["outstanding"] - totals["overpayment"]
    report = {"version":"0.1","status":report_status,
              "currency":currency,"scope":"accepted valid-record subset; gross COD principal only",
              "inputs":{"orders":meta_o,"remittances":meta_r},"totals":{k:money(v) for k,v in totals.items()},
              "issues":issues,"ledger_rows":len(rows)}
    return report, rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--orders",type=Path,required=True)
    p.add_argument("--remittances",type=Path,required=True)
    p.add_argument("--currency",required=True)
    p.add_argument("--out-dir",type=Path,required=True)
    a=p.parse_args()
    try:
        report, rows = reconcile(a.orders,a.remittances,a.currency)
        a.out_dir.mkdir(mode=0o700,parents=False,exist_ok=False)
        with (a.out_dir/"ledger.csv").open("x",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=["order_id","status","face_amount","currency","linked_remitted","outstanding","overpayment","subset_state","report_status"])
            w.writeheader(); w.writerows(rows)
        with (a.out_dir/"audit.json").open("x",encoding="utf-8") as f:
            json.dump(report,f,ensure_ascii=False,indent=2); f.write("\n")
        print(report["status"])
        return 2 if report["status"] == "provisional" else 0
    except (OSError,UnicodeError,csv.Error,ValueError) as exc:
        print(f"Audit failed: {exc}",file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
