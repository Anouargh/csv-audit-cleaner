"""Exercise the actual loopback entry point and its optional Excel importer."""
import base64
import csv
import hashlib
from http.client import HTTPConnection
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from urllib.parse import urlsplit
from zipfile import ZipFile

try:
    import openpyxl
except ImportError:
    openpyxl = None


def upload(raw, kind="csv", sheet=None):
    return dict(data=base64.b64encode(raw).decode(), type=kind, sheet=sheet)


def gross():
    return dict(mode="gross", currency="MAD", confirmed=True,
                files={role: upload(Path("fixtures", role + ".csv").read_bytes())
                       for role in ("orders", "remittances")})


class LocalServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.start()

    @classmethod
    def start(cls, *flags):
        cls.process = subprocess.Popen([sys.executable, *flags, "scripts/local_ui.py"],
                                       stdout=subprocess.PIPE, text=True)
        cls.addClassCleanup(cls.process.stdout.close)
        cls.addClassCleanup(cls.process.wait, 5)
        cls.addClassCleanup(cls.process.terminate)
        cls.url = urlsplit(cls.process.stdout.readline().split()[1])
        assert cls.url.hostname == "127.0.0.1"
        cls.headers = {"Origin": "http://" + cls.url.netloc, "X-Session": cls.url.fragment,
                       "Content-Type": "application/json"}

    def request(self, data=None, path="/run", status=200, headers=None):
        client = HTTPConnection(self.url.netloc, timeout=10)
        try:
            client.request("GET" if data is None else "POST", path,
                           None if data is None else json.dumps(data), headers or self.headers)
            res = client.getresponse()
            body = res.read()
            self.assertEqual(res.status, status, body[:200])
            self.assertEqual(res.getheader("Cache-Control"), "no-store")
            return json.loads(body) if body and data is not None else body
        finally:
            client.close()


class UITests(LocalServer):
    def test_access(self):
        self.assertNotIn(self.url.fragment.encode(), self.request(path="/"))
        self.request(path="/../LICENSE", status=404)
        for changes in ({"Host": "elsewhere"}, {"Origin": "null"}, {"X-Session": "no"},
                        {"Content-Type": "text/plain"}):
            self.request({}, status=403, headers=self.headers | changes)
        self.request({}, status=413, headers=self.headers | {"Content-Length": "99999999"})

    def test_limits(self):
        self.request(upload(b"x" * (2 * 1024**2 + 1)), "/sheets", 400)

    def test_csv(self):
        result = self.request(gross())["reports"]
        self.assertEqual(json.loads(result["audit.json"])["totals"]["outstanding"], "300.00")
        self.assertIn("0001", result["ledger.csv"])

    def test_declarations(self):
        self.request(gross() | {"confirmed": False}, status=400)
        self.request(gross() | {"mode": "../../LICENSE"}, status=400)

    def test_mapping(self):
        data = gross() | {"mode": "mapped"}
        for role, file in (("orders", "export-orders.csv"), ("remittances", "export-payments.tsv"),
                           ("config", "mapping.json")):
            data["files"][role] = upload(Path("fixtures", file).read_bytes(),
                                         "json" if role == "config" else "csv")
        self.assertIn("preview.json", self.request(data)["reports"])
        self.request(data | {"currency": "EUR"}, status=400)

    def test_net(self):
        data = dict(mode="net", period="2026-01", coverage="complete", currency="MAD",
                    confirmed=True, deductions=True, files={
                        role: upload(Path("fixtures/settlement", role + ".csv").read_bytes())
                        for role in ("orders", "lines", "payouts")})
        self.request(data | {"deductions": False}, status=400)
        result = json.loads(self.request(data)["reports"]["settlement.json"])
        self.assertEqual(result["batches"]["B01"]["outstanding"], "30.00")
        data["coverage"] = "incomplete"
        result = json.loads(self.request(data)["reports"]["settlement.json"])
        self.assertEqual(result["status"], "provisional")
        self.assertFalse(result["batches"])


