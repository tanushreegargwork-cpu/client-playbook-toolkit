"""Playbook loader and checker. Standard library only."""
import sys, pathlib

REQUIRED = ["Who", "Channels", "Tone", "Urgent means", "Never",
            "Approval", "Movable meetings", "People"]
KINDS = {"exec", "client"}

def load(path):
    text = pathlib.Path(path).read_text()
    lines = text.splitlines()
    pb = {"path": str(path), "title": lines[0].lstrip("# ").strip(), "type": None, "sections": {}}
    cur = None
    for ln in lines[1:]:
        if ln.startswith("type:"):
            pb["type"] = ln.split(":", 1)[1].strip()
        elif ln.startswith("## "):
            cur = ln[3:].strip()
            pb["sections"][cur] = []
        elif cur and ln.strip():
            pb["sections"][cur].append(ln.strip().lstrip("- ").strip())
    return pb

def check(pb):
    """Return a list of problems. Empty list = valid."""
    problems = []
    if pb["type"] not in KINDS:
        problems.append("type must be exec or client")
    if "FAKE" not in pb["title"]:
        problems.append("title must say FAKE (demo data only)")
    for s in REQUIRED:
        if s not in pb["sections"] or not pb["sections"][s]:
            problems.append(f"missing or empty section: {s}")
    ap = " ".join(pb["sections"].get("Approval", [])).lower()
    if "draft only" not in ap and "propose only" not in ap:
        problems.append("Approval must say draft only or propose only")
    return problems

def load_all(folder="playbooks"):
    return [load(p) for p in sorted(pathlib.Path(folder).glob("*.md"))]

if __name__ == "__main__":
    bad = 0
    for pb in load_all(sys.argv[1] if len(sys.argv) > 1 else "playbooks"):
        pr = check(pb)
        print(("PASS " if not pr else "FAIL ") + pb["path"], *pr, sep="\n   " if pr else "")
        bad += bool(pr)
    sys.exit(1 if bad else 0)
