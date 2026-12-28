"""Single-source checks and synthetic three-ledger comparison."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_ui import LocalServer, upload


ROOT = Path("fixtures/readiness")


class ReadinessTests(LocalServer):
    def check(self, raw, code=200, **options):
        data = upload(raw) | dict(encoding="utf-8-sig", delimiter="comma") | options
        return self.request(data, "/readiness", code)

    def test_waybill_labels(self):
        raw = (ROOT / "waybills.csv").read_bytes()
        report = self.check(raw)
        self.assertEqual(report["status"], "needs_evidence")
        self.assertEqual(report["provider_compatibility"], "UNVERIFIED")
        self.assertEqual(report["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(report["input_rows"], 2)
        text = " ".join(report["findings"])
        for phrase in ("eligible fees", "independent payout", "wallet advances",
                       "shipment status", "settlement month", "store order ledger"):
            self.assertIn(phrase, text)
        self.assertNotIn("DEMO-", json.dumps(report))
        self.assertNotIn("totals", report)

    def test_allocation_is_not_payment_evidence(self):
        # Independent synthetic fragment, no third-party worksheet rows.
        result = self.check(b"other_adjustment_pkr,deductions_pkr,actual_allocated_receipt_pkr,Extra\n"
                            b"12,32,450,SYNTHETIC\n")
        findings = " ".join(result["findings"])
        self.assertEqual(result["status"], "needs_evidence")
        for phrase in ("allocated receipt", "prior adjustment", "independent payout", "order ledger"):
            self.assertIn(phrase, findings)
        self.assertNotIn("SYNTHETIC", str(result))

    def test_auth(self):
        self.request({}, "/readiness", 403, self.headers | {"Origin": "null"})
        self.request({}, "/readiness", 403, self.headers | {"X-Session": "bad"})

    def test_untrusted_labels_and_lines(self):
        raw = b'<script>SECRET</script>,Value\n"SECRET\nNOTE",=SECRET\n\nother,\n\n'
        report = self.check(raw)
        self.assertEqual([flag["end_line"] for flag in report["flags"]], [3, 4, 5])
        self.assertEqual(report["ignored_trailing_empty_rows"], 1)
        self.assertNotIn("SECRET", json.dumps(report))

    def test_canonical_still_insufficient(self):
        for role in ("orders", "lines", "payouts"):
            report = self.check(Path(f"fixtures/settlement/{role}.csv").read_bytes())
            self.assertEqual(report["profile"], "Exact canonical header: " + role)
            self.assertEqual(report["status"], "needs_evidence")

    def test_empty_and_ambiguous(self):
        self.assertIn("No data", self.check(b"a,b\n")["findings"][0])
        for raw in (b"", b"x,x\n", b"a,b\n\xff", b'a,b\n"oops', b"a;b\n", b"a,b\n" * 10002):
            self.check(raw, 400)
        self.check(b"a,b\n", 400, type="xlsx")
        self.check(b"a,b\n", 400, encoding="utf-7")

    def test_explicit_locale(self):
        report = self.check("État;Note\nOK;PRIVÉ".encode("cp1252"),
                            encoding="cp1252", delimiter="semicolon")
        self.assertEqual(report["input_rows"], 1)
        self.assertNotIn("PRIV", str(report))

    def test_no_provider_detection_from_partial_match(self):
        report = self.check(b"ORDER ID,AWB NUMBER,STATUS\nA,A,remitted")
        self.assertIn("Custom", report["profile"])
        self.assertIn("waybill", " ".join(report["findings"]))


class LabCLI(unittest.TestCase):
    def test_read_only(self):
        source = ROOT / "waybills.csv"
        before = source.read_bytes()
        run = subprocess.run([sys.executable, "scripts/readiness.py", source,
                              "--encoding", "utf-8-sig", "--delimiter", "comma"], capture_output=True)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(json.loads(run.stdout)["status"], "needs_evidence")
        self.assertEqual(before, source.read_bytes())

    def test_synthetic_pkr(self):
        args = [sys.executable, "scripts/import_net.py", "--period", "2026-01",
                "--currency", "PKR", "--config", "fixtures/net-import/mapping.json",
                "--coverage", "complete", "--basis", "gross-to-net",
                "--deductions", "eligible-fees-and-courier-refunds"]
        for role in ("orders", "lines", "payouts"):
            args.extend(["--" + role, ROOT / (role + ".csv")])
        with tempfile.TemporaryDirectory() as temp:
            preview = Path(temp) / "preview"
            out = Path(temp) / "out"
            subprocess.run(args + ["--out-dir", preview], check=True, capture_output=True)
            self.assertFalse((preview / "settlement.json").exists())
            report = json.loads((preview / "import.json").read_bytes())
            subprocess.run(args + ["--out-dir", out, "--confirm", report["confirmation"]],
                           check=True, capture_output=True)
            result = json.loads((out / "settlement.json").read_bytes())
            self.assertEqual(result["assumptions"]["currency"], "PKR")
            self.assertEqual(result["batches"]["LAB-BATCH"], dict(
                delivered_face="4000.00", collection="4000.00", eligible_fee="400.00",
                courier_paid_refund="0.00", expected_net="3600.00", paid="3450.00",
                outstanding="150.00", overpayment="0.00"))
