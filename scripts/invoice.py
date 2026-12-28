"""Check arithmetic only on explicitly declared text invoice layouts."""
import argparse
import hashlib
import io
import json
import logging
from pathlib import Path
import re
import subprocess
import sys

LIMIT = 2 * 1024**2
CURRENCIES = "AUD BRL CAD CHF EGP EUR GBP INR MAD MXN NGN PKR SGD USD ZAR".split()
LAYOUTS = {
    "table": ("Shipment|Customer|Status|COD|Delivery fee", "Delivered",
              ("Gross COD", "Delivery fees", "Expected net")),
    "en": ("Shipment|Customer|Status|COD|Delivery fee", "Delivered",
           ("Gross", "Fees", "Expected net")),
    "fr": ("Envoi|Client|Statut|Montant|Frais de livraison", "Livre",
           ("Brut", "Frais", "Net attendu")),
}
CHECKLIST = [
    "Obtain independent orders with shipment IDs, statuses and face amounts.",
    "Request itemized evidence for deductions, returns and adjustments.",
    "Obtain independent recorded payouts and batch links. Verify bank credits separately.",
]


class Stop(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise Stop(reason)


def table_lines(cells, number, count):
    """Validate every occupied slot before discarding both private columns."""
    grid = {}
    for x, y, value, size in cells:
        row = grid.setdefault(y, {})
        require(x not in row and "|" not in value and value.strip() == value,
                "Duplicate, empty or ambiguous table cell.")
        row[x] = (value, size)

    def take(y, columns):
        row = grid.pop(y, {})
        require(sorted(row) == list(columns), "Missing, extra or shifted table cell.")
        values = []
        for x, right in zip(columns, (*columns[1:], 792)):
            value, size = row[x]
            require(x + len(value)*size <= right - 4, "Possible column overlap.")
            values.append(value)
        return values

    require(take(564, (32,)) == ["Delivery invoice / Facture de livraison"]
            and take(32, (32, 670)) == ["Delivery report / Rapport", f"Page {number}/{count}"],
            "Unexpected table title or page footer.")
    currency, period = take(530, (32, 337))
    require(currency.startswith("Currency ") and period.startswith("Month "),
            "Missing currency or month label.")
    columns = (32, 137, 337, 450, 555, 670)
    require(take(490, columns) == ["Shipment", "Customer / Client", "Zone", "Status", "COD", "Fee"],
            "Unexpected table headings.")
    lines = [f"{currency[9:]}|{period[6:]}|{number}/{count}", LAYOUTS["table"][0]]
    y = 460
    while y >= 160 and y in grid:
        ref, _, _, status, amount, fee = take(y, columns)
        lines.append("|".join((ref, "omitted", status, amount, fee)))
        y -= 25
    if number == count:
        for y in (124, 98, 72):
            lines.append("|".join(take(y, (450, 670))))
    require(not grid, "Unexpected text, wrapped row or unrecognized position.")
    return lines


def read_pages(raw, spatial, position):
    # Only the isolated worker imports the optional parser.
    import pypdf
    require(pypdf.__version__ == "6.21.4", "Install pypdf==6.21.4 for PDF checks.")
    require(raw.startswith(b"%PDF-") and raw.rstrip().endswith(b"%%EOF")
            and raw.count(b"%%EOF") == 1, "Invalid or revised PDF.")
    reader = pypdf.PdfReader(io.BytesIO(raw), strict=True)
    require(not reader.is_encrypted, "Encrypted PDF unsupported.")
    require(set(reader.root_object) <= {"/Type", "/Pages", "/PageMode", "/Lang"},
            "Unsupported catalog, actions or attachments.")
    count = len(reader.pages)
    require(1 <= count <= 20, "Expected 1–20 pages.")
    for number, page in enumerate(reader.pages, 1):
        # Page validation can fail before yielding any logical lines.
        position.clear()
        position["page"] = number
        require(set(page) <= {"/Type", "/Parent", "/MediaBox", "/Rotate", "/Contents",
                              "/Resources", "/Trans", "/CropBox"}
                and not page.rotation and not page.get("/Trans")
                and set(page["/Resources"]) <= {"/Font", "/ProcSet"},
                "Use plain text pages without links, images or actions.")
        stream = page.get_contents()
        require(stream is not None and len(stream.get_data()) <= 131072, "Missing or oversized page text.")
        # One visible text operation per line. Reject alternate render modes,
        # split cells, graphics, overlays and ambiguous extraction order.
        if spatial:
            require(list(page.mediabox) == [0, 0, 792, 612], "Unexpected table page size.")
        cells = []
        lines = []
        last = float(page.cropbox.top)
        pos = None
        size = None
        require(page.cropbox == page.mediabox, "Cropped page.")
        for args, op in stream.operations:
            require(op in b"BT ET Tf TL Tm Tj T* cm".split(), "Unsupported drawing or text layout.")
            if op == b"cm":
                require(args == [1, 0, 0, 1, 0, 0], "Transformed page.")
            elif op == b"Tf":
                size = args[1]
                font = page["/Resources"]["/Font"][args[0]]
                require(font["/Subtype"] == "/Type1" and font["/BaseFont"] in
                        ("/Helvetica", "/Helvetica-Bold", "/Courier") and
                        "/ToUnicode" not in font and "/FontDescriptor" not in font
                        and font.get("/Encoding", "/WinAnsiEncoding") == "/WinAnsiEncoding"
                        and 8 <= args[1] <= 16, "Unsupported font.")
            elif op == b"Tm":
                require(args[:4] == [1, 0, 0, 1], "Rotated or scaled text.")
                pos = args[4:]
            elif op == b"Tj":
                require(pos and page.cropbox.left <= pos[0] < page.cropbox.right
                        and page.cropbox.bottom <= pos[1] <= (page.cropbox.top if spatial else last - 16), "Ambiguous line placement.")
                line = args[0].original_bytes.decode("ascii")
                require(size and pos[0] + len(line)*size <= page.cropbox.right
                        and pos[1] >= page.cropbox.bottom + size, "Possible clipped text.")
                if spatial:
                    cells.append((*pos, line, size))
                last = pos[1]
                pos = None
                require(re.fullmatch(r"[ -~]{1,256}", line), "Unsupported text.")
                lines.append(line)
            elif op in (b"BT", b"ET", b"T*"):
                pos = None
        extracted = page.extract_text()
        if spatial:
            require(lines and extracted.split() == " ".join(lines).split(),
                    "Ambiguous or missing table text.")
            lines = table_lines(cells, number, count)
        else:
            require(lines and extracted.splitlines() == lines, "Ambiguous or missing text.")
        yield count, lines


def calculate(raw, layout, decimal, currency, period):
    header, delivered, labels = LAYOUTS[layout]
    mark = {"dot": ".", "comma": ","}[decimal]
    position = {}
    ids = set()
    gross = fees = 0
    pages = []

    def money(value):
        require(re.fullmatch(r"(0|[1-9][0-9]{0,9})" + re.escape(mark) + "[0-9]{2}", value),
                "Expected unsigned amounts with exactly two decimals and no grouping.")
        return int(value.replace(mark, ""))

    try:
        for number, (count, lines) in enumerate(read_pages(raw, layout == "table", position), 1):
            require(lines[:2] == [f"{currency}|{period}|{number}/{count}", header],
                    "Check currency, month, page sequence and column labels.")
            rows = lines[2:-3] if number == count else lines[2:]
            require(rows and len(ids) + len(rows) <= 1000, "Expected rows on every page, up to 1,000 total.")
            for index, row in enumerate(rows, 3):
                position["line"] = index
                fields = row.split("|")
                require(len(fields) == 5 and fields[1].strip() and fields[2] == delivered,
                        "Check columns and delivered status. Extra deductions unsupported.")
                key = fields[0]
                require(re.fullmatch("[A-Z0-9][A-Z0-9-]{0,39}", key) and key not in ids,
                        "Invalid or duplicate shipment reference.")
                ids.add(key)
                amount, fee = map(money, fields[3:])
                require(amount > 0 and fee <= amount, "Check full collection and fee.")
                gross += amount
                fees += fee
            pages.append({"page": number, "first_line": 3, "last_line": index})
            if layout == "table":
                pages[-1].update(first_y=460, last_y=460 - (index - 3)*25)
        printed = []
        for label, line in zip(labels, lines[-3:]):
            position["line"] += 1
            cells = line.split("|")
            require(len(cells) == 2 and cells[0] == label, "Missing or unexpected footer labels.")
            printed.append(money(cells[1]))
    except Stop as exc:
        return {"status": "incomplete", "reason": str(exc), **position}
    computed = [gross, fees, gross - fees]
    differences = [a - b for a, b in zip(printed, computed)]
    return {"status": "discrepancy" if any(differences) else "matched",
            "rows": len(ids), "pages": pages,
            "minor_units": {k: {"printed": p, "computed": c, "printed_minus_computed": d}
                            for k, p, c, d in zip(("gross", "fees", "expected_net"),
                                                  printed, computed, differences)}}


def worker():
    try:
        if sys.platform.startswith("linux"):
            import resource
            resource.setrlimit(resource.RLIMIT_AS, (384 << 20, 384 << 20))
        class RejectWarnings(logging.Handler):
            def emit(self, record):
                raise Stop("PDF parser warning. Request a clean export.")

        logger = logging.getLogger("pypdf")
        logger.addHandler(RejectWarnings())
        logger.setLevel(logging.WARNING)
        raw = sys.stdin.buffer.read(LIMIT + 1)
        require(len(raw) <= LIMIT, "PDF exceeds size limit.")
        result = calculate(raw, *sys.argv[2:])
    except ImportError:
        result = {"status": "incomplete", "reason": "Install pypdf==6.21.4 for PDF checks."}
    except Exception:
        result = {"status": "incomplete", "reason": "Unreadable or unsupported PDF."}
    print(json.dumps(result))


def inspect(raw, layout, decimal, currency, period):
    if not (0 < len(raw) <= LIMIT and layout in LAYOUTS and decimal in ("dot", "comma")
            and currency in CURRENCIES and re.fullmatch(r"[1-9][0-9]{3}-(0[1-9]|1[0-2])", period)):
        raise ValueError
    try:
        proc = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                               "--worker", layout, decimal, currency, period],
                              input=raw, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              check=True, timeout=8)
        result = json.loads(proc.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        result = {"status": "incomplete", "reason": "PDF worker failed or exceeded limits."}
    return dict(result, sha256=hashlib.sha256(raw).hexdigest(), layout=layout, decimal=decimal,
                currency=currency, period=period, scope="Document arithmetic only. Payment unverified.",
                evidence_needed=CHECKLIST)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "Check required declarations and file. See --help.\n")


def main():
    parser = Parser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--layout", required=True, choices=LAYOUTS, help="table for positioned columns, en/fr for pipe lines. See references/invoice.md")
    parser.add_argument("--decimal", required=True, choices=["dot", "comma"])
    parser.add_argument("--currency", required=True, choices=CURRENCIES)
    parser.add_argument("--period", required=True, metavar="YYYY-MM")
    parser.add_argument("--full-deliveries", action="store_true", required=True,
                        help="Confirm full delivered COD and delivery fees only.")
    args = parser.parse_args()
    try:
        if not args.file.is_file():
            raise ValueError
        with args.file.open("rb") as handle:
            result = inspect(handle.read(LIMIT + 1), args.layout, args.decimal, args.currency, args.period)
    except (OSError, ValueError):
        parser.error("")
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "matched" else 2


if __name__ == "__main__":
    if sys.flags.isolated and sys.argv[1:2] == ["--worker"]:
        worker()
    else:
        sys.exit(main())
