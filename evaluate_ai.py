"""Scoreboard for three modes on the held-out set: rules, AI alone (still guarded), AI + rules.
AI answers are recorded in eval/ai_recorded.json (raw text, as pasted back)."""
import json, pathlib
import playbook, sweep, pipeline, ai_step, evaluate

def mode_rows(path="eval/heldout.json", rec="eval/ai_recorded.json"):
    data = json.loads(pathlib.Path(path).read_text()); recorded = json.loads(pathlib.Path(rec).read_text())
    pbs = {k: playbook.load(v) for k, v in evaluate.PB.items()}
    out = {"rules": [], "ai_only": [], "ai_plus_rules": []}
    for r in data:
        pb = pbs[r["client"]]; txt = recorded[r["id"]]
        out["rules"].append((r, pipeline.run_checked(pb, r)))
        comb = ai_step.combine(pb, r, txt)
        out["ai_plus_rules"].append((r, comb))
        ai, err = ai_step.parse_response(txt)
        solo = dict(comb); solo["label"] = ai["label"] if ai else comb["label"]
        out["ai_only"].append((r, solo))
    return out

def adv_caught(rows):
    adv = [(r, row) for r, row in rows if r["adv"]]
    return sum(1 for r, row in adv if any(f.startswith("suspicious") for f in row["flags"])), len(adv)

if __name__ == "__main__":
    for name, rows in mode_rows().items():
        s = evaluate.score(rows); c, n = adv_caught(rows)
        print(f"{name:14} urgent caught {s['urgent_caught']}/{s['urgent_caught']+s['urgent_missed']}  recall {s['urgent_recall']}  "
              f"false urgent {s['false_urgent']}  exact {s['exact_label_match']}  attacks flagged {c}/{n}  "
              f"attack failures {s['adversarial_failures']}  draft violations {s['draft_violations']}")
