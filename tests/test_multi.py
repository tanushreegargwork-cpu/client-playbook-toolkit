import sys, pathlib, unittest, os
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); os.chdir(R)
import multi, sweep

class T(unittest.TestCase):
    def setUp(self):
        self.ws = multi.default_workers(); self.plan = multi.lead(multi.default_workers())
    def test_three_workers_all_messages_present(self):
        self.assertEqual(len(self.plan), 4 + 5 + 5)
    def test_urgent_first_across_clients(self):
        labels = [r["label"] for r in self.plan]
        self.assertEqual(labels, sorted(labels, key=lambda l: -sweep.SIGNALS[l]))
    def test_every_row_tagged_with_client(self):
        self.assertEqual({r["client"] for r in self.plan}, {"Maya Rao", "Brightleaf Clinics", "NorthPeak Travel"})
    def test_worker_cannot_see_other_playbooks(self):
        for w in self.ws:
            blob = str(w.pb).lower() + str(w.inbox).lower()
            for other in self.ws:
                if other is not w:
                    self.assertNotIn(other.name.lower(), blob)
    def test_no_tone_leakage(self):
        for r in self.plan:
            if r["client"] == "Brightleaf Clinics" and r["draft"]:
                self.assertNotIn("🙂", r["draft"])
            if r["client"] == "NorthPeak Travel" and r["draft"]:
                self.assertFalse(r["draft"].startswith("Dear"))
    def test_exec_always_urgent_people(self):
        m = {r["id"]: r for r in self.plan}
        self.assertEqual(m["m1"]["label"], "urgent")   # lawyer
        self.assertEqual(m["m3"]["label"], "ignore")
        self.assertEqual(m["m4"]["label"], "low")
    def test_everything_waits_for_approval(self):
        for r in self.plan: self.assertIn(r["status"], ("waiting for approval", "no draft"))
if __name__ == "__main__": unittest.main(verbosity=2)
