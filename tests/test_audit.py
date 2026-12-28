import pathlib, sys, tempfile, unittest, hashlib, subprocess
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
from audit_cod import reconcile
O="order_id,status,amount,currency\n"
R="event_id,order_id,amount,currency\n"
BASE="0001,delivered,200,MAD\n0002,delivered,300,MAD\n0003,refused,150,MAD\n"
PAY="P1,0001,200,MAD\n"

class AuditTests(unittest.TestCase):
    def run_case(self,o=BASE,r=PAY):
        with tempfile.TemporaryDirectory() as d:
            a=pathlib.Path(d)/"o.csv"; b=pathlib.Path(d)/"r.csv"
            a.write_text(O+o); b.write_text(R+r)
            before=[hashlib.sha256(x.read_bytes()).hexdigest() for x in (a,b)]
            report,rows=reconcile(a,b,"MAD")
            self.assertEqual(before,[hashlib.sha256(x.read_bytes()).hexdigest() for x in (a,b)])
            self.assertEqual(before[0],report["inputs"]["orders"]["sha256"])
            return report,rows
    def test_baseline(self):
        t,rows=self.run_case()
        self.assertEqual(t["totals"],dict(delivered="500.00",remitted="200.00",outstanding="300.00",overpayment="0.00",refused_face="150.00",cancelled_face="0.00",pending_face="0.00"))
        self.assertEqual(t["status"],"complete_within_contract")
        self.assertEqual(rows[0]["order_id"],"0001")
    def test_equivalent_order_and_event_duplicates(self):
        t,_=self.run_case(BASE+"0001,delivered,200.00,MAD\n",PAY+"P1,0001,200.0,MAD\n")
        self.assertEqual(t["totals"]["delivered"],"500.00")
        self.assertEqual(t["totals"]["remitted"],"200.00")
        self.assertEqual([x["code"] for x in t["issues"]],["duplicate_equivalent","duplicate_equivalent"])
    def test_conflict_order(self):
        t,rows=self.run_case(BASE+"0001,delivered,201,MAD\n")
        self.assertEqual(t["status"],"provisional")
        self.assertNotIn("0001",[x["order_id"] for x in rows])
        self.assertIn("unmatched_order",[x["code"] for x in t["issues"]])
    def test_conflict_event(self):
        t,_=self.run_case(BASE,PAY+"P1,0001,201,MAD\n")
        self.assertEqual(t["totals"]["remitted"],"0.00")
        self.assertEqual(t["status"],"provisional")
    def test_partial_and_overpay_never_net(self):
        t,_=self.run_case(BASE,"P1,0001,220,MAD\nP2,0002,100,MAD\n")
        self.assertEqual(t["totals"]["outstanding"],"200.00")
        self.assertEqual(t["totals"]["overpayment"],"20.00")
        self.assertEqual(t["status"],"provisional")
    def test_orphan_and_refused(self):
        t,_=self.run_case(BASE,PAY+"P2,Z9,13,MAD\nP3,0003,2,MAD\n")
        self.assertEqual(t["totals"]["remitted"],"200.00")
        self.assertIn("non_delivered_order",[x["code"] for x in t["issues"]])
        self.assertEqual(t["status"],"provisional")
    def test_bad_currency_and_amount(self):
        t,rows=self.run_case(BASE+"A,delivered,1.234,MAD\nB,pending,2,USD\n")
        self.assertEqual(t["status"],"provisional")
        self.assertEqual(len(rows),3)
    def test_formula_identifier_rejected(self):
        t,rows=self.run_case(BASE+"=BAD,delivered,99,MAD\n")
        self.assertEqual(len(rows),3)
        self.assertEqual(t["status"],"provisional")
    def test_invalid_duplicate_quarantines_valid_id(self):
        t,rows=self.run_case(BASE+"0001,delivered,garbage,MAD\n")
        self.assertNotIn("0001",[x["order_id"] for x in rows])
        self.assertEqual(t["status"],"provisional")
    def test_decimal_exact(self):
        t,_=self.run_case("A,delivered,0.30,MAD\n","P1,A,0.10,MAD\nP2,A,0.20,MAD\n")
        self.assertEqual(t["totals"]["outstanding"],"0.00")
    def test_id_case_sensitive(self):
        t,rows=self.run_case("ABC,delivered,10,MAD\nabc,delivered,20,MAD\n","P1,ABC,10,MAD\n")
        self.assertEqual(len(rows),2)
        self.assertEqual(t["totals"]["outstanding"],"20.00")
    def test_provenance_and_provisional_ledger(self):
        t,rows=self.run_case(BASE,PAY+"P1,0001,200.00,MAD\nP2,missing,3,MAD\n")
        self.assertEqual(t["inputs"]["remittances"]["accepted_sources"]["P1"]["lines"],[2,3])
        self.assertEqual(t["inputs"]["remittances"]["accepted_sources"]["P1"]["amount"],"200.00")
        self.assertTrue(all(row["report_status"]=="provisional" for row in rows))
    def test_header_failure(self):
        with self.assertRaises(ValueError):
            with tempfile.TemporaryDirectory() as d:
                q=pathlib.Path(d)/"bad.csv"; q.write_text("wrong\n")
                reconcile(q,q,"MAD")
    def test_cli_output_existing_not_overwritten(self):
        root=pathlib.Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            out=pathlib.Path(d)/"out"
            cmd=[sys.executable,str(root/"scripts/audit_cod.py"),"--orders",str(root/"fixtures/orders.csv"),"--remittances",str(root/"fixtures/remittances.csv"),"--currency","MAD","--out-dir",str(out)]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            old=(out/"audit.json").read_bytes()
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            self.assertEqual(old,(out/"audit.json").read_bytes())

if __name__ == "__main__":
    unittest.main()
