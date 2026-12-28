"""Inspect one courier CSV for missing settlement evidence. No amounts are calculated."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import sys

import audit_cod
import map_cod
import settle_cod

ENCODINGS = ("utf-8-sig", "cp1252", "cp1256")
DELIMITERS = {"comma": ",", "semicolon": ";", "tab": "\t"}
LIMIT = 2 * 1024**2
WAYBILL_LABELS = {
    "COD TRN", "ORDER ID", "AWB NUMBER", "COD AMOUNT", "STATUS", "SHIPMENT STATUS",
    "DELIVERY DATE", "BOOKING DATE", "COD GAP", "COD ELIGIBLE ON", "COD CYCLE", "Courier Name",
}
CANONICAL = {"orders": audit_cod.ORDER_FIELDS, **{
    role: fields.split(",") for role, fields in settle_cod.HEADERS.items()}}


def checklist(header):
    labels = set(header)
    match = next((role for role, fields in CANONICAL.items() if header == fields), None)
    findings = []
    if {"actual_allocated_receipt_pkr", "other_adjustment_pkr", "deductions_pkr"} <= labels:
        profile = "Reconciliation worksheet labels present"
        findings.extend([
            "An allocated receipt and a calculated difference do not independently prove a payout "
            "or bank credit, even if the difference is zero.",
            "Request itemized eligible fees and courier-paid refunds. Keep any prior adjustment "
            "separate until documented. A deduction total cannot establish its components.",
            "Verify order links, stable event IDs and the batch. A shipment can recur in corrections.",
            "Confirm the settlement month and currency explicitly. A follow-up date and column "
            "suffix cannot supply these declarations.",
        ])
    elif WAYBILL_LABELS <= labels:
        profile = "Documented waybill labels present"
        findings.extend([
            "Keep COD status separate from shipment status. Neither proves receipt of funds.",
            "Confirm a stable order link, unique movement ID and payout batch reference. "
            "A waybill can recur. A cycle label alone cannot allocate a payment.",
            "Obtain itemized eligible fees and courier-paid refunds. Never treat wallet advances "
            "or return-to-origin reversals as fees or refunds.",
            "Confirm currency and settlement month on each row. Booking, delivery and eligibility "
            "dates do not establish the settlement month.",
        ])
    elif match:
        profile = "Exact canonical header: " + match
        if match == "lines":
            findings.append("Confirm each event represents gross collection, an eligible fee "
                            "or a courier-paid refund. Reconcile the order and batch IDs.")
        else:
            findings.append("Supply courier movement detail by order and batch, including "
                            "gross collections and any eligible fees and courier-paid refunds.")
    else:
        profile = "Custom columns require explicit mapping"
        findings.append("Identify order, event and batch IDs, currency, month and posted status. "
                        "Supply itemized collections, eligible fees and courier-paid refunds. "
                        "Never fill missing charges with zero.")
        if {"STATUS", "SHIPMENT STATUS"} <= labels:
            findings.append("Separate financial state from delivery state. Verify both meanings.")
        if "AWB NUMBER" in labels:
            findings.append("Obtain a verified order link. A repeated waybill is not a unique event ID.")
    if match != "orders":
        findings.append("Get the store order ledger with original IDs, delivery states and face amounts.")
    if match != "payouts":
        findings.append("Get an independent payout statement with executed payment IDs, linked "
                        "batches and actual amounts. Expected net is insufficient.")
    else:
        findings.append("Verify these are executed payments with independent references.")
    findings.append("Confirm complete coverage for one month and one two-decimal currency. "
                    "Investigate unexplained adjustments separately.")
    return profile, findings


def inspect(raw, encoding, delimiter):
    if encoding not in ENCODINGS or delimiter not in DELIMITERS or len(raw) > LIMIT:
        raise ValueError
    reader = csv.reader(io.StringIO(raw.decode(encoding), newline=""),
                        delimiter=DELIMITERS[delimiter], strict=True)
    header = next(reader, [])
    if (not 2 <= len(header) <= 80 or len(set(header)) != len(header)
            or any(not map_cod.label(h) or len(h) > 100 for h in header)):
        raise ValueError
    report = dict(status="needs_evidence", provider_compatibility="UNVERIFIED",
                  sha256=hashlib.sha256(raw).hexdigest(), encoding=encoding, delimiter=delimiter,
                  header_end_line=reader.line_num, columns=len(header), input_rows=0)
    profile, findings = checklist(header)
    problems = []
    for line, row in audit_cod.csv_records(reader, report):
        report["input_rows"] += 1
        if report["input_rows"] > 10000:
            raise ValueError
        if len(row) != len(header):
            problems.append(dict(end_line=line, reason="Check column count and quoting."))
        elif any(v.lstrip().startswith(("=", "+", "-", "@")) for v in row):
            problems.append(dict(end_line=line, reason="Review formula-like or signed values."))
        elif any(not v.strip() for v in row):
            problems.append(dict(end_line=line, reason="Check blank fields before mapping."))
    if any(h.startswith(("=", "+", "-", "@")) for h in header):
        problems.insert(0, dict(end_line=report["header_end_line"], reason="Check formula-like header."))
    if not report["input_rows"]:
        findings.insert(0, "No data records. Obtain an export containing the underlying events.")
    if problems:
        findings.insert(0, f"Review flagged source lines before mapping ({len(problems)}).")
    report.update(profile=profile, findings=findings, flags=problems)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--encoding", required=True, choices=ENCODINGS)
    parser.add_argument("--delimiter", required=True, choices=DELIMITERS)
    args = parser.parse_args()
    try:
        with args.file.open("rb") as stream:
            report = inspect(stream.read(LIMIT + 1), args.encoding, args.delimiter)
    except (csv.Error, OSError, ValueError):
        print("Cannot inspect CSV. Check size, encoding, delimiter, unique headers and quoting.",
              file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 2  # A single source is always insufficient for a settlement.


if __name__ == "__main__":
    sys.exit(main())
