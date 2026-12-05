"""Multi-agent sweep. A lead plus one worker per client.
Each worker is built from ONE playbook path and ONE inbox path, so it cannot
see another client's rules. The lead only merges results. Draft only."""
import json, pathlib
import playbook, sweep

class Worker:
    def __init__(self, playbook_path, inbox_path):
        self.pb = playbook.load(playbook_path)
        self.inbox = json.loads(pathlib.Path(inbox_path).read_text())
        self.name = self.pb["title"].split(":", 1)[1].split("(")[0].strip()
    def run(self):
        rows = sweep.sweep(self.pb, self.inbox)
        for r in rows:
            r["client"] = self.name
        return rows

def lead(workers):
    """Merge every worker's rows into one plan: urgent first, ties keep client order."""
    plan = []
    for order, w in enumerate(workers):
        for r in w.run():
            r["_order"] = order
            plan.append(r)
    plan.sort(key=lambda r: (-sweep.SIGNALS[r["label"]], r["_order"]))
    return plan

def default_workers():
    return [Worker("playbooks/exec-maya-rao.md", "inbox/maya.json"),
            Worker("playbooks/client-brightleaf.md", "inbox/brightleaf.json"),
            Worker("playbooks/client-northpeak.md", "inbox/northpeak.json")]

if __name__ == "__main__":
    for r in lead(default_workers()):
        print(f"[{r['label']:11}] {r['client']:18} {r['from']}: {r['status']}")
