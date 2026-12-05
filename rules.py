"""Rule priority. When rules clash, the higher tier wins.
Order: safety/legal > Never > Approval > style. Standard library only."""
import re
import playbook

TIERS = ["safety_legal", "never", "approval", "style"]
GENERIC = {"promise","share","book","confirm","quote","contact","reply","accept","send","name","detail",
           "without","asking","from","with","that","outside","anyone","customer","memory","message","time","their"}
SAFETY = [
    {"tier": "safety_legal", "text": "Nothing is sent without a person approving", "when": ("auto", "without approval", "automatically"), "decision": "deny"},
    {"tier": "safety_legal", "text": "Legal threats, contracts and regulators go to the owner", "when": ("legal", "lawsuit", "regulator", "contract"), "decision": "ask"},
]

def words(s):
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) > 3}

def applicable(pb, action):
    a = action.lower(); aw = words(a); out = []
    for s in SAFETY:
        if any(k in a for k in s["when"]):
            out.append(s)
    for line in pb["sections"].get("Never", []):
        key = words(line.lower().replace("never ", "")) - GENERIC
        if {k[:5] for k in key} & {w[:5] for w in aw}:   # crude stem: price/prices match
            out.append({"tier": "never", "text": line, "decision": "deny"})
    if any(k in a for k in ("send", "reply", "email", "message", "schedule", "meeting", "call", "share")):
        for line in pb["sections"].get("Approval", []):
            out.append({"tier": "approval", "text": line, "decision": "ask"})
            break
    if any(k in a for k in ("reply", "respond", "write", "draft")):
        for line in pb["sections"].get("Tone", []):
            out.append({"tier": "style", "text": line, "decision": "allow"})
            break
    return out

def decide(pb, action):
    found = applicable(pb, action)
    if not found:
        return {"decision": "allow", "tier": None, "reason": "no rule applies", "considered": 0}
    found.sort(key=lambda d: TIERS.index(d["tier"]))
    win = found[0]
    return {"decision": win["decision"], "tier": win["tier"], "reason": win["text"], "considered": len(found)}
