"""Paste loop. Usage: python3 paste_loop.py <client-key> <message-id>
Prints a prompt. Paste it into a chat AI you already use. Paste the answer back,
then press Ctrl-D (Ctrl-Z + Enter on Windows). Shows the checked result. Nothing is sent."""
import sys, json, glob
import playbook, ai_step, evaluate

def find(msg_id):
    for p in glob.glob("inbox/*.json") + glob.glob("eval/*.json"):
        with open(p, encoding="utf-8") as f: data = json.load(f)
        for m in (data if isinstance(data, list) else data.get("messages", [])):
            if isinstance(m, dict) and m.get("id") == msg_id: return m
    return None

def main(argv):
    if len(argv) != 3: print(__doc__); return 2
    key, mid = argv[1], argv[2]
    if key not in evaluate.PB: print("clients:", ", ".join(evaluate.PB)); return 2
    msg = find(mid)
    if not msg: print("message id not found"); return 2
    pb = playbook.load(evaluate.PB[key])
    print(ai_step.build_prompt(pb, msg)); print("\n--- paste the AI answer, then Ctrl-D ---")
    row = ai_step.combine(pb, msg, sys.stdin.read())
    print(json.dumps({k: row.get(k) for k in ("label","status","flags","draft")}, indent=2))
    return 0

if __name__ == "__main__": sys.exit(main(sys.argv))
