import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class CSVBoundaryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def run_case(self, mode, code, suffix=b"", interior=False):
        args = [sys.executable, "scripts/" + mode + "_cod.py"]
        sources = {"orders": "orders.csv", "remittances": "remittances.csv"}
        filename = "audit.json"
        if mode == "map":
            sources = {"orders": "export-orders.csv", "remittances": "export-payments.tsv"}
            args.extend(["--config", "fixtures/mapping.json"])
            filename = "preview.json"
        else:
            args.extend(["--currency", "MAD"])
        if mode == "settle":
            sources = {name: f"settlement/{name}.csv" for name in ("orders", "lines", "payouts")}
            args.extend(["--period", "2026-01", "--basis", "gross-to-net", "--coverage",
                         "complete", "--deductions", "eligible-fees-and-courier-refunds"])
            filename = "settlement.json"
        out = Path(tempfile.mkdtemp(dir=self.root)) / "report"
        for name, source in sources.items():
            raw = (Path("fixtures") / source).read_bytes()
            if interior:
                raw = raw.replace(b"\n", b"\n\n", 1)
            path = out.parent / name
            path.write_bytes(raw + suffix)
            args.extend(["--" + name, str(path)])
        proc = subprocess.run(args + ["--out-dir", str(out)], capture_output=True)
        self.assertEqual(proc.returncode, code, proc.stderr)
        report = json.loads((out / filename).read_bytes())
        meta = report["sources"] if mode == "map" else report["inputs"]
        for name in sources:
            digest = hashlib.sha256((out.parent / name).read_bytes()).hexdigest()
            self.assertEqual(meta[name]["sha256"], digest)
        return out, report, meta

    @unittest.skipUnless(os.name == "posix", "POSIX permission bits")
    def test_private_gross(self):
        previous = os.umask(0)
        try:
            out, _, _ = self.run_case("audit", 0)
        finally:
            os.umask(previous)
        self.assertEqual(out.stat().st_mode & 0o777, 0o700)

    def test_trailing(self):
        for mode in ("audit", "map", "settle"):
            _, plain, before = self.run_case(mode, 0)
            _, report, after = self.run_case(mode, 0, b"\r\n\n")
            for name, meta in after.items():
                self.assertEqual(meta["ignored_trailing_empty_rows"], 2)
                self.assertNotEqual(meta["sha256"], before[name]["sha256"])
                self.assertEqual(meta["input_rows"], before[name]["input_rows"])
            key = {"audit": "totals", "map": "preview_ledger", "settle": "compared_totals"}[mode]
            self.assertEqual(plain[key], report[key])

    def test_interior(self):
        for mode in ("audit", "map", "settle"):
            _, report, meta = self.run_case(mode, 2, b"\n", interior=True)
            for source in meta.values():
                self.assertEqual(source["ignored_trailing_empty_rows"], 1)
            if mode == "map":
                records = meta["orders"]["records"]
                self.assertTrue(records[0]["rejected"])
                self.assertEqual(records[1]["source_end_line"], 3)
            else:
                self.assertEqual(meta["orders"]["accepted_sources"]["0001"]["lines"], [3])
                self.assertEqual(report["issues"][0]["line"], 2)

    def test_nonempty_trailers(self):
        for mode in ("audit", "map", "settle"):
            for trailer in (b" \n", b'""\n', b",,,\n"):
                with self.subTest(mode=mode, trailer=trailer):
                    _, _, meta = self.run_case(mode, 2, trailer)
                    self.assertNotIn("ignored_trailing_empty_rows", meta["orders"])
