import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class MappingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.orders = self.root / "orders"
        self.orders.write_bytes(Path("fixtures/export-orders.csv").read_bytes())
        self.pay = Path("fixtures/export-payments.tsv")
        self.config = json.loads(Path("fixtures/mapping.json").read_bytes())
        self.out = self.root / "preview"

    def invoke(self, code):
        config = self.root / "mapping"
        config.write_text(self.config if isinstance(self.config, str) else json.dumps(self.config))
        before = self.orders.read_bytes()
        proc = subprocess.run([sys.executable, "scripts/map_cod.py", "--config", config,
                               "--orders", self.orders, "--remittances", self.pay,
                               "--out-dir", self.out], capture_output=True, text=True)
        self.assertEqual(proc.returncode, code, proc.stderr)
        self.assertEqual(self.orders.read_bytes(), before)
        if code == 1:
            self.assertFalse((self.out / "preview.json").exists())
            return
        result = json.loads((self.out / "preview.json").read_bytes())
        self.assertEqual(result["sources"]["orders"]["sha256"], hashlib.sha256(before).hexdigest())
        self.assertEqual((self.out / "orders.csv").exists(), code == 0)
        return result

    def append(self, row):
        with self.orders.open("a", encoding="utf-8") as stream:
            stream.write(row + "\n")

    def test_demo(self):
        result = self.invoke(0)
        self.assertEqual(result["preview_audit"]["totals"]["remitted"], "200.10")
        self.assertIn("001,0001,200.10,MAD", (self.out / "remittances.csv").read_text())

    def test_comma_and_multiline(self):
        self.config["orders"]["delimiter"] = ","
        self.orders.write_text('Commande,État,Montant,Devise,Note\n0001,Livré,"200,10",MAD,"a\nb"\n')
        row = self.invoke(0)["sources"]["orders"]["records"][0]
        self.assertEqual(row, dict(source_end_line=3, preview_line=2, accepted_id="0001"))

    def test_duplicate(self):
        self.append("0001;Livré;200,1;MAD")
        result = self.invoke(0)
        self.assertEqual(result["sources"]["orders"]["accepted_rows"], 3)
        self.assertEqual(result["preview_audit"]["totals"]["delivered"], "200.10")

    def test_conflict(self):
        self.append("0001;Livré;200,11;MAD")
        result = self.invoke(2)
        self.assertEqual(result["sources"]["orders"]["rejected_rows"], 2)
        self.assertEqual(result["preview_audit"]["totals"]["remitted"], "0.00")

    def test_short_shared_id(self):
        self.append("0001")
        self.assertEqual(self.invoke(2)["sources"]["orders"]["accepted_rows"], 1)

    def test_rejections(self):
        for row in ["3;Livré;1.20;MAD", "4;Livré;1,000;MAD", "5;?;1;MAD",
                    "6;Livré;1;EUR", "=1+1;Livré;1;MAD"]:
            self.append(row)
        source = self.invoke(2)["sources"]["orders"]
        self.assertEqual(source["rejected_rows"], 5)
        self.assertTrue(source["records"][-1]["rejected"])
        self.assertNotIn("=1+1", (self.out / "preview.json").read_text())

    def test_max_amount(self):
        self.append("3;Livré;999999999999,99;MAD")
        self.assertEqual(self.invoke(0)["preview_audit"]["totals"]["delivered"], "1000000000200.09")

    def test_bad_config(self):
        for key in list(self.config):
            value = self.config.pop(key)
            self.invoke(1)
            self.config[key] = value
        self.config["basis"] = "net"
        self.invoke(1)

    def test_duplicate_json(self):
        self.config = '{"currency":"EUR",' + json.dumps(self.config)[1:]
        self.invoke(1)

    def test_columns(self):
        for name in ["Commande", "missing"]:
            self.config["orders"]["columns"]["amount"] = name
            self.invoke(1)

    def test_fatal_input(self):
        for data in [b'\xff', 'Commande;État;Montant;Devise;Commande'.encode()]:
            self.orders.write_bytes(data)
            self.invoke(1)

    def test_broken_quote(self):
        self.append('"unterminated')
        self.invoke(1)

    def test_existing_directory(self):
        self.out.mkdir()
        self.invoke(1)

    def test_invalid_event_twin(self):
        data = self.pay.read_bytes() + b"001\t0001\t200,10\tMAD\n"
        self.pay = self.root / "events"
        self.pay.write_bytes(data)
        result = self.invoke(2)
        self.assertEqual(self.pay.read_bytes(), data)
        self.assertEqual(result["sources"]["remittances"]["rejected_rows"], 2)
        self.assertEqual(result["preview_audit"]["totals"]["remitted"], "0.00")
        self.assertFalse((self.out / "remittances.csv").exists())

    def test_ignored_fields_stay_private_across_quarantine(self):
        marker = "SYNTHETIC-MOCK-PII-NEVER-COPY"
        self.orders.write_text(
            "Commande;État;Montant;Devise;Note\n"
            f"0001;Livré;200,10;MAD;{marker}-twin\n"
            f'0001;Unknown;200,10;MAD;"line one\n{marker}-invalid"\n'
            f"0002;Refusé;150;MAD;{marker}-accepted\n", encoding="utf-8")
        result = self.invoke(2)
        self.assertNotIn(marker, json.dumps(result))
        source = result["sources"]["orders"]
        self.assertNotIn("Note", source["header"])
        self.assertEqual((source["accepted_rows"], source["rejected_rows"]), (1, 2))
        self.assertEqual(source["records"][1],
                         dict(source_end_line=4, preview_line=3, rejected=True))
        issues = result["preview_audit"]["issues"]
        self.assertTrue(any(i.get("line") == 3 and "invalid_status" in i.get("reasons", [])
                            for i in issues))
        self.assertIn(dict(source="orders", id="0001", lines=[2, 3],
                           code="quarantined_id"), issues)
