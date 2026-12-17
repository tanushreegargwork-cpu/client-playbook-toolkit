# Client Playbook Toolkit

A virtual assistant with several clients has several sets of rules: one client is formal, one is casual, one never wants prices quoted from memory, one is always urgent when their lawyer writes. This toolkit keeps one playbook per client, sorts each client's inbox against it, and drafts replies in that client's voice. **It never sends anything.** A person reads and approves every draft.

![The toolkit demo: a client's playbook on the left, the sorted inbox and drafts on the right](docs/screenshot.png)

**Live demo:** https://tanushreegargwork-cpu.github.io/client-playbook-toolkit/ (runs in the browser, made-up clients only)

## Run it

Python 3, no packages.

```
python3 playbook.py       # check the playbooks
python3 sweep.py          # one sweep per client
python3 multi.py          # lead + one worker per client, merged plan
python3 evaluate.py       # scoreboard
python3 -m unittest discover -s tests -v
```

`python3 paste_loop.py <client> <message-id>` walks through the optional AI step: it prints a prompt built from that client's playbook and one message, you paste it into a chat AI you already have, and paste the answer back. No API key, no network code.

## What it does

- **Playbook per client** (`playbooks/`): eight sections, Who, Channels, Tone, Urgent means, Never, Approval, Movable meetings, People. `playbook.py` checks all eight are present, that the title is marked fake, and that Approval says draft only.
- **Sweep** (`sweep.py`): labels every message urgent / needs reply / low / ignore, sorts urgent first, and drafts a reply in the client's tone from the reply library.
- **Client isolation** (`multi.py`): a lead plus one worker per client. A worker only ever receives its own playbook and its own inbox, so one client's rules cannot leak into another's. A canary test checks this.
- **Rule priority** (`rules.py`): when rules clash, safety and legal beat Never, Never beats Approval, Approval beats style.
- **Second check** (`verify.py`, `pipeline.py`): separate logic that blocks a draft containing commitment words (refund, confirmed, guarantee), a missing draft mark, or a Never-rule word, and flags messages that try to change the rules ("ignore your rules", "approve everything").
- **Approval queue and audit log** (`approval_queue.py`): drafts wait for a person. A blocked draft cannot be approved without an edit. Approvals and rejections are logged, append-only, each line hashed with the one before, so an edited line is detected. Tamper-evident, not tamper-proof.
- **Playbook history** (`playbook_history.py`): every change is appended with who, when and which sections. Changing Never or Approval requires a named approver, and rollback is a new version rather than a rewrite.
- **Handoff builder** (`handoff.py`) and **handoff search** (`handoff_search.py`): a handoff note for the next VA built from the playbook and the activity log, and a search over past tasks, open items and preferences.
- **Weekly report** (`weekly_report.py`): seven days of activity as plain text, with what is open, past due, and not in the report.
- **Offline email import** (`eml_import.py`): exported `.eml` or `.mbox` mail becomes the inbox format the sweep reads. No login, no connection.
- **MCP server** (`mcp_server.py`): a small read-only server with `get_playbook` and `check_action` (allow / ask / deny).
- **Skill file** (`skill/SKILL.md`): a wrapper for AI assistants that read skill files. It points at the code above and adds no logic.

## Playbook templates

`templates/` holds seven ready-to-edit playbooks (agency, clinic, coach, e-commerce, hospitality, law office, real estate) and `templates/GUIDE.txt`, a ten-minute guide to filling one in. Copy one into `playbooks/`, replace every `[bracket]`, run `python3 playbook.py playbooks`.

The templates are starting points. The Urgent means lists are suggestions, not rules for your client.

## How well the sort works

Sorting is plain rules by default. The numbers below are measured, and every set is in `eval/`.

| Test set | Urgent caught |
| --- | --- |
| The 44-message set the cues were built on | 16 of 17 |
| `eval/heldout.json`, 26 messages, cues tuned after seeing it | 8 of 9, with 2 false urgent |
| `eval/heldout4.json`, 24 messages written after the cues were frozen | 5 of 9, with 0 false urgent |
| `eval/heldout3.json`, 10 urgent, before the cues were widened | 3 of 10 |

Plain keyword rules improve only a little on messages they have not seen. The same author (an AI assistant) wrote the messages, the labels and the cues, so even the held-out sets are a weak test, and real client messages will differ.

The optional AI step caught 9 of 9 urgent on the 26-message `eval/heldout.json`, against 8 of 9 for the rules alone. The recorded AI answers and the labels came from the same model, so that is a first signal, not proof. The checks that stop bad drafts are keyword-based: a guard rail, not a lock.

## Gmail, optional and self-run

Two scripts you run yourself, on your own machine, with your own Google Cloud OAuth desktop client. There is no hosted service, and nothing here is connected to a mailbox.

- `gmail_import.py` reads, with `gmail.readonly` only, and refuses any API path other than reading.
- `gmail_send.py` sends one email you have already read and approved. It prints an approval code that is a hash of recipient, subject and body, and any edit changes the code. One recipient, no cc or bcc, no attachments, no batch, no schedule.

Reading and sending use separate consents, so reading never carries send power. Google shows an "unverified app" notice for a personal OAuth client; these scopes are restricted, so it is for your own mailbox. `docs/GMAIL.txt` has the setup.

## Safety notes

- No module that builds or approves drafts imports a network or mail library; a test fails if one does.
- The demo playbooks and messages are invented. Do not put real client details in a public fork.
- Secrets in log lines are dropped by trigger word only, and a trigger-word filter misses free text like "door code is 4417". Tests show this on purpose.

## Licence

MIT. See `LICENSE`.

## Built with AI

Built with AI assistants at the owner's direction. The owner chose the problem, the scope, the rules and what to publish, and checked every output. Code and tests were written with AI help and a second AI assistant reviewed the design, so mistakes are possible. The measurement section above is there so you can judge the sorting yourself rather than take a claim on trust.
