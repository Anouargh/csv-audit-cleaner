"""Preview explicit net CSV mappings. Confirm the reviewed digest to settle."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tempfile

import audit_cod as audit
import map_cod
import settle_cod

HEADERS = {"orders": audit.ORDER_FIELDS, **{
    k: v.split(",") for k, v in settle_cod.HEADERS.items()}}
STATES = {"orders": audit.STATUSES, "lines": {"posted"}, "payouts": {"paid"}}
ASSUMPTIONS = ("currency", "period", "basis", "coverage", "deductions")
MAX_ROWS = 10000
PREFIX = {"collection": "C:", "eligible_fee": "F:", "courier_paid_refund": "R:"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validate(config):
    map_cod.require_keys(config, HEADERS)
    for role, fields in HEADERS.items():
        spec = config[role]
        keys = ["encoding", "delimiter", "decimal", "grouping", "columns", "ignore", "status"]
        wide = role == "lines" and isinstance(spec, dict) and spec.get("layout") == "wide"
        if role == "lines":
            keys.append("layout" if wide else "kind")
        map_cod.require_keys(spec, keys)
        if (spec["encoding"] not in ("utf-8-sig", "cp1252", "cp1256")
                or spec["delimiter"] not in (",", ";", "\t")
                or spec["decimal"] not in (".", ",")
                or spec["grouping"] not in ("none", ".", ",")
                or spec["grouping"] == spec["decimal"]):
            raise ValueError
        columns = spec["columns"]
        required = set(fields) | {"status", "period"}
        if wide:
            required = (required - {"kind", "amount"}) | set(PREFIX)
        map_cod.require_keys(columns, sorted(required))
        if not isinstance(spec["ignore"], list):
            raise ValueError
        labels = list(columns.values()) + spec["ignore"]
        if not all(map(map_cod.label, labels)) or len(set(labels)) != len(labels):
            raise ValueError
        for key, allowed in (("status", STATES[role]), ("kind", settle_cod.KINDS)):
            if key == "kind" and (role != "lines" or wide):
                continue
            meanings = spec[key]
            if not isinstance(meanings, dict) or not meanings or any(
                    not map_cod.label(k) or v not in allowed for k, v in meanings.items()):
                raise ValueError


def money(value, spec):
    decimal, group = spec["decimal"], spec["grouping"]
    whole, sep, fraction = value.partition(decimal)
    if group != "none" and group in whole:
        # Require cents on grouped amounts so a lone separator cannot mean two things.
        pattern = r"[1-9][0-9]{0,2}(?:" + re.escape(group) + r"[0-9]{3}){1,3}"
        if not re.fullmatch(pattern, whole) or not re.fullmatch("[0-9]{2}", fraction):
            raise ValueError
        whole = whole.replace(group, "")
    if not re.fullmatch("[0-9]{1,12}", whole):
        raise ValueError
    if sep and not re.fullmatch("[0-9]{1,2}", fraction):
        raise ValueError
    return audit.cents(whole + ("." + fraction if sep else ""))


def normalize(role, values, args, spec):
    errors = []
    for key, value in values.items():
        if key.endswith("_id") and not audit.ID.fullmatch(value):
            errors.append(f"Check {key} as unmodified text.")
    if values["currency"] != args.currency:
        errors.append("Check the declared currency.")
    if values["period"] != args.period:
        errors.append("Check the settlement month.")
    for key in ("status", "kind"):
        if key in values:
            values[key] = spec[key].get(values[key])
            if values[key] is None:
                errors.append(f"Unmapped {key}. Check the source meaning.")
    wide = spec.get("layout") == "wide"
    if wide and len(values["event_id"]) > 126:
        errors.append("Shipment event ID exceeds 126 characters.")
    for field in PREFIX if wide else ("amount",):
        try:
            cents = money(values[field], spec)
            if not cents and role != "orders" and field in ("amount", "collection"):
                raise ValueError
            values[field] = audit.money(cents)
        except ValueError:
            errors.append(f"Check {field}, sign, decimal and grouping.")
    return errors


def stage(role, data, spec, args, folder, meta, issues):
    reader = csv.reader(io.StringIO(data.decode(spec["encoding"]), newline=""),
                        delimiter=spec["delimiter"], strict=True)
    names = next(reader, [])
    expected = list(spec["columns"].values()) + spec["ignore"]
    if sorted(names) != sorted(expected):
        issues.append(f"{role}: check exact headers, ignored columns, encoding and delimiter.")
        return
    indices = {k: names.index(v) for k, v in spec["columns"].items()}
    meta["column_positions"] = {key: index + 1 for key, index in indices.items()}
    fields = HEADERS[role]
    seen = {}
    generated = set()
    path = folder / (role + ".csv")
    with path.open("x", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        for line, row in audit.csv_records(reader, meta):
            if len(meta["records"]) >= MAX_ROWS:
                raise ValueError
            record = {"source_end_line": line}
            meta["records"].append(record)
            errors = []
            if len(row) != len(names):
                errors.append("Wrong column count. Check quoting and delimiter.")
            else:
                values = {k: row[i] for k, i in indices.items()}
                errors = normalize(role, values, args, spec)
                key = values[fields[0]]
                if audit.ID.fullmatch(key):
                    if key in seen:
                        errors.append(f"Repeated ID from line {seen[key]}. Resolve the duplicate or conflict.")
                    else:
                        seen[key] = line
            if errors:
                issues.append(f"{role} line {line}: " + " ".join(errors))
            elif spec.get("layout") == "wide":
                record.update(id=key, batch_id=values["batch_id"], order_id=values["order_id"],
                              status=values["status"], events=[])
                for kind, prefix in PREFIX.items():
                    record[kind] = values[kind]
                    if values[kind] == "0.00":
                        continue
                    event_id = prefix + key
                    if event_id in generated:
                        issues.append(f"lines line {line}: generated event ID collision.")
                        break
                    generated.add(event_id)
                    event = dict(values, event_id=event_id, kind=kind, amount=values[kind])
                    writer.writerow([event[k] for k in fields])
                    record["events"].append(dict(id=event_id, kind=kind,
                                                 canonical_line=len(generated) + 1))
                meta["mapped_rows"] += 1
            else:
                writer.writerow([values[k] for k in fields])
                meta["mapped_rows"] += 1
                record.update(canonical_line=meta["mapped_rows"] + 1, id=key,
                              amount=values["amount"], status=values["status"])
                for field in ("batch_id", "order_id", "kind"):
                    if field in values:
                        record[field] = values[field]
    if not meta["records"]:
        issues.append(f"{role}: no records. Supply source evidence or use the canonical workflow.")
    meta["staged_sha256"] = digest(path.read_bytes())


def preview(args, folder):
    sources, issues = {}, []
    declarations = {k: getattr(args, k) for k in ASSUMPTIONS}
    report = dict(status="provisional", assumptions=declarations, sources=sources, issues=issues)
    if args.coverage != "complete":
        issues.append("Coverage incomplete. Verify all three ledgers before confirming.")
    raw = map_cod.read_bytes(args.config)
    report["mapping_sha256"] = digest(raw)
    try:
        if len(raw) > 65536:
            raise ValueError
        config = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=map_cod.unique_object)
        validate(config)
    except (TypeError, ValueError, RecursionError):
        issues.append("Invalid mapping JSON. Check unique fields, conventions and explicit meanings.")
        config = None
    for role in HEADERS:
        data = map_cod.read_bytes(getattr(args, role))
        meta = sources[role] = dict(sha256=digest(data), mapped_rows=0, records=[])
        if config:
            try:
                stage(role, data, config[role], args, folder, meta, issues)
            except (ValueError, csv.Error):
                issues.append(f"{role}: check encoding, quotes and the 10,000-record limit.")
    if len({meta["sha256"] for meta in sources.values()}) != len(HEADERS):
        issues.append("Supply three distinct exports, including a separate payout statement.")
    if issues:
        return report, None

    # Reuse canonical checks. Never expose balances from a rejected import.
    paths = {role: folder / (role + ".csv") for role in HEADERS}
    result = settle_cod.compare(argparse.Namespace(**paths, **declarations))
    for issue in result["issues"]:
        if issue["code"] == "overpayment":
            continue
        reason = ", ".join(issue.get("reasons", [issue["code"]])).replace("_", " ")
        subject = issue.get("order_id") or issue.get("batch_id") or "records"
        issues.append(f"Review {subject}: {reason}. Check order, batch and payment evidence.")
    if issues:
        return report, None
    report["status"] = "ready_for_review"
    report["confirmation"] = digest(json.dumps(report, sort_keys=True).encode())
    if args.confirm is None:
        return report, None
    if args.confirm != report.pop("confirmation"):
        issues.append("Review expired. Preview these exact files and declarations again.")
        report["status"] = "provisional"
        return report, None
    report["status"] = "confirmed"
    return report, result


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for role in (*HEADERS, "config", "out-dir"):
        p.add_argument("--" + role, required=True, type=Path)
    p.add_argument("--currency", required=True)
    p.add_argument("--period", required=True)
    p.add_argument("--coverage", required=True, choices=["complete", "incomplete"])
    p.add_argument("--basis", required=True, choices=["gross-to-net"])
    p.add_argument("--deductions", required=True, choices=["eligible-fees-and-courier-refunds"])
    p.add_argument("--confirm", help="Digest from the reviewed import.json")
    args = p.parse_args()
    if not re.fullmatch("[A-Z]{3}", args.currency) or not re.fullmatch(
            "[1-9][0-9]{3}-(0[1-9]|1[0-2])", args.period):
        p.error("Use three uppercase currency letters and YYYY-MM.")
    try:
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            report, result = preview(args, folder)
            exports = {"import.json": json.dumps(report, indent=2).encode()}
            if result:
                exports["settlement.json"] = json.dumps(result, indent=2).encode()
                for role in HEADERS:
                    name = role + ".csv"
                    exports[name] = (folder / name).read_bytes()
            if report["issues"]:
                exports["exceptions.txt"] = ("Import blocked. No settlement generated.\n" +
                                             "\n".join(report["issues"]) + "\n").encode()
            args.out_dir.mkdir(mode=0o700)
            for name, body in exports.items():
                with (args.out_dir / name).open("xb") as stream:
                    stream.write(body)
            status = result["status"] if result else report["status"]
            print(status, report.get("confirmation", ""))
            return 2 if status == "provisional" else 0
    except (OSError, ValueError, csv.Error):
        print("Check readable input files, size limits and a fresh output path.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
