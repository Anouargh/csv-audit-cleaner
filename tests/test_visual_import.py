"""Synthetic checks through the same authenticated HTTP endpoints as the editor."""
import hashlib
import json
from pathlib import Path

from test_ui import LocalServer, upload


ROOT = Path("fixtures/net-import")


class VisualImportTests(LocalServer):
    def setUp(self):
        self.cfg = json.loads((ROOT / "mapping.json").read_bytes())
        self.raw = (ROOT / "wide.csv").read_bytes()
        detail = self.cfg["lines"]
        detail.pop("kind")
        detail.update(layout="wide", columns={
            "event_id": "Shipment entry", "batch_id": "Run", "order_id": "Store ref",
            "period": "Month", "status": "Posted", "collection": "Gross",
            "eligible_fee": "Fee", "courier_paid_refund": "Refund", "currency": "CCY"})
        self.data = dict(mode="import", currency="MAD", period="2026-01",
                         coverage="complete", confirmed=True, deductions=True)

    def inspect(self, raw, **options):
        return upload(raw) | {"encoding": "utf-8-sig", "delimiter": ","} | options

    def run_import(self, confirm=None):
        files = {s: upload((ROOT / (s + ".csv")).read_bytes()) for s in ("orders", "payouts")}
        files["lines"] = upload(self.raw)
        files["config"] = upload(json.dumps(self.cfg).encode(), "json")
        return self.request(dict(self.data, files=files, confirm=confirm))["reports"]

    def blocked(self, confirm=None):
        reports = self.run_import(confirm)
        self.assertEqual(set(reports), {"import.json", "sources.json", "exceptions.txt"})
        self.assertEqual(json.loads(reports["import.json"])["status"], "provisional")

    def test_header_privacy_and_auth(self):
        item = self.inspect(b'<b>Label</b>,B,C,D,E\nSECRET,yes,Cash,1,2')
        self.request(item, "/inspect", 403, self.headers | {"X-Session": "wrong"})
        self.request(item, "/inspect", 403, self.headers | {"Origin": "null"})
        result = self.request(item, "/inspect")
        self.assertEqual(result, {"headers": ["<b>Label</b>", "B", "C", "D", "E"]})
        item["categories"] = {"status": 1, "kind": 2}
        self.assertEqual(self.request(item, "/inspect"), {"values": {"status": ["yes"], "kind": ["Cash"]}})

    def test_category_limits(self):
        item = self.inspect(self.raw)
        for indexes in ({"other": 0}, {"status": -1}, {"status": 1, "kind": 1}, {"status": True}):
            self.request(item | {"categories": indexes}, "/inspect", 400)
        many = b"A,B,C,D,E\n" + b"".join(f"{n},1,2,3,4\n".encode() for n in range(33))
        self.request(self.inspect(many, categories={"status": 0}), "/inspect", 400)

    def test_reject_duplicate_headers(self):
        self.request(self.inspect(b"A,B,A,C,D\n"), "/inspect", 400)

    def test_explicit_encoding(self):
        item = self.inspect("A;B;C;D;État\n".encode("cp1252"), encoding="cp1252", delimiter=";")
        self.assertEqual(self.request(item, "/inspect")["headers"][-1], "État")
        self.request(item | {"encoding": "utf-8-sig"}, "/inspect", 400)

    def test_wide_parity_and_lineage(self):
        self.raw = self.raw.replace(b"Waybill", b"<b>Private</b>").replace(b"AW1", b'"SECRET\nNOTE"')
        self.cfg["lines"]["ignore"] = ["<b>Private</b>"]
        preview = self.run_import()
        self.assertEqual(set(preview), {"import.json", "sources.json"})
        info = json.loads(preview["import.json"])
        meta = info["sources"]["lines"]
        self.assertEqual(meta["sha256"], hashlib.sha256(self.raw).hexdigest())
        record = meta["records"][0]
        self.assertEqual(record["source_end_line"], 3)
        self.assertEqual(record["id"], "W01")
        self.assertEqual([(e["id"], e["canonical_line"]) for e in record["events"]],
                         [("C:W01", 2), ("F:W01", 3), ("R:W01", 4)])
        reports = self.run_import(info["confirmation"])
        for private in ("SECRET", "Private"):
            self.assertNotIn(private, json.dumps(reports))
        result = json.loads(reports["settlement.json"])
        self.assertEqual(result["batches"]["B01"]["outstanding"], "30.00")
        self.assertEqual(meta["staged_sha256"], result["inputs"]["lines"]["sha256"])

    def test_zero_evidence(self):
        self.raw = self.raw.replace(b"30.00,40.00", b"0,0.00")
        preview = json.loads(self.run_import()["import.json"])
        row = preview["sources"]["lines"]["records"][0]
        self.assertEqual((row["eligible_fee"], row["courier_paid_refund"]), ("0.00", "0.00"))
        self.assertEqual(len(row["events"]), 1)
        result = self.run_import(preview["confirmation"])
        self.assertEqual(json.loads(result["settlement.json"])["batches"]["B01"]["expected_net"], "300.00")

    def test_invalid_money(self):
        raw = self.raw
        for value in (b"", b"-1", b"3.000", b'"30,00"', b"none", b"=0"):
            with self.subTest(value=value):
                self.raw = raw.replace(b"30.00", value)
                self.blocked()

    def test_partial_and_cross_month(self):
        raw = self.raw
        self.raw = raw.replace(b"300.00", b"299.99")
        self.blocked()
        self.raw = raw.replace(b"2026-01", b"2025-12")
        self.blocked()

    def test_repeat_and_long_key(self):
        raw = self.raw
        self.raw += self.raw.splitlines(keepends=True)[1]
        self.blocked()
        self.raw = raw.replace(b"W01", b"A" * 127)
        self.blocked()

    def test_stale_saved_settings(self):
        token = json.loads(self.run_import()["import.json"])["confirmation"]
        self.cfg["lines"]["encoding"] = "cp1252"
        self.blocked(token)

    def test_duplicate_mapping(self):
        self.cfg["lines"]["columns"]["eligible_fee"] = "Gross"
        self.blocked()

    def test_missing_refund_column(self):
        self.cfg["lines"]["columns"].pop("courier_paid_refund")
        self.blocked()
