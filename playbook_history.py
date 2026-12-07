"""Playbook versioning. Every change to a playbook is written to an append-only history file with who, when and what.
Changing the Never or Approval section needs a named approver, or the change is refused and nothing is written.
Rollback is a new version, so the history is never rewritten. Each line holds a hash of the previous line, so editing
an old line is detectable. That is tamper-evident, NOT tamper-proof. Nothing here sends anything."""
import hashlib, json, pathlib, datetime, difflib, sys
import playbook

SENSITIVE = ("Never", "Approval")
GENESIS = "0" * 64


class NeedsApproval(Exception):
    pass


def _sections(text):
    out, cur = {}, None
    for ln in text.splitlines():
        if ln.startswith("## "):
            cur = ln[3:].strip(); out[cur] = []
        elif cur and ln.strip():
            out[cur].append(ln.strip())
    return out


def changed_sections(old, new):
    a, b = _sections(old), _sections(new)
    return sorted(s for s in set(a) | set(b) if a.get(s) != b.get(s))


def _hash(rec):
    body = {k: v for k, v in rec.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()


def history_file(folder, playbook_path):
    return pathlib.Path(folder) / (pathlib.Path(playbook_path).stem + ".jsonl")


def read(folder, playbook_path):
    f = history_file(folder, playbook_path)
    return [json.loads(x) for x in f.read_text().splitlines() if x.strip()] if f.exists() else []


def verify_chain(folder, playbook_path):
    prev = GENESIS
    for r in read(folder, playbook_path):
        if r["prev"] != prev or r["hash"] != _hash(r):
            return False
        prev = r["hash"]
    return True


def apply(folder, playbook_path, new_text, actor, note, approved_by=None, now=None, kind="edit"):
    path = pathlib.Path(playbook_path)
    old = path.read_text() if path.exists() else ""
    if not actor or not note:
        raise ValueError("actor and note are required")
    sections = changed_sections(old, new_text)
    risky = [s for s in sections if s in SENSITIVE]
    if risky and not (approved_by and approved_by.strip()) and old:
        raise NeedsApproval("approval needed to change: " + ", ".join(risky))
    hist = read(folder, playbook_path)
    if not verify_chain(folder, playbook_path):
        raise ValueError("history chain is broken, refusing to add to it")
    pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
    rec = {"n": len(hist), "when": now or datetime.datetime.now().isoformat(timespec="seconds"), "actor": actor,
           "kind": kind, "note": note, "sections": sections, "approved_by": approved_by if risky else None,
           "text": new_text, "prev": hist[-1]["hash"] if hist else GENESIS}
    rec["hash"] = _hash(rec)
    with history_file(folder, playbook_path).open("a") as fh:
        fh.write(json.dumps(rec) + "\n")
    path.write_text(new_text)
    return rec


def rollback(folder, playbook_path, n, actor, approved_by=None, now=None):
    hist = read(folder, playbook_path)
    if not 0 <= n < len(hist):
        raise ValueError(f"no version {n}")
    return apply(folder, playbook_path, hist[n]["text"], actor, f"rollback to version {n}", approved_by, now, kind="rollback")


def diff(folder, playbook_path, a, b):
    h = read(folder, playbook_path)
    return "".join(difflib.unified_diff(h[a]["text"].splitlines(True), h[b]["text"].splitlines(True), f"v{a}", f"v{b}"))


def log_lines(folder, playbook_path):
    return [f"v{r['n']} {r['when']} {r['actor']} {r['kind']}: {r['note']} [{', '.join(r['sections']) or 'no section change'}]"
            + (f" approved by {r['approved_by']}" if r["approved_by"] else "") for r in read(folder, playbook_path)]


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("usage: python3 playbook_history.py log <history-folder> <playbook.md>")
    print(*log_lines(sys.argv[2], sys.argv[3]), sep="\n")
