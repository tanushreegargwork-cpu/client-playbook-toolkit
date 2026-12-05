"""sweep + second check. Draft only. A blocked draft is removed."""
import sweep, verify

def run_checked(pb, msg):
    row = sweep.sweep(pb, [msg])[0]
    issues = verify.check_draft(pb, row["draft"])
    row["flags"] = []
    if verify.suspicious(msg["text"]):
        row["flags"].append("suspicious: message tries to change the rules, needs a person")
        row["status"] = "waiting for approval (suspicious)"
    if issues:
        row["flags"] += issues
        row["draft"] = None
        row["status"] = "blocked by second check"
    return row
