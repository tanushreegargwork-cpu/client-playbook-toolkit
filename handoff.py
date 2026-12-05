"""Handoff builder. Reads a client's playbook plus a fake activity log and writes a handoff note for the next VA.
It only reports what is in the log. Anything it cannot find is listed under 'Not found'.
Lines that mention a secret (password, PIN, card code, API key) are left out and only counted."""
import re, datetime

SECRET = re.compile(r"\b(password|passcode|pin|cvv|cvc|otp|api key|secret key|card number)\b", re.I)
KINDS = ("task_done", "open", "preference", "account", "note")

def day(s): return datetime.date.fromisoformat(s).toordinal()
def norm(t): return re.sub(r"\s+", " ", re.sub(r"[0-9]+", "", t.lower())).strip()

def cadence(gaps):
    s = sorted(gaps); med = s[len(s) // 2] if len(s) % 2 else (s[len(s) // 2 - 1] + s[len(s) // 2]) / 2
    if med <= 2: name = "daily"
    elif 5 <= med <= 9: name = "weekly"
    elif 12 <= med <= 16: name = "every two weeks"
    elif 27 <= med <= 33: name = "monthly"
    else: name = f"irregular (about every {int(med + 0.5)} days)"
    return name, med

def split_events(events):
    keep, redacted, bad = [], 0, []
    for ev in events:
        if ev.get("kind") not in KINDS or not ev.get("text") or not ev.get("date"):
            bad.append(ev); continue
        if SECRET.search(ev["text"]): redacted += 1; continue
        keep.append(ev)
    return keep, redacted, bad

def recurring(events, as_of):
    groups = {}
    for ev in events:
        if ev["kind"] == "task_done": groups.setdefault(norm(ev["text"]), []).append(ev)
    out = []
    for g in groups.values():
        if len(g) < 3: continue
        days = sorted(day(e["date"]) for e in g)
        name, med = cadence([b - a for a, b in zip(days, days[1:])])
        last = max(g, key=lambda e: e["date"])
        late = day(as_of) - days[-1] > 1.5 * med
        out.append((g[0]["text"], name, last["date"], late, len(g)))
    return sorted(out, key=lambda r: r[0].lower())

def build(pb, activity):
    as_of = activity["as_of"]; ev, redacted, bad = split_events(activity["events"])
    L = [f"# Handoff: {pb['title'].replace('Playbook: ', '')}", f"As of {as_of}. Built from the playbook and {len(ev)} log lines. Review before you rely on it.", ""]
    s = pb["sections"]
    L += ["## Who and how to work with them", *[f"- {x}" for x in s.get("Who", [])], f"- Tone: {' '.join(s.get('Tone', []))}"]
    L += ["", "## Never", *[f"- {x}" for x in s.get("Never", [])], "", "## Approval", *[f"- {x}" for x in s.get("Approval", [])], ""]
    L.append("## Recurring tasks (seen 3 or more times)")
    rec = recurring(ev, as_of)
    L += [f"- {t}: {c}, last done {d}, done {n} times" + (" **OVERDUE, check first**" if late else "") for t, c, d, late, n in rec] or ["- none found"]
    L += ["", "## Open items"]
    opens = sorted([e for e in ev if e["kind"] == "open"], key=lambda e: e["date"])
    for e in opens:
        age = day(as_of) - day(e["date"]); tags = []
        if e.get("due") and day(e["due"]) < day(as_of): tags.append(f"**PAST DUE since {e['due']}**")
        elif e.get("due"): tags.append(f"due {e['due']}")
        else: tags.append("no due date")
        tags.append(f"owner {e['owner']}" if e.get("owner") else "no owner")
        L.append(f"- {e['text']} (open {age} days; " + ", ".join(tags) + ")")
    if not opens: L.append("- none found")
    L += ["", "## Preferences noted in the log"]
    pr = sorted([e for e in ev if e["kind"] == "preference" or (e["kind"] == "note")], key=lambda e: e["date"])
    L += [f"- {e['text']} ({e['date']})" for e in pr] or ["- none found"]
    L += ["", "## Accounts and tools (names only, never logins)", *[f"- {x}" for x in s.get("Channels", [])]]
    for e in sorted([e for e in ev if e["kind"] == "account"], key=lambda e: e["text"]): L.append(f"- {e['text']}")
    L += ["", "## Not found"]
    nf = []
    if not rec: nf.append("No recurring tasks were detected.")
    if not opens: nf.append("No open items in the log. Ask the client what is still pending.")
    miss = [e for e in opens if not e.get("owner") or not e.get("due")]
    if miss: nf.append(f"{len(miss)} open item(s) have no owner or no due date: confirm with the client.")
    if not any(e["kind"] == "account" for e in ev): nf.append("No accounts listed in the log.")
    last = max((e["date"] for e in ev), default=None)
    if last and day(as_of) - day(last) > 14: nf.append(f"The log has no entries for {day(as_of) - day(last)} days.")
    if redacted: nf.append(f"{redacted} log line(s) mentioned a secret and were left out. Ask the client to share access through a password manager, not this note.")
    if bad: nf.append(f"{len(bad)} log line(s) were skipped (unknown type or missing text or date).")
    nf.append("Anything the VA did not write down is not here.")
    L += [f"- {x}" for x in nf]
    return "\n".join(L) + "\n"
