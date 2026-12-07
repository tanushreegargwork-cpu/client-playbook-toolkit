"""Send ONE reply you have approved, from your own Gmail. Self-run, private. Never automatic.

Flow: you write a draft file (see docs/GMAIL.txt), run `show` to read the exact text and get its approval code,
edit the file as often as you like (redraft; each edit changes the code), then run `send` and type the code back.
Only the exact text you saw can be sent: the code is a hash of recipient, subject and body. Change one character and it no longer matches.
Permission asked: https://www.googleapis.com/auth/gmail.send only. That scope can send mail. It cannot read, list, change or delete mail.
(Reading uses the separate read-only script gmail_import.py with its own consent.) Online access only, no refresh token, token stays in memory.
One recipient, no cc or bcc, no attachments. send() refuses to run without a person typing the code at a terminal.
NOT tested against a real Gmail account. The tests use a fake server."""
import base64, hashlib, json, pathlib, sys, urllib.parse
from email.message import EmailMessage
import gmail_import as gi

SCOPE = "https://www.googleapis.com/auth/gmail.send"
SEND_URL = gi.API + "/messages/send"


def parse(text):
    head, _, body = text.partition("\n\n")
    h = {}
    for line in head.splitlines():
        k, _, v = line.partition(":"); h[k.strip().lower()] = v.strip()
    if set(h) - {"to", "subject", "in-reply-to"}: raise ValueError("only To, Subject and In-Reply-To headers are allowed (no cc/bcc)")
    to = h.get("to", "")
    if not to or any(c in to for c in ",;\n") or to.count("@") != 1: raise ValueError("exactly one recipient address is required")
    if not h.get("subject"): raise ValueError("subject is required")
    if not body.strip(): raise ValueError("body is empty")
    return {"to": to, "subject": h["subject"], "in_reply_to": h.get("in-reply-to", ""), "body": body.strip() + "\n"}


def code(d):
    return hashlib.sha256(json.dumps([d["to"], d["subject"], d["body"]]).encode()).hexdigest()[:10]


def show(d):
    return f"To: {d['to']}\nSubject: {d['subject']}\n\n{d['body']}\nApproval code: {code(d)}"


def auth_url(client_id, redirect, state):
    return gi.auth_url(client_id, redirect, state).replace(urllib.parse.quote(gi.SCOPE, safe=""), urllib.parse.quote(SCOPE, safe=""))


def build_raw(d):
    m = EmailMessage(); m["To"] = d["to"]; m["Subject"] = d["subject"]
    if d["in_reply_to"]: m["In-Reply-To"] = d["in_reply_to"]; m["References"] = d["in_reply_to"]
    m.set_content(d["body"])
    return base64.urlsafe_b64encode(bytes(m)).decode()


def send(d, typed_code, token, http=None, is_tty=None):
    """Sends only if the typed code matches the exact text, and a person is at a terminal."""
    if not (sys.stdin.isatty() if is_tty is None else is_tty): raise PermissionError("a person must type the approval code at a terminal")
    if typed_code.strip() != code(d): raise PermissionError("approval code does not match this exact draft")
    body = json.dumps({"raw": build_raw(d)}).encode()
    return (http or gi._http)(SEND_URL, body, {"Authorization": "Bearer " + token, "Content-Type": "application/json"})


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("show", "send"):
        sys.exit("usage: python3 gmail_send.py show <draft.txt>   |   python3 gmail_send.py send <draft.txt> <client_secret.json>")
    d = parse(pathlib.Path(sys.argv[2]).read_text()); print(show(d))
    if sys.argv[1] == "send":
        if len(sys.argv) < 4: sys.exit("client_secret.json path needed")
        typed = input("\nType the approval code to send exactly this email (anything else cancels): ")
        if typed.strip() != code(d): sys.exit("Cancelled. Nothing was sent.")
        raw = json.loads(pathlib.Path(sys.argv[3]).read_text()); client = raw.get("installed") or raw.get("web") or raw
        c, redirect = gi.consent(client, build=auth_url)
        token = gi.get_token(client, c, redirect)
        r = send(d, typed, token)
        print("Sent. Gmail message id:", r.get("id"))
