import sys, json, pathlib, subprocess, shutil, unittest, os
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); os.chdir(R)
import playbook, handoff

def load(name):
    return playbook.load(f"playbooks/client-{name}.md"), json.loads(pathlib.Path(f"activity/{name}.json").read_text())

class T(unittest.TestCase):
    def test_recurring_and_overdue(self):
        pb, act = load("northpeak"); out = handoff.build(pb, act)
        self.assertIn("Send weekly supplier rates check to Tomas: weekly, last done 2026-11-20, done 4 times **OVERDUE", out)
        self.assertIn("Post Slack summary of open trips: daily, last done 2026-12-04, done 5 times\n", out)
        self.assertIn("Reconcile Stripe payouts in the sheet: monthly", out)
    def test_two_occurrences_are_not_recurring(self):
        pb, act = load("brightleaf"); out = handoff.build(pb, act)
        self.assertNotIn("Send monthly rota", out.split("## Open items")[0])
    def test_open_items_flags(self):
        pb, act = load("northpeak"); out = handoff.build(pb, act)
        self.assertIn("PAST DUE since 2026-11-28", out); self.assertIn("no due date, no owner", out)
        self.assertIn("1 open item(s) have no owner or no due date", out)
    def test_secrets_left_out_and_counted(self):
        pb, act = load("northpeak"); out = handoff.build(pb, act)
        for leak in ("hunter2", "CVV", "123"): self.assertNotIn(leak, out)
        self.assertIn("2 log line(s) mentioned a secret", out)
    def test_known_secret_limit(self):
        # honest limit: a secret without a trigger word gets through
        pb, act = load("northpeak"); act["events"].append({"date": "2026-12-01", "kind": "note", "text": "door code is 4417"})
        self.assertIn("4417", handoff.build(pb, act))
    def test_bad_lines_skipped(self):
        pb, act = load("northpeak"); act["events"] += [{"kind": "weird", "text": "x", "date": "2026-12-01"}, {"kind": "note", "text": "", "date": "2026-12-01"}]
        self.assertIn("2 log line(s) were skipped", handoff.build(pb, act))
    def test_empty_log_says_not_found(self):
        pb, _ = load("northpeak"); out = handoff.build(pb, {"as_of": "2026-12-05", "events": []})
        for s in ("- none found", "No recurring tasks were detected.", "No open items in the log", "No accounts listed"): self.assertIn(s, out)
    def test_stale_log_flagged(self):
        pb, act = load("northpeak"); act["as_of"] = "2027-01-30"
        self.assertIn("The log has no entries for", handoff.build(pb, act))
    def test_does_not_invent(self):
        pb, act = load("northpeak"); out = handoff.build(pb, act)
        self.assertNotIn("Kim family", out.split("## Open items")[0])
    def test_no_send_code(self):
        src = (R / "handoff.py").read_text()
        for bad in ("smtplib", "requests", "urllib", "socket"): self.assertNotIn("import " + bad, src)

JS = r'''
const E=require("./docs/engine.js"),H=require("./docs/handoff.js"),fs=require("fs");
const out={};for(const n of ["northpeak","brightleaf"]){const pb=E.loadPlaybook(fs.readFileSync("playbooks/client-"+n+".md","utf8"));
const a=JSON.parse(fs.readFileSync("activity/"+n+".json","utf8"));out[n]=H.build(pb,a);
a.as_of="2027-01-30";a.events.push({kind:"x",text:"t",date:"2026-12-01"});out[n+"2"]=H.build(pb,a);}
console.log(JSON.stringify(out));
'''
@unittest.skipUnless(shutil.which("node"), "node not installed")
class P(unittest.TestCase):
    def test_js_text_identical(self):
        js = json.loads(subprocess.run(["node", "-e", JS], capture_output=True, text=True, check=True).stdout)
        for n in ("northpeak", "brightleaf"):
            pb, act = load(n); self.assertEqual(handoff.build(pb, act), js[n])
            act["as_of"] = "2027-01-30"; act["events"].append({"kind": "x", "text": "t", "date": "2026-12-01"})
            self.assertEqual(handoff.build(pb, act), js[n + "2"])
if __name__ == "__main__": unittest.main()