class WithoutExcel(LocalServer):
    @classmethod
    def setUpClass(cls):
        cls.start("-S")

    def test_missing_library(self):
        self.assertIn("openpyxl", self.request(upload(b"x"), "/sheets", 400)["error"])
        self.assertIn("ledger.csv", self.request(gross())["reports"])


@unittest.skipUnless(openpyxl and openpyxl.__version__ == "3.1.5", "optional Excel support")
class ExcelTests(LocalServer):
    def book(self, change=None):
        book = openpyxl.Workbook()
        sheet = book.create_sheet("Orders")
        for row in csv.reader(Path("fixtures/orders.csv").read_text().splitlines()):
            sheet.append(row)
        sheet["C2"] = 200
        if change:
            sheet[change[0]] = change[1]
        stream = io.BytesIO()
        book.save(stream)
        return stream.getvalue()

    def modified(self, replace=None, extra=None):
        output = io.BytesIO()
        with ZipFile(io.BytesIO(self.book())) as src, ZipFile(output, "w") as dst:
            for name in src.namelist():
                value = src.read(name)
                if replace and name == replace[0]:
                    self.assertIn(replace[1], value)
                    value = value.replace(*replace[1:])
                dst.writestr(name, value)
            if extra:
                for name, value in extra.items():
                    dst.writestr(name, value)
        return output.getvalue()

    def test_sheet_and_lineage(self):
        data = gross()
        raw = self.book()
        item = upload(raw, "xlsx")
        self.assertEqual(self.request(item, "/sheets")["sheets"], ["Sheet", "Orders"])
        data["files"]["orders"] = item
        self.request(data, status=400)
        item["sheet"] = "Orders"
        result = self.request(data)["reports"]
        source = json.loads(result["sources.json"])["orders"]
        audited = json.loads(result["audit.json"])["inputs"]["orders"]
        self.assertEqual(source["source_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(source["converted_csv_sha256"], audited["sha256"])
        self.assertEqual(source["worksheet"], "Orders")
        self.assertEqual(audited["accepted_sources"]["0001"]["lines"], [2])

    def test_cells(self):
        for cell in [("A2", 1), ("C2", 2.123), ("C2", "2,00"), ("A2", True),
                     ("C2", "=1+2"), ("C2", "#DIV/0!")]:
            data = gross()
            data["files"]["orders"] = upload(self.book(cell), "xlsx", "Orders")
            self.request(data, status=400)

    def test_active_content(self):
        for changes in [("xl/worksheets/sheet2.xml", b"<v>200</v>", b"<f>100+100</f><v>200</v>"),
                        ("xl/workbook.xml", b"<workbook ", b"<!DOCTYPE x><workbook "),
                        ("_rels/.rels", b"<Relationship ", b'<Relationship TargetMode="External" ')]:
            self.request(upload(self.modified(changes)), "/sheets", 400)
        for extra in [{"../test.xml": b"x"}, {"xl/vbaProject.bin": b"x"},
                      {"xl/embeddings/test.exe": b"x"}, {"xl/externalLinks/externalLink1.xml": b"x"},
                      {str(i): b"x" for i in range(65)}]:
            self.request(upload(self.modified(extra=extra)), "/sheets", 400)

    def test_hidden_column_ranges(self):
        for lo, hi, expected in [(1, 1, 400), (2, 3, 400), (4, 9, 400), (5, 9, 200)]:
            with self.subTest(first=lo, last=hi):
                cols = (f'<cols><col min="{lo}" max="{hi}" hidden="true"/>'
                        '<col min="1" max="4" hidden="0"/></cols><sheetData>')
                raw = self.modified(("xl/worksheets/sheet2.xml", b"<sheetData>", cols.encode()))
                data = gross()
                data["files"]["orders"] = upload(raw, "xlsx", "Orders")
                self.request(data, status=expected)
