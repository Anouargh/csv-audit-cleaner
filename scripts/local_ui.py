"""Start a private, single-user COD review on IPv4 loopback."""
import base64
import csv
import io
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile

import audit_cod
import import_net
import map_cod
import readiness
import invoice
import workbook

HERE = Path(__file__).resolve().parent
LIMIT = 2 * 1024**2
MAX_BODY = 9 * 1024**2
MODES = {
    "import": ("import_net.py", ("orders", "lines", "payouts", "config"), "import.json"),
    "gross": ("audit_cod.py", ("orders", "remittances"), "audit.json"),
    "mapped": ("map_cod.py", ("orders", "remittances", "config"), "preview.json"),
    "net": ("settle_cod.py", ("orders", "lines", "payouts"), "settlement.json"),
}
STATIC = {"/wizard.js": ("wizard.js", "text/javascript"), "/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}


def attachment(item):
    data = base64.b64decode(item["data"], validate=True)
    if not data or len(data) > LIMIT:
        raise workbook.InputError("Choose a nonempty file up to 2 MiB.")
    return data


def inspect_csv(item):
    """Return headers or explicitly selected categorical values, never sample rows."""
    encoding, delimiter = item["encoding"], item["delimiter"]
    if encoding not in ("utf-8-sig", "cp1252", "cp1256") or delimiter not in (",", ";", "\t"):
        raise workbook.InputError("Choose an encoding and delimiter.")
    reader = csv.reader(io.StringIO(attachment(item).decode(encoding), newline=""),
                        delimiter=delimiter, strict=True)
    names = next(reader, [])
    if (not 5 <= len(names) <= 80 or len(set(names)) != len(names)
            or any(not map_cod.label(n) or len(n) > 100 for n in names)):
        raise workbook.InputError("Check delimiter and headers. Use 5–80 unique, short column names.")
    if "categories" not in item:
        return {"headers": names}
    columns = item["categories"]
    if (not isinstance(columns, dict) or set(columns) not in ({"status"}, {"status", "kind"})
            or len(set(columns.values())) != len(columns)
            or any(type(i) is not int or not 0 <= i < len(names) for i in columns.values())):
        raise workbook.InputError("Select distinct status and transaction columns.")
    values = {k: set() for k in columns}
    count = 0
    for count, (line, row) in enumerate(audit_cod.csv_records(reader, {}), 1):
        if count > import_net.MAX_ROWS or len(row) != len(names):
            raise workbook.InputError(f"Check column count at line {line} and the 10,000-row limit.")
        for key, index in columns.items():
            value = row[index]
            values[key].add(value)
            if not map_cod.label(value) or len(value) > 80 or len(values[key]) > 32:
                raise workbook.InputError("Check category columns. Use 1–32 distinct short labels.")
    if not count:
        raise workbook.InputError("A header alone cannot establish payment evidence.")
    return {"values": {k: sorted(v) for k, v in values.items()}}


def convert(item, role, mode):
    raw = attachment(item)
    info = {"source_sha256": hashlib.sha256(raw).hexdigest()}
    if item["type"] == "xlsx" and mode not in ("mapped", "import") and role != "config":
        sheet = item.get("sheet")
        if not isinstance(sheet, str) or not sheet:
            raise workbook.InputError("Select a worksheet for each workbook.")
        raw, rows = workbook.read(raw, role, sheet)
        info.update(worksheet=sheet, converted_csv_sha256=hashlib.sha256(raw).hexdigest(),
                    row_reference="CSV line N = worksheet row N, including header",
                    last_row=rows)
    elif item["type"] != ("json" if role == "config" else "csv"):
        raise workbook.InputError("Check the selected file types. Mapping requires text exports and JSON.")
    return raw, info


def run(data, folder):
    mode = data["mode"]
    script, roles, report = MODES[mode]
    currency = data["currency"]
    if not re.fullmatch("[A-Z]{3}", currency) or data["confirmed"] is not True:
        raise workbook.InputError("Confirm the basis and enter a three-letter currency.")
    if set(data["files"]) != set(roles):
        raise workbook.InputError("Supply exactly the required files.")
    out = folder / "reports"
    command = [sys.executable, str(HERE / script), "--out-dir", str(out)]
    lineage = {}
    for role in roles:
        raw, lineage[role] = convert(data["files"][role], role, mode)
        if role == "config" and mode != "import":
            if len(raw) > 65536:
                raise workbook.InputError("Mapping JSON exceeds 64 KiB.")
            cfg = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=map_cod.unique_object)
            map_cod.validate(cfg)
            if cfg["currency"] != currency:
                raise workbook.InputError("Mapping currency differs from your declaration.")
        path = folder / role
        path.write_bytes(raw)
        command.extend(["--" + role, str(path)])
    if mode != "mapped":
        command.extend(["--currency", currency])
    if mode in ("net", "import"):
        if not re.fullmatch(r"[1-9][0-9]{3}-(0[1-9]|1[0-2])", data["period"]):
            raise workbook.InputError("Enter the settlement month as YYYY-MM.")
        if data["coverage"] not in ("complete", "incomplete") or data["deductions"] is not True:
            raise workbook.InputError("Confirm eligible deductions and declare coverage.")
        command.extend(["--period", data["period"], "--coverage", data["coverage"],
                        "--basis", "gross-to-net", "--deductions", "eligible-fees-and-courier-refunds"])
    if mode == "import" and data.get("confirm") is not None:
        if not re.fullmatch("[0-9a-f]{64}", data["confirm"]):
            raise workbook.InputError("Preview the import again.")
        command.extend(["--confirm", data["confirm"]])
    proc = subprocess.run(command, capture_output=True, timeout=30)
    if proc.returncode not in (0, 2) or not (out / report).is_file():
        raise workbook.InputError("Check UTF-8, exact headers, CSV quoting, mapping and row limits.")
    if sum(p.stat().st_size for p in out.iterdir()) > 16 * 1024**2:
        raise workbook.InputError("Report exceeds 16 MiB. Use the command line.")
    reports = {p.name: p.read_bytes().decode("utf-8") for p in out.iterdir()}
    reports["sources.json"] = json.dumps(lineage, indent=2)
    if "settlement.json" in reports:
        report = "settlement.json"
    return {"report": report, "reports": reports}


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def log_message(self, *args):
        pass

    def reply(self, status, body=b"", mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'"
                         "; script-src 'self'; style-src 'self'; connect-src 'self'; "
                         "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def valid(self):
        return (self.headers.get_all("Host") == [self.server.host]
                and self.headers.get_all("Origin", [self.server.origin]) == [self.server.origin])

    def do_GET(self):
        if not self.valid() or self.path not in STATIC:
            return self.reply(404)
        name, mime = STATIC[self.path]
        self.reply(200, (HERE / "ui" / name).read_bytes(), mime)

    def do_POST(self):
        if (not self.valid() or self.headers.get("Origin") != self.server.origin
                or self.path not in ("/run", "/sheets", "/inspect", "/readiness", "/invoice")
                or not secrets.compare_digest(self.headers.get("X-Session", "").encode(),
                                              self.server.token.encode())
                or self.headers.get("Content-Type") != "application/json"
                or self.headers.get_all("Transfer-Encoding")):
            return self.reply(403)
        sizes = self.headers.get_all("Content-Length", [])
        if len(sizes) != 1 or not re.fullmatch("[0-9]{1,8}", sizes[0]) or int(sizes[0]) > MAX_BODY:
            return self.reply(413)
        try:
            data = json.loads(self.rfile.read(int(sizes[0])).decode("utf-8"))
            if self.path == "/invoice":
                if data["type"] != "pdf" or data["confirmed"] is not True:
                    raise workbook.InputError("Choose a PDF and confirm full deliveries.")
                result = invoice.inspect(attachment(data), data["layout"], data["decimal"],
                                         data["currency"], data["period"])
            elif self.path == "/readiness":
                if data["type"] != "csv":
                    raise workbook.InputError("Choose CSV or TSV for this check.")
                try:
                    result = readiness.inspect(attachment(data), data["encoding"], data["delimiter"])
                except (ValueError, csv.Error):
                    raise workbook.InputError("Check encoding, delimiter, unique headers and CSV limits.") from None
            elif self.path == "/inspect":
                result = inspect_csv(data)
            elif self.path == "/sheets":
                result = {"sheets": workbook.read(attachment(data), None)}
            else:
                with tempfile.TemporaryDirectory() as folder:
                    result = run(data, Path(folder))
            body = json.dumps(result).encode()
        except Exception as exc:
            message = "Invalid file or request. Check the template, workbook and declarations."
            if isinstance(exc, workbook.InputError):
                message = str(exc)
            return self.reply(400, json.dumps({"error": message}).encode())
        self.reply(200, body)


def server():
    http = HTTPServer(("127.0.0.1", 0), Handler)
    http.host = f"127.0.0.1:{http.server_port}"
    http.origin = "http://" + http.host
    http.token = secrets.token_urlsafe(32)
    return http


if __name__ == "__main__":
    with server() as http:
        print(f"Open {http.origin}/#{http.token} in your browser. Press Ctrl+C to stop.", flush=True)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
