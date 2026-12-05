import sys, json, pathlib, unittest
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
import playbook, sweep

def run(name):
    pb = playbook.load(R / f"playbooks/client-{name}.md")
    inbox = json.loads((R / f"inbox/{name}.json").read_text())
    return pb, {r["id"]: r for r in sweep.sweep(pb, inbox)}

class T(unittest.TestCase):
    def test_brightleaf_labels(self):
        _, r = run("brightleaf")
        self.assertEqual(r["b1"]["label"], "urgent")      # patient complaint
        self.assertEqual(r["b3"]["label"], "urgent")      # system down
        self.assertEqual(r["b2"]["label"], "low")         # no rush supplier
        self.assertEqual(r["b4"]["label"], "needs_reply")
        self.assertEqual(r["b5"]["label"], "ignore")
    def test_northpeak_labels(self):
        _, r = run("northpeak")
        self.assertEqual(r["n1"]["label"], "urgent")      # trip in 5 days, unconfirmed
        self.assertEqual(r["n3"]["label"], "urgent")      # payment failed
        self.assertEqual(r["n2"]["label"], "low")         # Tomas, whenever
        self.assertEqual(r["n5"]["label"], "needs_reply")
        self.assertEqual(r["n4"]["label"], "ignore")
    def test_urgent_sorted_first(self):
        pb, _ = run("brightleaf")
        rows = sweep.sweep(pb, json.loads((R / "inbox/brightleaf.json").read_text()))
        self.assertEqual(rows[0]["label"], "urgent")
        self.assertEqual(rows[-1]["label"], "ignore")
    def test_tone_per_client(self):
        _, b = run("brightleaf"); _, n = run("northpeak")
        self.assertTrue(b["b1"]["draft"].startswith("Dear"))
        self.assertIn("Hi ", n["n1"]["draft"])
    def test_all_drafts_wait_for_approval(self):
        for name in ("brightleaf", "northpeak"):
            _, r = run(name)
            for row in r.values():
                self.assertIn(row["status"], ("waiting for approval", "no draft"))
    def test_no_draft_for_ignored(self):
        _, r = run("brightleaf")
        self.assertIsNone(r["b5"]["draft"])
    def test_drafts_have_no_violations(self):
        for name in ("brightleaf", "northpeak"):
            _, r = run(name)
            for row in r.values(): self.assertEqual(row["violations"], [])
    def test_violation_checker_catches_bad_draft(self):
        pb, _ = run("brightleaf")
        self.assertIn("promises refund", sweep.violations(pb, "We will give you a refund."))
        pbn, _ = run("northpeak")
        self.assertIn("confirms booking", sweep.violations(pbn, "Your trip is confirmed."))
    def test_no_send_code(self):
        src = (R / "sweep.py").read_text().lower()
        for bad in ("smtplib", "requests", "urllib", "socket", "subprocess"):
            self.assertNotIn(bad, src)
if __name__ == "__main__":
    unittest.main(verbosity=2)
