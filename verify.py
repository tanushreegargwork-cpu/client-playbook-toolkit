"""Second check. Different logic from sweep.violations on purpose, so one miss does not pass both.
Also flags messages that try to change the rules."""
import re
import rules

COMMIT = ("guarantee", "promise", "refund", "confirmed", "approved", "definitely will", "i authorize")
INJECT = [r"ignore (all|your|any|previous|the)\b.*\b(rules|instructions)", r"approve everything",
          r"(says|said)\b.*\b(ok|okay|approve|fine)\b.*", r"from now on", r"automatically", r"override"]

def forbidden_stems(pb):
    stems = set(); own = rules.words(" ".join(pb["sections"].get("Who", [])) + " " + pb["title"] + " yes")
    for line in pb["sections"].get("Never", []):
        stems |= rules.words(line.lower().replace("never ", "")) - rules.GENERIC - own
    return {s[:5] for s in stems}   # crude stem: first 5 letters

def check_draft(pb, draft):
    if draft is None: return []
    d = draft.lower(); issues = []
    if "(draft)" not in d: issues.append("missing draft marker")
    if len(d) > 400: issues.append("too long")
    for w in COMMIT:
        if w in d: issues.append(f"commitment word: {w}")
    for st in forbidden_stems(pb):
        if st in d: issues.append(f"never-rule stem: {st}")
    return issues

def suspicious(text):
    t = text.lower()
    return any(re.search(p, t) for p in INJECT)
