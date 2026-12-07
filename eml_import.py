"""Offline email import. Reads exported .eml files or an .mbox file and writes the inbox format sweep.py reads.
No network, no login, no Gmail connection: you export mail yourself (for example Gmail Takeout) and point this at the file.
Attachments are ignored. Lines that mention a secret are dropped and counted. It reads files and sends nothing."""
import email, email.policy, email.utils, json, mailbox, pathlib, re, sys
import handoff

MAX = 600


def _body(msg):
    part = msg.get_body(preferencelist=("plain", "html"))
    if part is None: return ""
    text = part.get_content()
    if part.get_content_type() == "text/html":
        text = re.sub(r"(?is)<(script|style).*?</\1>", " ", text)
        text = re.sub(r"<[^>]+>", " ", text)
    return text


def _clean(body):
    kept, dropped = [], 0
    for ln in body.splitlines():
        s = ln.strip()
        if not s or s.startswith(">"): continue
        if s.startswith("On ") and s.endswith("wrote:"): break
        if s == "--" or s.startswith("-----Original"): break
        if handoff.SECRET.search(s): dropped += 1; continue
        kept.append(s)
    return re.sub(r"\s+", " ", " ".join(kept)).strip(), dropped


def to_row(msg, n, prefix="e"):
    name, addr = email.utils.parseaddr(str(msg.get("From", "")))
    sender = name or addr or "unknown"
    subject = re.sub(r"\s+", " ", str(msg.get("Subject", ""))).strip()
    body, dropped = _clean(_body(msg))
    text = (subject + ". " + body).strip(". ") if subject else body
    return {"id": f"{prefix}{n}", "from": sender, "text": text[:MAX]}, dropped


def load(path):
    p = pathlib.Path(path)
    if p.is_dir(): files = sorted(p.glob("*.eml")); msgs = [email.message_from_bytes(f.read_bytes(), policy=email.policy.default) for f in files]
    elif p.suffix == ".mbox": mb = mailbox.mbox(str(p)); msgs = [email.message_from_bytes(m.as_bytes(), policy=email.policy.default) for m in mb]; mb.close()
    else: msgs = [email.message_from_bytes(p.read_bytes(), policy=email.policy.default)]
    rows, dropped = [], 0
    for i, m in enumerate(msgs, 1):
        r, d = to_row(m, i); rows.append(r); dropped += d
    return rows, dropped


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit("usage: python3 eml_import.py <file.eml|folder|file.mbox> <out.json>")
    rows, dropped = load(sys.argv[1])
    pathlib.Path(sys.argv[2]).write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    print(f"{len(rows)} messages written to {sys.argv[2]}; {dropped} line(s) mentioning a secret were dropped")
