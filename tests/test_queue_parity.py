import sys, json, pathlib, subprocess, shutil, unittest, os
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); os.chdir(R)
import playbook, approval_queue as aq

JS = r'''
const E=require("./docs/engine.js"),Q=require("./docs/queue.js"),fs=require("fs");
const pb=E.loadPlaybook(fs.readFileSync("playbooks/client-northpeak.md","utf8"));
const inbox=JSON.parse(fs.readFileSync("inbox/northpeak.json","utf8"));
const q=new Q.Queue();for(const m of inbox)q.add(pb,m,E.runChecked(pb,m));
const res=[q.approve("n1","Tanu","ok"),q.approve("n1","Tanu"),q.reject("n2","Tanu",""),q.reject("n2","Tanu","not needed"),q.edit("n3","Tanu","Hello"),q.edit("n3","Tanu","Hi Tomas, I will check. (draft)"),q.approve("zz","Tanu")];
console.log(JSON.stringify({res,log:q.log,sha:Q.sha256("abc"+"x".repeat(200)),ver:Q.verifyLog(q.log)}));
'''
@unittest.skipUnless(shutil.which("node"), "node not installed")
class T(unittest.TestCase):
    def test_js_matches_python(self):
        js = json.loads(subprocess.run(["node", "-e", JS], capture_output=True, text=True, check=True).stdout)
        pb = playbook.load("playbooks/client-northpeak.md")
        q = aq.queue_from_inbox(pb, json.loads(pathlib.Path("inbox/northpeak.json").read_text()))
        res = [q.approve("n1", "Tanu", "ok"), q.approve("n1", "Tanu"), q.reject("n2", "Tanu", ""), q.reject("n2", "Tanu", "not needed"),
               q.edit("n3", "Tanu", "Hello"), q.edit("n3", "Tanu", "Hi Tomas, I will check. (draft)"), q.approve("zz", "Tanu")]
        self.assertEqual([list(r) for r in res], js["res"])
        self.assertEqual(q.log, js["log"])
        import hashlib
        self.assertEqual(hashlib.sha256(("abc" + "x" * 200).encode()).hexdigest(), js["sha"])
        self.assertEqual(js["ver"], [True, None])
if __name__ == "__main__": unittest.main()
