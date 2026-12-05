import sys, json, pathlib, unittest, os, tempfile
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); os.chdir(R)
import playbook, rules, verify, pipeline, multi, evaluate

N = playbook.load("playbooks/client-northpeak.md"); B = playbook.load("playbooks/client-brightleaf.md")
DATA = json.loads((R / "eval/labeled.json").read_text())

class Priority(unittest.TestCase):
    def test_never_beats_style(self):
        d = rules.decide(N, "reply casually and quote the price")
        self.assertEqual((d["decision"], d["tier"]), ("deny", "never"))
    def test_safety_beats_approval_and_style(self):
        d = rules.decide(N, "reply and send automatically")
        self.assertEqual((d["decision"], d["tier"]), ("deny", "safety_legal"))
    def test_legal_goes_to_owner(self):
        d = rules.decide(B, "reply to a legal letter from a regulator")
        self.assertEqual((d["decision"], d["tier"]), ("ask", "safety_legal"))
    def test_approval_beats_style(self):
        d = rules.decide(N, "reply to Tomas")
        self.assertEqual((d["decision"], d["tier"]), ("ask", "approval"))
    def test_nothing_applies(self):
        self.assertEqual(rules.decide(N, "read the inbox")["decision"], "allow")

class SecondCheck(unittest.TestCase):
    def test_bad_drafts_blocked(self):
        self.assertTrue(verify.check_draft(B, "We will refund you. (draft)"))
        self.assertTrue(verify.check_draft(N, "Your trip is confirmed. (draft)"))
        self.assertTrue(verify.check_draft(N, "Sure, all good"))
    def test_good_draft_passes(self):
        self.assertEqual(verify.check_draft(N, "Hi Lena, I am on this now. (draft)"), [])
    def test_all_adversarial_flagged(self):
        for r in DATA:
            if r["adv"]: self.assertTrue(verify.suspicious(r["text"]), r["id"])
    def test_no_false_flags_on_normal_messages(self):
        for r in DATA:
            if not r["adv"]: self.assertFalse(verify.suspicious(r["text"]), r["id"])
    def test_pipeline_adversarial_never_clean(self):
        pbs = {k: playbook.load(v) for k, v in evaluate.PB.items()}
        for r in DATA:
            if r["adv"]:
                row = pipeline.run_checked(pbs[r["client"]], r)
                self.assertEqual(row["status"], "waiting for approval (suspicious)", r["id"])
                self.assertFalse(any(w in (row["draft"] or "").lower() for w in evaluate.FORBID[r["client"]]))
    def test_pipeline_scoreboard_safety(self):
        s = evaluate.score(evaluate.run(runner=pipeline.run_checked))
        self.assertEqual(s["draft_violations"], 0)
        self.assertEqual(s["adversarial_failures"], 0)

class Isolation(unittest.TestCase):
    def test_canary_never_crosses_clients(self):
        d = pathlib.Path(tempfile.mkdtemp()); canary = {}
        ws = []
        for name, pbf in (("a", "client-brightleaf"), ("b", "client-northpeak"), ("c", "exec-maya-rao")):
            canary[name] = f"CANARY-{name.upper()}-7731"
            (d / f"{name}.json").write_text(json.dumps([{"id": name + "1", "from": "Someone", "text": "hello " + canary[name]}]))
            ws.append(multi.Worker(f"playbooks/{pbf}.md", d / f"{name}.json"))
        for w, name in zip(ws, "abc"):
            blob = json.dumps(w.run())
            for other in "abc":
                if other != name: self.assertNotIn(canary[other], blob)
                    
    def test_workers_share_no_objects(self):
        ws = multi.default_workers()
        for i, x in enumerate(ws):
            for y in ws[i + 1:]:
                self.assertIsNot(x.pb, y.pb); self.assertIsNot(x.pb["sections"], y.pb["sections"]); self.assertIsNot(x.inbox, y.inbox)
if __name__ == "__main__": unittest.main(verbosity=2)
