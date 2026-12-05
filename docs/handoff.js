// Browser/Node port of handoff.py. tests/test_handoff.py checks the output text is identical to Python's.
(function (root) {
  const SECRET = /\b(password|passcode|pin|cvv|cvc|otp|api key|secret key|card number)\b/i;
  const KINDS = ["task_done", "open", "preference", "account", "note"];
  const day = (s) => { const [y, m, d] = s.split("-").map(Number); return Math.round(Date.UTC(y, m - 1, d) / 86400000); };
  const norm = (t) => t.toLowerCase().replace(/[0-9]+/g, "").replace(/\s+/g, " ").trim();
  function cadence(gaps) {
    const s = [...gaps].sort((a, b) => a - b), n = s.length;
    const med = n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2;
    let name;
    if (med <= 2) name = "daily"; else if (med >= 5 && med <= 9) name = "weekly"; else if (med >= 12 && med <= 16) name = "every two weeks";
    else if (med >= 27 && med <= 33) name = "monthly"; else name = `irregular (about every ${Math.floor(med + 0.5)} days)`;
    return [name, med];
  }
  function splitEvents(events) {
    const keep = [], bad = []; let redacted = 0;
    for (const ev of events) {
      if (!KINDS.includes(ev.kind) || !ev.text || !ev.date) { bad.push(ev); continue; }
      if (SECRET.test(ev.text)) { redacted++; continue; }
      keep.push(ev);
    }
    return [keep, redacted, bad];
  }
  function recurring(events, asOf) {
    const groups = new Map();
    for (const ev of events) if (ev.kind === "task_done") { const k = norm(ev.text); if (!groups.has(k)) groups.set(k, []); groups.get(k).push(ev); }
    const out = [];
    for (const g of groups.values()) {
      if (g.length < 3) continue;
      const days = g.map((e) => day(e.date)).sort((a, b) => a - b);
      const gaps = days.slice(1).map((b, i) => b - days[i]);
      const [name, med] = cadence(gaps);
      let last = g[0]; for (const e of g) if (e.date > last.date) last = e;
      out.push([g[0].text, name, last.date, day(asOf) - days[days.length - 1] > 1.5 * med, g.length]);
    }
    return out.sort((a, b) => (a[0].toLowerCase() < b[0].toLowerCase() ? -1 : a[0].toLowerCase() > b[0].toLowerCase() ? 1 : 0));
  }
  const byDate = (a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0);
  function build(pb, activity) {
    const asOf = activity.as_of, [ev, redacted, bad] = splitEvents(activity.events), s = pb.sections, sec = (n) => s[n] || [];
    const L = [`# Handoff: ${pb.title.replace("Playbook: ", "")}`, `As of ${asOf}. Built from the playbook and ${ev.length} log lines. Review before you rely on it.`, ""];
    L.push("## Who and how to work with them", ...sec("Who").map((x) => `- ${x}`), `- Tone: ${sec("Tone").join(" ")}`);
    L.push("", "## Never", ...sec("Never").map((x) => `- ${x}`), "", "## Approval", ...sec("Approval").map((x) => `- ${x}`), "");
    L.push("## Recurring tasks (seen 3 or more times)");
    const rec = recurring(ev, asOf);
    if (rec.length) for (const [t, c, d, late, n] of rec) L.push(`- ${t}: ${c}, last done ${d}, done ${n} times` + (late ? " **OVERDUE, check first**" : "")); else L.push("- none found");
    L.push("", "## Open items");
    const opens = ev.filter((e) => e.kind === "open").sort(byDate);
    for (const e of opens) {
      const age = day(asOf) - day(e.date), tags = [];
      if (e.due && day(e.due) < day(asOf)) tags.push(`**PAST DUE since ${e.due}**`); else if (e.due) tags.push(`due ${e.due}`); else tags.push("no due date");
      tags.push(e.owner ? `owner ${e.owner}` : "no owner");
      L.push(`- ${e.text} (open ${age} days; ${tags.join(", ")})`);
    }
    if (!opens.length) L.push("- none found");
    L.push("", "## Preferences noted in the log");
    const pr = ev.filter((e) => e.kind === "preference" || e.kind === "note").sort(byDate);
    if (pr.length) for (const e of pr) L.push(`- ${e.text} (${e.date})`); else L.push("- none found");
    L.push("", "## Accounts and tools (names only, never logins)", ...sec("Channels").map((x) => `- ${x}`));
    for (const e of ev.filter((e) => e.kind === "account").sort((a, b) => (a.text < b.text ? -1 : a.text > b.text ? 1 : 0))) L.push(`- ${e.text}`);
    L.push("", "## Not found");
    const nf = [];
    if (!rec.length) nf.push("No recurring tasks were detected.");
    if (!opens.length) nf.push("No open items in the log. Ask the client what is still pending.");
    const miss = opens.filter((e) => !e.owner || !e.due);
    if (miss.length) nf.push(`${miss.length} open item(s) have no owner or no due date: confirm with the client.`);
    if (!ev.some((e) => e.kind === "account")) nf.push("No accounts listed in the log.");
    if (ev.length) { let last = ev[0].date; for (const e of ev) if (e.date > last) last = e.date; if (day(asOf) - day(last) > 14) nf.push(`The log has no entries for ${day(asOf) - day(last)} days.`); }
    if (redacted) nf.push(`${redacted} log line(s) mentioned a secret and were left out. Ask the client to share access through a password manager, not this note.`);
    if (bad.length) nf.push(`${bad.length} log line(s) were skipped (unknown type or missing text or date).`);
    nf.push("Anything the VA did not write down is not here.");
    L.push(...nf.map((x) => `- ${x}`));
    return L.join("\n") + "\n";
  }
  const api = { build, splitEvents };
  if (typeof module !== "undefined") module.exports = api; else root.Handoff = api;
})(this);
