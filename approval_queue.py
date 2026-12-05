"""Approval queue + audit log. Nothing here sends anything: 'approved' only means a person said yes.
Every action, including refused ones, is written to an append-only log. Each log line holds a hash of the
previous line, so editing an old line is detectable (tamper-evident, NOT tamper-proof: someone who rewrites
the whole log and every hash defeats it)."""
import hashlib
import sweep, verify

GENESIS = "0" * 64

def entry_hash(n, actor, action, item, detail, prev):
    s = f"{n}|{actor}|{action}|{item}|{detail}|{prev}"
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

class Queue:
    def __init__(self):
        self.items = {}; self.log = []

    def _log(self, actor, action, item, detail=""):
        n = len(self.log); prev = self.log[-1]["hash"] if self.log else GENESIS
        e = {"n": n, "actor": actor, "action": action, "item": item, "detail": detail, "prev": prev,
             "hash": entry_hash(n, actor, action, item, detail, prev)}
        self.log.append(e); return e

    def add(self, pb, msg, row, actor="sweep"):
        """Queue one sweep/pipeline row. Items with no usable draft start as needs_edit."""
        it = {"id": msg["id"], "from": msg["from"], "text": msg["text"], "label": row["label"],
              "draft": row["draft"], "flags": list(row.get("flags", [])), "pb": pb,
              "status": "pending" if row["draft"] else "needs_edit"}
        if row["label"] == "ignore": it["status"] = "no action"
        self.items[it["id"]] = it
        self._log(actor, "queued", it["id"], f"{it['label']}; {it['status']}")
        return it

    def _open(self, actor, action, iid):
        it = self.items.get(iid)
        if it is None: self._log(actor, action + " refused", iid, "unknown item"); return None, "unknown item"
        if it["status"] not in ("pending", "needs_edit"):
            self._log(actor, action + " refused", iid, f"already {it['status']}"); return None, f"already {it['status']}"
        return it, None

    def _suspicious(self, it): return any(f.startswith("suspicious") for f in it["flags"])

    def approve(self, iid, actor, note=""):
        it, err = self._open(actor, "approve", iid)
        if err: return False, err
        if not actor: self._log("?", "approve refused", iid, "no reviewer name"); return False, "reviewer name required"
        if it["status"] == "needs_edit" or not it["draft"]:
            self._log(actor, "approve refused", iid, "no safe draft, edit first"); return False, "no safe draft, edit first"
        if self._suspicious(it) and not note.strip():
            self._log(actor, "approve refused", iid, "suspicious message needs a written note"); return False, "suspicious message needs a written note"
        it["status"] = "approved (not sent)"
        self._log(actor, "approved", iid, note.strip()); return True, ""

    def edit(self, iid, actor, new_draft):
        it, err = self._open(actor, "edit", iid)
        if err: return False, err
        issues = verify.check_draft(it["pb"], new_draft) + sweep.violations(it["pb"], new_draft)
        if issues:
            self._log(actor, "edit refused", iid, ", ".join(issues)); return False, ", ".join(issues)
        it["draft"] = new_draft; it["status"] = "pending"
        self._log(actor, "edited", iid, "draft replaced, guards passed"); return True, ""

    def reject(self, iid, actor, reason):
        it, err = self._open(actor, "reject", iid)
        if err: return False, err
        if not (reason or "").strip():
            self._log(actor, "reject refused", iid, "reason required"); return False, "reason required"
        it["status"] = "rejected"; self._log(actor, "rejected", iid, reason.strip()); return True, ""

def verify_log(log):
    """Return (True, None) or (False, index of first bad line)."""
    prev = GENESIS
    for i, e in enumerate(log):
        if e["n"] != i or e["prev"] != prev or e["hash"] != entry_hash(e["n"], e["actor"], e["action"], e["item"], e["detail"], e["prev"]):
            return False, i
        prev = e["hash"]
    return True, None

def queue_from_inbox(pb, inbox):
    import pipeline
    q = Queue()
    for m in inbox: q.add(pb, m, pipeline.run_checked(pb, m))
    return q
