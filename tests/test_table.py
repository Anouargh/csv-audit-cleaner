"""Synthetic positioned text. Deliberately separate cells with proportional fonts."""
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import invoice

try:
    import pypdf
    from reportlab.pdfgen.canvas import Canvas
    enabled = pypdf.__version__ == "6.21.4"
except ImportError:
    enabled = False


def build(change=None, encrypt=None):
    data = io.BytesIO()
    pdf = Canvas(data, pagesize=(792, 612), invariant=True, encrypt=encrypt)
    rows = [
        [("0001", "CANARY Wide Label", "North East", "Delivered", "120.50", "7.25"),
         ("PK-29", "Demo Unit II", "West", "Delivered", "39.51", "2.01")],
        [("0003", "Example Group W", "South", "Delivered", "80.00", "3.75"),
         ("0004", "Tall Thin I", "East", "Delivered", "15.99", "0.00")],
    ]
    for page, records in enumerate(rows, 1):
        cells = [(32, 564, "Delivery invoice / Facture de livraison"), (32, 530, "Currency EUR"),
                 (337, 530, "Month 2031-07"), (32, 32, "Delivery report / Rapport"),
                 (670, 32, f"Page {page}/2")]
        for y, values in [(490, ["Shipment", "Customer / Client", "Zone", "Status", "COD", "Fee"]),
                          (460, records[0]), (435, records[1])]:
            cells.extend((x, y, v) for x, v in zip((32, 137, 337, 450, 555, 670), values))
        if page == 2:
            for y, label, amount in [(124, "Gross COD", "256.00"), (98, "Delivery fees", "13.01"),
                                     (72, "Expected net", "242.99")]:
                cells.extend([(450, y, label), (670, y, amount)])
        for x, y, value in change(page, cells) if change else cells:
            pdf.setFont("Helvetica-Bold" if y in (564, 490, 72) else "Helvetica", 15 if y == 564 else 10)
            pdf.drawString(x, y, value)
        pdf.showPage()
    pdf.save()
    return data.getvalue()


def check(raw):
    return invoice.inspect(raw, "table", "dot", "EUR", "2031-07")


@unittest.skipUnless(enabled, "Requires pypdf==6.21.4 and reportlab")
class Table(unittest.TestCase):
    def reject(self, raw):
        result = check(raw)
        self.assertEqual(result["status"], "incomplete")
        self.assertNotIn("minor_units", result)
        self.assertNotIn("CANARY", json.dumps(result))

    def replace(self, old, new):
        return build(lambda p, cells: [(x, y, new if text == old else text) for x, y, text in cells])

    def test_spatial(self):
        path = ROOT/"fixtures/invoice/table.pdf"
        raw = path.read_bytes()
        reader = pypdf.PdfReader(io.BytesIO(raw))
        self.assertEqual(len(reader.pages), 2)
        for page in reader.pages:
            self.assertNotIn("|", page.extract_text())
            self.assertGreater(page.get_contents().get_data().count(b" Tj"), 20)
        r = check(raw)
        self.assertEqual(r["status"], "matched")
        self.assertEqual(r["rows"], 4)
        self.assertEqual(r["minor_units"]["expected_net"]["computed"], 24299)
        self.assertEqual(r["pages"][1]["last_y"], 435)
        self.assertEqual(r["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        for private in ("CANARY", "North East", "PK-29", "Tall Thin"):
            self.assertNotIn(private, json.dumps(r))
        self.assertEqual(invoice.inspect(raw, "en", "dot", "EUR", "2031-07")["status"], "incomplete")

    def test_totals(self):
        r = check(self.replace("242.99", "243.00"))
        self.assertEqual(r["status"], "discrepancy")
        self.assertEqual(r["minor_units"]["expected_net"]["printed_minus_computed"], 1)
        for label in ("Gross COD", "Expected net", "13.01"):
            self.reject(build(lambda p, cells: [c for c in cells if c[2] != label]))
        self.reject(build(lambda p, cells: cells + [(670, 72, "242.99")] if p == 2 else cells))

    def test_shifts(self):
        for column in (32, 137, 337, 450, 555, 670):
            self.reject(build(lambda p, cells: [(x+1 if x == column and y == 435 else x, y, t)
                                                for x, y, t in cells]))

    def test_extra(self):
        for cell in ((137, 420, "Wrapped CANARY"), (555, 460, "120.50"),
                     (450, 410, "Refund"), (32, 89, "Adjustment")):
            self.reject(build(lambda p, cells: cells + [cell]))

    def test_labels(self):
        for old, new in (("Fee", "Tax"), ("Page 2/2", "Page 1/2"), ("Expected net", "Paid"),
                         ("Delivered", "Returned"), ("0003", "0001"), ("East", "CANARY"*5)):
            self.reject(self.replace(old, new))

    def test_unreadable(self):
        self.reject(build(encrypt="synthetic"))
        self.reject(build(lambda p, cells: []))
        self.reject(build()[:-18])

    def test_page_two_shift_does_not_reuse_previous_line(self):
        raw = build(lambda page, cells: [
            (671 if page == 2 and (x, y) == (670, 435) else x, y, value)
            for x, y, value in cells])
        result = check(raw)
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(result["page"], 2)
        self.assertNotIn("line", result)
        self.assertNotIn("minor_units", result)
