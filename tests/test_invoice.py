import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import invoice

PAGES = [
    ["EUR|2031-07|1/2", "Shipment|Customer|Status|COD|Delivery fee",
     "0007|PRIVATE-CANARY|Delivered|81.09|4.99"],
    ["EUR|2031-07|2/2", "Shipment|Customer|Status|COD|Delivery fee",
     "0008|PRIVATE-CANARY|Delivered|24.94|2.05",
     "Gross|106.03", "Fees|7.04", "Expected net|98.99"],
]


def build(pages=PAGES, encrypted=False, link=False):
    from reportlab.pdfgen.canvas import Canvas
    buf = io.BytesIO()
    c = Canvas(buf, pagesize=(650, 250), invariant=True, encrypt="synthetic" if encrypted else None)
    for lines in pages:
        for i, line in enumerate(lines):
            c.setFont("Helvetica-Bold" if i < 2 else "Courier", 11)
            c.drawString(24, 220-i*29, line)
        if link:
            c.linkURL("https://example.invalid", (0, 0, 30, 30))
        c.showPage()
    c.save()
    return buf.getvalue()


def check(data, layout="en", decimal="dot"):
    return invoice.inspect(data, layout, decimal, "EUR", "2031-07")


try:
    import reportlab
    import pypdf
    enabled = pypdf.__version__ == "6.21.4"
except ImportError:
    enabled = False


class Limits(unittest.TestCase):
    def test_declarations(self):
        for code, period in [("JPY", "2031-07"), ("EUR", "2031-13")]:
            with self.assertRaises(ValueError):
                invoice.inspect(b"x", "en", "dot", code, period)

    def test_size(self):
        for raw in (b"", b"x" * (invoice.LIMIT+1)):
            with self.assertRaises(ValueError):
                check(raw)

    def test_private_error(self):
        result = subprocess.run([sys.executable, str(ROOT/"scripts/invoice.py"), "--PRIVATE-CANARY"],
                                capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn(b"CANARY", result.stderr + result.stdout)

    def test_missing_parser(self):
        result = subprocess.run([sys.executable, "-I", "-S", str(ROOT/"scripts/invoice.py"),
                                 "--worker", "en", "dot", "EUR", "2031-07"],
                                input=b"secret", capture_output=True)
        self.assertIn(b"Install pypdf", result.stdout)
        self.assertFalse(result.stderr)


@unittest.skipUnless(enabled, "PDF tests require pypdf==6.21.4 and reportlab")
class Invoice(unittest.TestCase):
    def reject(self, raw):
        result = check(raw)
        self.assertEqual(result["status"], "incomplete")
        self.assertNotIn("minor_units", result)
        self.assertNotIn("CANARY", json.dumps(result))
        self.assertTrue(result["evidence_needed"])

    def change(self, old, new):
        return build([[s.replace(old, new) for s in page] for page in PAGES])

    def test_cli(self):
        path = ROOT/"fixtures/invoice/example.pdf"
        raw = path.read_bytes()
        cmd = [sys.executable, str(ROOT/"scripts/invoice.py"), str(path), "--layout", "en",
               "--currency", "EUR", "--period", "2031-07", "--full-deliveries", "--decimal", "dot"]
        proc = subprocess.run(cmd, capture_output=True, check=True)
        self.assertFalse(proc.stderr)
        self.assertNotIn(b"CANARY", proc.stdout)
        self.assertEqual(raw, path.read_bytes())
        result = json.loads(proc.stdout)
        self.assertEqual(result["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(result["pages"][1]["last_line"], 3)
        self.assertEqual(result["minor_units"]["expected_net"]["computed"], 9899)
        self.assertEqual(len(result["evidence_needed"]), 3)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"PRIVATE-CANARY.pdf"
            path.write_bytes(self.change("98.99", "98.98"))
            cmd[2] = str(path)
            proc = subprocess.run(cmd, capture_output=True)
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn(b"CANARY", proc.stdout + proc.stderr)
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_mismatches(self):
        for key, before, after in [("gross","106.03","106.02"), ("fees","7.04","7.03"),
                                   ("expected_net","98.99","98.98")]:
            report = check(self.change(before, after))
            self.assertEqual(report["status"], "discrepancy")
            self.assertEqual(report["minor_units"][key]["printed_minus_computed"], -1)

    def test_locale(self):
        pdf = build([["EUR|2031-07|1/1", invoice.LAYOUTS["fr"][0],
                      "001|PRIVATE-CANARY|Livre|1,10|0,09", "Brut|1,10", "Frais|0,09", "Net attendu|1,01"]])
        self.assertEqual(check(pdf, "fr", "comma")["status"], "matched")
        self.reject(pdf)

    def test_bad_amounts(self):
        for amount in ("81", "81.0", "81.090", "81,09", "-1.00", "0.00", "1,081.09", "", "=1+2"):
            self.reject(self.change("81.09", amount))

    def test_missing_or_extra(self):
        for lines in (PAGES[1][:-1], PAGES[1][:3]+["Tax|1.00"]+PAGES[1][3:],
                      PAGES[1]+["Adjustment|1.00"], PAGES[1][1:]):
            self.reject(build([PAGES[0], lines]))

    def test_duplicates(self):
        self.reject(build([PAGES[0], PAGES[0]]))
        self.reject(self.change("0008", "0007"))
        self.reject(build([PAGES[0]+PAGES[0][-1:], PAGES[1]]))

    def test_ambiguous(self):
        for old, new in [("COD", "Paid"), ("Delivered", "Partial"), ("0008", "+8"),
                         ("EUR", "USD"), ("2031-07", "2031-08"), ("CANARY", "X|Y"),
                         ("Fees", "Adjustment"), ("4.99", "99.99")]:
            self.reject(self.change(old, new))

    def test_unsupported(self):
        for raw in (build(encrypted=True), build(link=True), build([[]]), build([["x"]]*21),
                    b"%PDF-PRIVATE-CANARY%%EOF", build()[:-20]):
            self.reject(raw)

    def test_active_content(self):
        for kind in ("attachment", "script"):
            writer = pypdf.PdfWriter(clone_from=io.BytesIO(build()))
            if kind == "attachment":
                writer.add_attachment("PRIVATE-CANARY.txt", b"PRIVATE-CANARY")
            else:
                writer.add_open_action(pypdf.actions.JavaScript("/* PRIVATE-CANARY */"))
            output = io.BytesIO()
            writer.write(output)
            self.reject(output.getvalue())

    def test_image_only(self):
        from reportlab.pdfgen.canvas import Canvas
        from PIL import Image
        buf = io.BytesIO()
        canvas = Canvas(buf)
        canvas.drawInlineImage(Image.new("RGB", (20, 20)), 50, 50)
        canvas.save()
        self.reject(buf.getvalue())

    def test_row_limit(self):
        from unittest.mock import patch
        lines = PAGES[0][:2] + [f"{i}|X|Delivered|1.00|0.00" for i in range(1001)]
        with patch.object(invoice, "read_pages", return_value=[(2, lines)]):
            result = invoice.calculate(b"", "en", "dot", "EUR", "2031-07")
        self.assertEqual(result["status"], "incomplete")
        self.assertIn("1,000", result["reason"])
