import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class SettlementTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copytree("fixtures/settlement", self.root, dirs_exist_ok=True)
        self.paths = {s: self.root / (s + ".csv") for s in ("orders", "lines", "payouts")}
        self.output = self.root / "result"

    def append(self, name, text):
        with self.paths[name].open("a", encoding="utf8") as f:
            f.write(text + "\n")

    def payouts(self, *rows):
        path = self.paths["payouts"]
        path.write_text("\n".join([path.read_text().splitlines()[0], *rows]) + "\n")

    def invoke(self, code=2, coverage="complete"):
        before = {k: p.read_bytes() for k, p in self.paths.items()}
        args = [sys.executable, "scripts/settle_cod.py", "--period", "2026-01",
                "--basis", "gross-to-net", "--deductions", "eligible-fees-and-courier-refunds",
                "--coverage", coverage, "--currency", "MAD", "--out-dir", self.output]
        for key, path in self.paths.items():
            args.extend(["--" + key, path])
        proc = subprocess.run(args, capture_output=True, text=True)
        self.assertEqual(proc.returncode, code, proc.stderr)
        self.assertEqual(before, {k: p.read_bytes() for k, p in self.paths.items()})
        if code == 1:
            return
        report = json.loads((self.output / "settlement.json").read_bytes())
        self.assertEqual(report["status"], "provisional" if code else "complete_within_contract")
        for key, data in before.items():
            self.assertEqual(report["inputs"][key]["sha256"], hashlib.sha256(data).hexdigest())
        return report

    def test_example(self):
        report = self.invoke(0)
        self.assertEqual(report["valid_order_faces"]["refused_face"], "150.00")
        self.assertEqual(report["batches"]["B01"], dict(delivered_face="300.00",
            collection="300.00", eligible_fee="30.00", courier_paid_refund="40.00",
            expected_net="230.00", paid="200.00", outstanding="30.00", overpayment="0.00"))

    def test_split_replay(self):
        self.payouts("P1,B01,2026-01,100.01,MAD", "P2,B01,2026-01,99.99,MAD",
                     "P2,B01,2026-01,99.99,MAD")
        self.append("lines", "L2,B01,0001,2026-01,eligible_fee,30,MAD")
        report = self.invoke(0)
        self.assertEqual(report["compared_totals"]["outstanding"], "30.00")
        self.assertEqual(report["inputs"]["payouts"]["valid_sources"]["P2"]["lines"], [3, 4])

    def test_no_offset(self):
        self.append("orders", "0003,delivered,100,MAD")
        self.append("lines", "L4,B02,0003,2026-01,collection,100,MAD")
        self.payouts("P1,B01,2026-01,250,MAD", "P2,B02,2026-01,70,MAD")
        report = self.invoke()
        self.assertEqual(report["batches"]["B01"]["overpayment"], "20.00")
        self.assertEqual(report["batches"]["B02"]["outstanding"], "30.00")
        self.assertEqual(report["compared_totals"]["overpayment"], "20.00")
        self.assertEqual(report["compared_totals"]["outstanding"], "30.00")

    def test_empty_paid_complete(self):
        self.payouts()
        self.assertEqual(self.invoke(0)["compared_totals"]["outstanding"], "230.00")

    def test_empty_paid_incomplete(self):
        self.payouts()
        self.assertIsNone(self.invoke(2, "incomplete")["compared_totals"])

    def test_negative(self):
        self.append("lines", "L4,B01,0001,2026-01,eligible_fee,230.01,MAD")
        report = self.invoke()
        self.assertEqual(report["quarantined_batches"], ["B01"])
        self.assertEqual(report["issues"][0]["code"], "negative_expected_net")

    def test_cumulative_refund(self):
        self.append("lines", "L4,B01,0001,2026-01,courier_paid_refund,260.01,MAD")
        report = self.invoke()
        self.assertIn("over_refund", report["issues"][0]["reasons"])
        self.assertFalse(report["batches"])

    def test_wrong_period(self):
        self.append("lines", "L4,B01,0001,2025-12,courier_paid_refund,10,MAD")
        self.assertIn("outside_period", self.invoke()["issues"][0]["reasons"])

    def test_invalid_payout_twin(self):
        self.append("payouts", "P1,B02,2026-01,10,EUR")
        self.assertEqual(self.invoke()["quarantined_batches"], ["B01", "B02"])

    def test_line_conflict(self):
        self.append("lines", "L2,B01,0001,2026-01,eligible_fee,31,MAD")
        self.assertFalse(self.invoke()["batches"])

    def test_invalid_line_twin(self):
        self.append("lines", "L1,B02,0001,2026-01,collection,0,MAD")
        self.assertEqual(self.invoke()["quarantined_batches"], ["B01", "B02"])

    def test_payout_conflict(self):
        self.append("payouts", "P1,B01,2026-01,201,MAD")
        self.assertIsNone(self.invoke()["compared_totals"])

    def test_order_twin(self):
        self.append("orders", "0001,unknown,300,MAD")
        self.assertFalse(self.invoke()["batches"])

    def test_unknown_batch(self):
        self.append("payouts", "P2,B02,2026-01,5,MAD")
        report = self.invoke()
        self.assertEqual(report["quarantined_batches"], ["B02"])
        self.assertEqual(report["compared_totals"]["paid"], "200.00")

    def test_unknown_order(self):
        self.append("lines", "L4,B01,999,2026-01,collection,100,MAD")
        self.assertFalse(self.invoke()["batches"])

    def test_unsupported_refund(self):
        self.append("lines", "L4,B01,0001,2026-01,merchant_refund,10,MAD")
        self.assertFalse(self.invoke()["batches"])

    def test_multiple_batches(self):
        self.append("lines", "L4,B02,0001,2026-01,collection,300,MAD")
        self.assertEqual(self.invoke()["quarantined_batches"], ["B01", "B02"])

    def test_incomplete_collections(self):
        self.append("orders", "0003,delivered,10,MAD")
        self.assertEqual(self.invoke()["issues"][0]["code"], "missing_collection")

    def test_malformed_private(self):
        self.append("lines", '"=SYNTHETIC\nPRIVATE",B01,0001,2026-01,collection,10,MAD,PRIVATE')
        report = self.invoke()
        self.assertNotIn("PRIVATE", json.dumps(report))
        self.assertEqual(report["issues"][0]["line"], 6)
        self.assertFalse(report["batches"])

    def test_no_overwrite(self):
        self.output.mkdir()
        self.invoke(1)
        self.assertFalse(list(self.output.iterdir()))

    def test_bad_file(self):
        self.paths["lines"].write_bytes(b"\xff")
        self.invoke(1)
        self.assertFalse(self.output.exists())

    def test_split_collections_multiple_orders(self):
        path = self.paths["lines"]
        path.write_text(path.read_text().replace("300.00", "299.99"))
        self.append("lines", "L4,B01,0001,2026-01,collection,0.01,MAD")
        self.append("orders", "0003,delivered,10,MAD")
        self.append("lines", "L5,B01,0003,2026-01,collection,10,MAD")
        self.assertEqual(self.invoke(0)["batches"]["B01"]["expected_net"], "240.00")

    def test_zero_net(self):
        self.append("lines", "L4,B01,0001,2026-01,eligible_fee,230,MAD")
        self.payouts()
        self.assertEqual(self.invoke(0)["compared_totals"]["expected_net"], "0.00")

    def test_unallocated_invalid_event(self):
        self.append("payouts", "P2")
        self.assertIsNone(self.invoke()["compared_totals"])

    def test_refused_deduction(self):
        self.append("lines", "L4,B01,0002,2026-01,eligible_fee,10,MAD")
        self.assertFalse(self.invoke()["batches"])

    def test_mixed_currency(self):
        self.append("lines", "L4,B01,0001,2026-01,eligible_fee,10,EUR")
        self.assertFalse(self.invoke()["batches"])
