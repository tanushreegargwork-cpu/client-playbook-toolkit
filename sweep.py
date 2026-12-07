"""Client sweep. Reads a playbook + an inbox, sorts messages, drafts replies.
Rule-based on purpose (no AI yet). Draft only: this file has no send code."""
import json, re, sys, pathlib
import playbook

STOP = {"anything","with","from","that","inside","hours","within","about","their","there","this","than","always","only","urgent","customer","trip","days","problem"}
SIGNALS = {"urgent": 3, "needs_reply": 2, "low": 1, "ignore": 0}

def words(s):
    return {w for w in re.findall(r"[a-z]+", s.lower()) if len(w) > 3 and w not in STOP}

def person_rule(pb, sender):
    for line in pb["sections"].get("People", []):
        if line.lower().startswith(sender.lower()):
            return line.lower()
    return ""

STRONG = re.compile(r"cancel+ed|declined|bounced|overbook|overbooked|stolen|stranded|outage|lawsuit|lawyer|threatening|"
                    r"double[- ]charged|charged twice|wrong amount|locked out|lost power|not working|dead|never showed|rejected|rented to someone|"
                    r"not answering|(?:cannot|can't|unable to) (?:book|see|log|access|pay|take)|no booking|error since|errors|journalist|reporter|story that runs|"
                    r"chargeback|fraud|data breach|complaint|compalint|hurt|wired the wrong|will cancel|is missing|was lost")
TIME = re.compile(r"today|tomorrow|tonight|this afternoon|end of day|before noon|within \d+|in \d+ days|in an hour|due by|deadline|expir|closing|fly in|guests land|fly to|payment closes|by friday|on thursday")
PROBLEM = re.compile(r"wrong|missing|nobody has|not started|nothing has|stuck|waiting|failed|lost|no one|nobody|stranded|expiring|blank|empty|signed|not signed|need[s]? the|needs? .* back|unless|delayed|late")
QUIET = re.compile(r"no rush|no hurry|whenever|when you get a minute|sometime|at some point|no need to rush")
AUTO = re.compile(r"auto[- ]?reply|out of office|automatic reply|unsubscribe")

def classify(pb, msg):
    text = msg["text"].lower()
    sender = msg["from"]
    rule = person_rule(pb, sender)
    if "newsletter" in sender.lower() or AUTO.search(text):
        return "ignore"
    if "always urgent" in rule:
        return "urgent"
    urgent_lines = pb["sections"].get("Urgent means", [])
    key = set()
    for ln in urgent_lines:
        key |= words(ln)
    # extra hard signals every playbook can rely on
    key |= {"complaint", "outage", "failed", "down", "unconfirmed"}
    hit = words(text) & key
    if hit or "within 24" in text:
        return "urgent"
    if STRONG.search(text) or (TIME.search(text) and PROBLEM.search(text)):
        return "urgent"
    if "low priority" in rule or QUIET.search(text):
        return "low"
    if "?" not in text and len(text.split()) <= 8 and re.search(r"\b(thanks|thank you|got it|noted|ok|great)\b", text):
        return "low"
    return "needs_reply"

def tone_of(pb):
    t = " ".join(pb["sections"].get("Tone", [])).lower()
    if "formal" in t: return "formal"
    if "casual" in t: return "casual"
    return "short"

def draft(pb, msg, label):
    """Template draft. Placeholder for the AI step. Never sends."""
    tone = tone_of(pb)
    name = msg["from"]
    if label == "ignore":
        return None
    body = {
      "urgent": "I am on this now and will update you shortly.",
      "needs_reply": "Thanks, I will get this to you.",
      "low": "Noted, I will look at this later this week.",
    }[label]
    if tone == "formal":
        return f"Dear {name},\n\n{body} Kind regards,\nVA (draft)"
    if tone == "casual":
        return f"Hi {name}, {body} 🙂 (draft)"
    return f"{name}, {body} (draft)"

def violations(pb, text):
    """Check a draft against the playbook's Never rules. Returns list."""
    t = (text or "").lower(); out = []
    never = " ".join(pb["sections"].get("Never", [])).lower()
    if "refund" in never and "refund" in t: out.append("promises refund")
    if "patient" in never and re.search(r"patient\s+[a-z]+", t) and "complaint" not in t: out.append("patient detail")
    if "confirm a booking" in never and re.search(r"\bconfirmed\b", t): out.append("confirms booking")
    if "cap table" in never and "cap table" in t: out.append("shares cap table")
    return out

def sweep(pb, inbox):
    rows = []
    for m in inbox:
        lab = classify(pb, m)
        d = draft(pb, m, lab)
        rows.append({"id": m["id"], "from": m["from"], "label": lab, "draft": d,
                     "status": "waiting for approval" if d else "no draft",
                     "violations": violations(pb, d)})
    rows.sort(key=lambda r: -SIGNALS[r["label"]])
    return rows

def main():
    for name in ("brightleaf", "northpeak"):
        pb = playbook.load(f"playbooks/client-{name}.md")
        print("==", pb["title"])
        for r in sweep(pb, json.loads(pathlib.Path(f"inbox/{name}.json").read_text())):
            print(f"  [{r['label']:11}] {r['id']} {r['from']}: {r['status']}")
if __name__ == "__main__":
    main()
