"""Dry-run explicit CSV mappings and preview the gross COD audit locally."""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
import tempfile
from pathlib import Path

import audit_cod as audit


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def require_keys(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("expected exactly: " + ", ".join(keys))


def label(value):
    return isinstance(value, str) and value.strip() and value == value.strip() and value.isprintable()


def read_bytes(path):
    with path.open("rb") as stream:
        data = stream.read(audit.MAX_BYTES + 1)
    if len(data) > audit.MAX_BYTES:
        raise ValueError("file exceeds limit")
    return data


def validate(config):
    require_keys(config, ["currency", "basis", "statuses", "orders", "remittances"])
    currency = config["currency"]
    if not isinstance(currency, str) or not re.fullmatch("[A-Z]{3}", currency):
        raise ValueError("expected three uppercase ASCII currency letters")
    if config["basis"] != "gross_cod_principal":
        raise ValueError("explicit gross_cod_principal required")
    statuses = config["statuses"]
    if not isinstance(statuses, dict) or not statuses or any(
        not label(k) or v not in audit.STATUSES for k, v in statuses.items()
    ):
        raise ValueError("expected explicit source statuses mapped to canonical states")
    for name, fields in [("orders", audit.ORDER_FIELDS), ("remittances", audit.PAY_FIELDS)]:
        spec = config[name]
        require_keys(spec, ["delimiter", "decimal", "columns"])
        if spec["delimiter"] not in (",", ";", "\t") or spec["decimal"] not in (".", ","):
            raise ValueError(f"{name}: unsupported delimiter or decimal")
        columns = spec["columns"]
        require_keys(columns, fields)
        if not all(map(label, columns.values())) or len(set(columns.values())) != len(fields):
            raise ValueError(f"{name}: expected distinct nonempty column names")


def stage(path, target, spec, fields, statuses):
    data = read_bytes(path)
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""),
                        delimiter=spec["delimiter"], strict=True)
    header = next(reader, [])
    if not all(map(label, header)) or len(set(header)) != len(header):
        raise ValueError("blank, invalid or duplicate header")
    if not set(spec["columns"].values()).issubset(header):
        raise ValueError("missing configured header")
    indices = [header.index(spec["columns"][field]) for field in fields]
    records = []
    with target.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        for row in reader:
            if len(records) >= audit.MAX_ROWS:
                raise ValueError("too many rows")
            records.append({"source_end_line": reader.line_num, "raw": row})
            # Keep even malformed rows in the audit so a shared key is quarantined.
            key = row[indices[0]] if indices[0] < len(row) else ""
            key = key if audit.ID.fullmatch(key) else ""
            if len(row) != len(header):
                writer.writerow([key])
                continue
            _, other, amount, currency = (row[i] for i in indices)
            if statuses is not None:
                other = statuses.get(other, "")
            elif not audit.ID.fullmatch(other):
                other = ""
            if spec["decimal"] == ",":
                amount = "" if "." in amount else amount.replace(",", ".")
            try:
                amount = audit.money(audit.cents(amount))
            except ValueError:
                amount = ""
            if not re.fullmatch("[A-Z]{3}", currency):
                currency = ""
            writer.writerow([key, other, amount, currency])
    return dict(sha256=hashlib.sha256(data).hexdigest(), header=header,
                input_rows=len(records), records=records)


def classify(source, audited):
    accepted = {line: key for key, info in audited["accepted_sources"].items()
                for line in info["lines"]}
    for line, record in enumerate(source["records"], 2):
        record["preview_line"] = line
        if line in accepted:
            record["accepted_id"] = accepted[line]
            del record["raw"]
        else:
            record["rejected"] = True
    source.update(accepted_rows=len(accepted), rejected_rows=source["input_rows"] - len(accepted))


def run(args):
    mapping = read_bytes(args.config)
    config = json.loads(mapping.decode("utf-8-sig"), object_pairs_hook=unique_object)
    validate(config)
    sources = {}
    with tempfile.TemporaryDirectory() as directory:
        orders = Path(directory) / "orders.csv"
        payments = Path(directory) / "remittances.csv"
        sources["orders"] = stage(args.orders, orders, config["orders"],
                                  audit.ORDER_FIELDS, config["statuses"])
        sources["remittances"] = stage(args.remittances, payments, config["remittances"],
                                       audit.PAY_FIELDS, None)
        report, ledger = audit.reconcile(orders, payments, config["currency"])
        for name, source in sources.items():
            classify(source, report["inputs"][name])
        result = dict(status=report["status"], mapping=config, sources=sources,
                      mapping_sha256=hashlib.sha256(mapping).hexdigest(),
                      preview_audit=report, preview_ledger=ledger)
        args.out_dir.mkdir(mode=0o700)
        with (args.out_dir / "preview.json").open("x", encoding="utf-8") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        if report["status"] != "provisional":
            for path in (orders, payments):
                with (args.out_dir / path.name).open("xb") as stream:
                    stream.write(path.read_bytes())
    print(report["status"])
    return 2 if report["status"] == "provisional" else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--config", type=Path, required=True, help="explicit JSON mapping")
    parser.add_argument("--orders", type=Path, required=True, help="UTF-8 order export")
    parser.add_argument("--remittances", type=Path, required=True, help="UTF-8 gross principal export")
    parser.add_argument("--out-dir", type=Path, required=True, help="new private preview directory")
    args = parser.parse_args()
    try:
        return run(args)
    except (OSError, ValueError, csv.Error, TypeError, RecursionError) as exc:
        print(f"Mapping failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
