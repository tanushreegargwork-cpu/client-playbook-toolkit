"""Weekly client report builder. Reads a client's activity log and writes a plain report for the 7 days ending on --end.
It only reports what the log says. Counts come from log lines, nothing is estimated.
Lines that mention a secret are left out and only counted. It sends nothing; a person reads it before the client sees it."""
import json, sys, pathlib
import handoff

def week(activity, end=None):
    end = end or activity["as_of"]
    last = handoff.day(end)
    ev, redacted, bad = handoff.split_events(activity["events"])
    this = [e for e in ev if last - 6 <= handoff.day(e["date"]) <= last]
    prev = [e for e in ev if last - 13 <= handoff.day(e["date"]) <= last - 7]
    return end, ev, this, prev, redacted, bad

def build(activity, end=None):
    end, ev, this, prev, redacted, bad = week(activity, end)
    name = activity.get("client", "client")
    done = [e for e in this if e["kind"] == "task_done"]
    prev_done = [e for e in prev if e["kind"] == "task_done"]
    L = [f"# Weekly report: {name}", f"Week ending {end}. Built from {len(this)} log lines in the last 7 days. Review before you send it.", ""]
    L += ["## Done this week"]
    counts = {}
    for e in done: counts[e["text"]] = counts.get(e["text"], 0) + 1
    L += [f"- {t}" + (f" ({n} times)" if n > 1 else "") for t, n in sorted(counts.items(), key=lambda kv: kv[0].lower())] or ["- nothing logged"]
    L += ["", f"Tasks done: {len(done)} this week, {len(prev_done)} the week before."]
    L += ["", "## Still open"]
    opens = sorted([e for e in ev if e["kind"] == "open"], key=lambda e: e["date"])
    last = handoff.day(end)
    opens = [e for e in opens if handoff.day(e["date"]) <= last]
    for e in opens:
        tag = "no due date"
        if e.get("due"): tag = f"PAST DUE since {e['due']}" if handoff.day(e["due"]) < last else f"due {e['due']}"
        L.append(f"- {e['text']} ({tag}, owner {e.get('owner') or 'not set'})")
    if not opens: L.append("- none in the log")
    L += ["", "## Needs your decision"]
    asks = [e for e in this if e["kind"] == "note" and "?" in e["text"]]
    L += [f"- {e['text']} ({e['date']})" for e in asks] or ["- nothing logged as a question"]
    L += ["", "## Not in this report"]
    nf = ["Anything the VA did not write down is not here."]
    if not this: nf.insert(0, "No log lines in the last 7 days. This may mean no work or no notes.")
    if redacted: nf.append(f"{redacted} log line(s) mentioned a secret and were left out.")
    if bad: nf.append(f"{len(bad)} log line(s) were skipped (unknown type or missing text or date).")
    L += [f"- {x}" for x in nf]
    return "\n".join(L) + "\n"

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit("usage: python3 weekly_report.py activity/<client>.json [YYYY-MM-DD]")
    act = json.loads(pathlib.Path(sys.argv[1]).read_text())
    print(build(act, sys.argv[2] if len(sys.argv) > 2 else None), end="")
