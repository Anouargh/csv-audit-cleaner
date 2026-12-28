import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from test_ui import LocalServer, upload


class NetImportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copytree("fixtures/net-import", self.root, dirs_exist_ok=True)
        self.config = self.root / "mapping.json"
        self.settings = json.loads(self.config.read_bytes())
        self.orders = self.root / "orders.csv"
        self.lines = self.root / "lines.csv"
        self.payouts = self.root / "payouts.csv"
        self.flags = ["--basis", "gross-to-net", "--deductions",
                      "eligible-fees-and-courier-refunds", "--coverage", "complete",
                      "--currency", "MAD", "--period", "2026-01"]

    def update(self, path, old, new):
        raw = path.read_bytes()
        self.assertIn(old, raw)
        path.write_bytes(raw.replace(old, new))

    def invoke(self, code=2, confirm=None):
        out = self.root / ("confirmed" if confirm else "preview")
        cmd = [sys.executable, "scripts/import_net.py", "--orders", self.orders,
               "--lines", self.lines, "--payouts", self.payouts, "--config", self.config,
               "--out-dir", out, *self.flags]
        if confirm:
            cmd.extend(["--confirm", confirm])
        before = {p: p.read_bytes() for p in (self.orders, self.lines, self.payouts, self.config)}
        proc = subprocess.run(cmd, capture_output=True)
        self.assertEqual(proc.returncode, code, proc.stderr)
        for path, raw in before.items():
            self.assertEqual(path.read_bytes(), raw)
        report = json.loads((out / "import.json").read_bytes())
        for path in (self.orders, self.lines, self.payouts):
            self.assertEqual(report["sources"][path.stem]["sha256"],
                             hashlib.sha256(before[path]).hexdigest())
        if code == 2:
            self.assertEqual(report["status"], "provisional")
            self.assertTrue((out / "exceptions.txt").is_file())
            self.assertNotIn("confirmation", report)
        if report["status"] != "confirmed":
            self.assertFalse(list(out.glob("*.csv")))
            self.assertFalse((out / "settlement.json").exists())
        return report

    def test_canonical_parity(self):
        preview = self.invoke(0)
        result = self.invoke(0, preview["confirmation"])
        self.assertEqual(result["status"], "confirmed")
        canonical = self.root / "canonical"
        args = [sys.executable, "scripts/settle_cod.py", *self.flags, "--out-dir", canonical]
        for role in ("orders", "lines", "payouts"):
            args.extend(["--" + role, f"fixtures/settlement/{role}.csv"])
        subprocess.run(args, capture_output=True, check=True)
        actual = json.loads((self.root / "confirmed/settlement.json").read_bytes())
        expected = json.loads((canonical / "settlement.json").read_bytes())
        self.assertEqual(actual["compared_totals"], expected["compared_totals"])
        self.assertEqual(actual["batches"], expected["batches"])
        self.assertEqual(actual["batches"]["B01"]["outstanding"], "30.00")
        for role, meta in result["sources"].items():
            self.assertEqual(meta["staged_sha256"], actual["inputs"][role]["sha256"])

    def test_changed_source_and_privacy(self):
        self.update(self.orders, b"Synthetic", b'"SECRET-NOTE\nPRIVATE"')
        report = self.invoke(0)
        self.assertEqual(report["sources"]["orders"]["records"][0]["source_end_line"], 3)
        self.assertNotIn("SECRET-NOTE", json.dumps(report))
        self.update(self.orders, b"PRIVATE", b"OTHER")
        self.invoke(2, report["confirmation"])

    def test_invalid_private(self):
        self.update(self.orders, b"Synthetic", b"SECRET-NOTE")
        self.update(self.orders, b"0001", b"=SECRET-ID")
        self.invoke()
        for path in (self.root / "preview").iterdir():
            self.assertNotIn(b"SECRET", path.read_bytes())

    def test_repeated_payout(self):
        self.payouts.write_bytes(self.payouts.read_bytes() + b"P1,B01,2026-01,Sent,200.00,MAD\n")
        self.assertIn("Repeated ID", self.invoke()["issues"][0])

    def test_conflict(self):
        self.lines.write_bytes(self.lines.read_bytes() + b"L1,B01,0001,2026-01,Cash,Y,100,MAD,AW1\n")
        self.invoke()

    def test_unknown_status(self):
        self.update(self.payouts, b"Sent", b"Scheduled")
        self.invoke()

    def test_unsupported_charge(self):
        self.update(self.lines, b"Service", b"Other")
        self.invoke()

    def test_missing_fee_value(self):
        self.update(self.lines, b"30.00", b"")
        self.invoke()

    def test_extra_column(self):
        self.update(self.lines, b"Waybill", b"Waybill,Tax")
        self.invoke()

    def test_wrong_currency(self):
        self.update(self.payouts, b"MAD", b"USD")
        self.invoke()

    def test_incomplete(self):
        self.flags[5] = "incomplete"
        self.invoke()

    def test_unmatched_batch(self):
        self.update(self.payouts, b"B01", b"B02")
        self.invoke()

    def test_mixed_locale(self):
        self.update(self.orders, b"300,00", b"300.00")
        self.invoke()

    def test_grouping(self):
        self.settings["orders"]["grouping"] = "."
        self.settings["lines"]["grouping"] = ","
        self.config.write_text(json.dumps(self.settings))
        self.update(self.orders, b"300,00", b"1.300,00")
        self.update(self.lines, b"300.00", b'"1,300.00"')
        self.assertEqual(self.invoke(0)["sources"]["orders"]["records"][0]["amount"], "1300.00")

    def test_ambiguous_separator(self):
        self.settings["orders"]["grouping"] = "."
        self.config.write_text(json.dumps(self.settings))
        self.update(self.orders, b"300,00", b"1.300")
        self.invoke()

    def test_duplicate_column(self):
        self.settings["orders"]["columns"]["amount"] = "CCY"
        self.config.write_text(json.dumps(self.settings))
        self.invoke()

    def test_duplicate_key(self):
        self.update(self.config, b'"orders":', b'"orders":{},"orders":')
        self.invoke()

    def test_legacy_and_bom(self):
        for role, path, label, codec in (("orders", self.orders, "Montant réglé", "cp1252"),
                                        ("lines", self.lines, "المبلغ", "cp1256")):
            self.settings[role]["encoding"] = codec
            self.settings[role]["columns"]["amount"] = label
            self.update(path, b"Value", label.encode(codec))
        self.config.write_text(json.dumps(self.settings))
        self.payouts.write_bytes(b"\xef\xbb\xbf" + self.payouts.read_bytes())
        self.invoke(0)

    def test_same_statement(self):
        self.payouts.write_bytes(self.lines.read_bytes())
        self.invoke()

    def test_missing_statement(self):
        self.payouts.write_bytes(self.payouts.read_bytes().splitlines()[0] + b"\n")
        self.invoke()

    def test_unknown_order_state(self):
        self.update(self.orders, b"Handed over", b"Returned")
        self.invoke()

    def test_unposted_line(self):
        self.update(self.lines, b",Y,", b",N,")
        self.invoke()

    def test_partial_collection(self):
        self.update(self.lines, b"300.00", b"200.00")
        self.invoke()

    def test_bad_grouping(self):
        self.settings["orders"]["grouping"] = "."
        self.config.write_text(json.dumps(self.settings))
        self.update(self.orders, b"300,00", b"3.00,00")
        self.invoke()

    def test_invalid_twin(self):
        self.lines.write_bytes(self.lines.read_bytes() + b"L1,B01,0001,2026-01,Cash,Y,,MAD,AW1\n")
        self.invoke()




class NetImportUI(LocalServer):
    def test_preview_confirm_and_stale(self):
        root = Path("fixtures/net-import")
        files = {name: upload((root / (name + ".csv")).read_bytes())
                 for name in ("orders", "lines", "payouts")}
        files["config"] = upload((root / "mapping.json").read_bytes(), "json")
        data = dict(mode="import", currency="MAD", period="2026-01", coverage="complete",
                    confirmed=True, deductions=True, files=files)
        preview = self.request(data)["reports"]
        self.assertEqual(set(preview), {"sources.json", "import.json"})
        data["confirm"] = json.loads(preview["import.json"])["confirmation"]
        result = self.request(data)["reports"]
        self.assertEqual(json.loads(result["settlement.json"])["batches"]["B01"]["paid"], "200.00")
        files["payouts"] = upload((root / "payouts.csv").read_bytes().replace(b"200.00", b"199.99"))
        rejected = self.request(data)["reports"]
        self.assertEqual(set(rejected), {"sources.json", "import.json", "exceptions.txt"})
