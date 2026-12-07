---
name: client-playbook-sweep
description: Use when a virtual assistant works for several clients and needs to sort an inbox and draft replies for one client, following that client's one-page playbook. Draft only. Nothing is sent.
---

# Client playbook sweep

This file is a wrapper. It adds no new logic. It tells an AI assistant which parts of the
client-playbook-toolkit repo to run and what not to do. All data in the repo is fake.

## Steps

1. Pick the client. Read its playbook in `playbooks/` (for example `playbooks/client-northpeak.md`).
2. Check the playbook has every required section: `python3 playbook.py`
3. Sort the inbox and draft replies: `python3 sweep.py`
4. For a handoff note, call `handoff.build(playbook, activity_log)` from `handoff.py`.
5. Put every draft in front of the owner. Do not send anything.

## Rules for the assistant

- Draft only. Never send, post or book. The repo has no send code.
- Follow the playbook's Never list before anything else. If a message clashes with it, stop and ask the owner.
- Do not tell a customer the owner's name or private details unless the playbook allows it.
- Anything that touches money, bookings or a new commitment needs the owner's approval first (see `approval_queue.py`).
- Do not copy passwords, PINs, card codes or API keys into a draft or a note.
- If unsure which client a message belongs to, ask. Do not guess.

## Honest limits

- The sweep uses plain rules, not AI. On a fresh test set it caught 5 of 9 urgent messages (see eval/rules_v2_results.txt). It will miss real ones.
- The secret filter in the handoff builder works on trigger words only and misses some secrets.
- The sample playbooks and inbox are invented. Do not put real client details in a public copy.
- Early project, no outside users yet.

## Files this skill refers to

`playbook.py`, `sweep.py`, `handoff.py`, `approval_queue.py`, `playbooks/`
