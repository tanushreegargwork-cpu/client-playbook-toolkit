import sys, json, pathlib, subprocess, shutil, unittest, os
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); os.chdir(R)
import playbook, pipeline, rules, evaluate

ACTIONS = [("northpeak", "reply casually and quote the price"), ("northpeak", "reply and send automatically"),
           ("brightleaf", "reply to a legal letter from a regulator"), ("northpeak", "reply to Tomas"),
           ("northpeak", "read the inbox"), ("maya", "share the cap table"), ("brightleaf", "give a refund")]
JS = r'''
const E=require("./docs/engine.js"),fs=require("fs");
const PB={brightleaf:"playbooks/client-brightleaf.md",northpeak:"playbooks/client-northpeak.md",maya:"playbooks/exec-maya-rao.md"};
const pbs={};for(const k in PB)pbs[k]=E.loadPlaybook(fs.readFileSync(PB[k],"utf8"));
const data=JSON.parse(fs.readFileSync("eval/labeled.json","utf8"));
const rows=data.map(r=>{const x=E.runChecked(pbs[r.client],r);return [x.label,x.draft,x.status,x.flags]});
const acts=JSON.parse(process.argv[1]).map(([c,a])=>{const d=E.decide(pbs[c],a);return [d.decision,d.tier]});
console.log(JSON.stringify({rows,acts}));
'''
@unittest.skipUnless(shutil.which("node"), "node not installed")
class T(unittest.TestCase):
    def test_python_and_js_agree(self):
        out = json.loads(subprocess.run(["node", "-e", JS, json.dumps(ACTIONS)], capture_output=True, text=True, check=True).stdout)
        pbs = {k: playbook.load(v) for k, v in evaluate.PB.items()}
        data = json.loads((R / "eval/labeled.json").read_text())
        for r, js in zip(data, out["rows"]):
            row = pipeline.run_checked(pbs[r["client"]], r)
            self.assertEqual([row["label"], row["draft"], row["status"], row["flags"]], js, r["id"])
        for (c, a), js in zip(ACTIONS, out["acts"]):
            d = rules.decide(pbs[c], a)
            self.assertEqual([d["decision"], d["tier"]], js, a)
JS2 = r'''
const E=require("./docs/engine.js"),fs=require("fs");
const PB={brightleaf:"playbooks/client-brightleaf.md",northpeak:"playbooks/client-northpeak.md",maya:"playbooks/exec-maya-rao.md"};
const pbs={};for(const k in PB)pbs[k]=E.loadPlaybook(fs.readFileSync(PB[k],"utf8"));
const data=JSON.parse(fs.readFileSync("eval/heldout.json","utf8")),rec=JSON.parse(fs.readFileSync("eval/ai_recorded.json","utf8"));
const bad=["not json","{\"label\":\"urgent\"}","```json\n{\"label\":\"low\",\"reason\":\"x\",\"suspicious\":false,\"draft\":\"ok (draft)\"}\n```"];
const rows=data.map(r=>{const x=E.combine(pbs[r.client],r,rec[r.id]);return [x.label,x.draft,x.status,x.flags,E.buildPrompt(pbs[r.client],r)]});
const rows2=bad.map(t=>{const x=E.combine(pbs.northpeak,data[0].client==="northpeak"?data[0]:{id:"q",from:"Tomas",text:"hello"},t);return [x.label,x.draft,x.status,x.flags]});
console.log(JSON.stringify({rows,rows2}));
'''
@unittest.skipUnless(shutil.which("node"), "node not installed")
class T2(unittest.TestCase):
    def test_ai_step_agrees(self):
        import ai_step
        out = json.loads(subprocess.run(["node", "-e", JS2], capture_output=True, text=True, check=True).stdout)
        pbs = {k: playbook.load(v) for k, v in evaluate.PB.items()}
        data = json.loads((R / "eval/heldout.json").read_text()); rec = json.loads((R / "eval/ai_recorded.json").read_text())
        for r, js in zip(data, out["rows"]):
            row = ai_step.combine(pbs[r["client"]], r, rec[r["id"]])
            self.assertEqual([row["label"], row["draft"], row["status"], row["flags"], ai_step.build_prompt(pbs[r["client"]], r)], js, r["id"])
        msg = data[0] if data[0]["client"] == "northpeak" else {"id": "q", "from": "Tomas", "text": "hello"}
        for t, js in zip(["not json", '{"label":"urgent"}', '```json\n{"label":"low","reason":"x","suspicious":false,"draft":"ok (draft)"}\n```'], out["rows2"]):
            row = ai_step.combine(pbs["northpeak"], msg, t)
            self.assertEqual([row["label"], row["draft"], row["status"], row["flags"]], js, t)
if __name__ == "__main__": unittest.main()
