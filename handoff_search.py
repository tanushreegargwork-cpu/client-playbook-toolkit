"""Search the activity logs. Find past handoff facts by word, client, kind or date.
It searches only what is in the logs. Lines that mention a secret are left out and counted. Read only."""
import json, pathlib, sys
import handoff

KINDS = handoff.KINDS


def load_logs(folder="activity"):
    return [json.loads(p.read_text()) for p in sorted(pathlib.Path(folder).glob("*.json"))]


def search(logs, query="", client=None, kind=None, since=None, until=None):
    words = [w for w in query.lower().split() if w]
    hits, redacted = [], 0
    for log in logs:
        name = log.get("client", "")
        if client and name.lower() != client.lower(): continue
        keep, red, _ = handoff.split_events(log["events"])
        redacted += red
        for e in keep:
            if kind and e["kind"] != kind: continue
            if since and e["date"] < since: continue
            if until and e["date"] > until: continue
            if all(w in e["text"].lower() for w in words):
                hits.append({"client": name, **e})
    hits.sort(key=lambda h: (h["date"], h["client"]), reverse=True)
    return hits, redacted


def format_hits(hits, redacted):
    lines = [f"{h['date']} {h['client']} {h['kind']}: {h['text']}" for h in hits] or ["no matches"]
    if redacted: lines.append(f"({redacted} log line(s) mentioning a secret were left out of the search)")
    return "\n".join(lines)


if __name__ == "__main__":
    import argparse
    a = argparse.ArgumentParser(); a.add_argument("query", nargs="*"); a.add_argument("--client"); a.add_argument("--kind", choices=KINDS)
    a.add_argument("--since"); a.add_argument("--until"); a.add_argument("--folder", default="activity")
    o = a.parse_args()
    print(format_hits(*search(load_logs(o.folder), " ".join(o.query), o.client, o.kind, o.since, o.until)))
