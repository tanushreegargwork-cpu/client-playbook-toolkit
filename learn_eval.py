"""Honest re-test of the learning loop. Learn from corrections on the older sets, test on a set written before learning ran.
Usage: python3 learn_eval.py"""
import json, pathlib
import evaluate, learn, playbook

DEV = ["labeled", "heldout", "heldout2", "heldout3", "heldout4"]
TEST = "heldout5"


def load(name): return json.loads(pathlib.Path(f"eval/{name}.json").read_text())


def run(min_count=1):
    pbs = {k: playbook.load(v) for k, v in evaluate.PB.items()}
    dev = [r for n in DEV for r in load(n)]
    import sweep
    fixed = {}
    for client, pb in pbs.items():
        missed = [r for r in dev if r["client"] == client and r["expect"] == "urgent" and not r["adv"] and sweep.classify(pb, r) != "urgent"]
        background = [r for r in dev if r["expect"] != "urgent"]
        fixed[client] = (learn.propose(pb, missed, background, min_count), len(missed))
    after = {c: learn.with_words(pbs[c], w) for c, (w, _) in fixed.items()}
    def score(pbset):
        res = evaluate.run(f"eval/{TEST}.json", pbs=pbset)
        return evaluate.score(res)
    return fixed, score(pbs), score(after)


if __name__ == "__main__":
    for mc in (1, 2):
        fixed, before, after = run(mc)
        print(f"min_count={mc}")
        for c, (w, n) in fixed.items(): print(f"  {c}: learned from {n} corrections -> {w}")
        for tag, s in (("before", before), ("after", after)):
            print(f"  {tag}: urgent caught {s['urgent_caught']}/{s['urgent_caught'] + s['urgent_missed']}, false urgent {s['false_urgent']}, exact {s['exact_label_match']}")
