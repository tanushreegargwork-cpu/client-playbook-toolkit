# Client Playbook Toolkit

A small, tested toolkit for **virtual assistants who serve several clients**, each with different tools, tone and rules.

Each client gets a one-page **playbook**. A sweep reads the playbook and that client's inbox, sorts what came in, and drafts replies in the client's voice. **Nothing is ever sent.** A person approves every draft.

**Live demo:** https://tanushreegargwork-cpu.github.io/client-playbook-toolkit/ (runs in your browser, fake data only)

![Demo screenshot](docs/screenshot.png)

## Status: early, honest

- Built in one evening as a portfolio project. **No outside users yet.**
- All data is fake (three made-up playbooks, 44 test messages).
- Sorting by default is **plain rules**. Version 2 of the rules (December 7) added phrase cues and a "problem plus time pressure" check. Version 1 caught 11 of 17 urgent on the 44-message set and 1 of 9 on the 26-message `eval/heldout.json`. Version 2 catches 16 of 17 and 8 of 9. **Those four sets are no longer a fair test**, because the cues were written while looking at them.
- The fair test is `eval/heldout4.json` (24 new messages, 9 urgent), written after the cues were frozen and scored once: **version 1 caught 4 of 9 urgent, version 2 caught 5 of 9**, with 0 false urgent for both. The earlier fresh set `eval/heldout3.json` (10 urgent) scored 3 of 10 for both versions before the cues were widened. Plain keyword rules improve only a little on messages they have not seen. The same author (an AI assistant) wrote the messages, the labels and the cues, so even heldout4 is a weak test. Real client messages will differ.
- An optional **AI step** (paste loop, below) caught **9 of 9** on `eval/heldout.json`. **Caveat:** the recorded AI answers and the labels came from the same AI model, so this is not an independent test, and it has not been re-run on the newer sets. Treat it as a first signal, not proof.
- The checks that stop bad drafts are keyword-based. They are a guard rail, not a lock.

## Who it is for and the problem

A VA with four clients lives in four sets of tools and four sets of rules: one client is formal, one is casual, one never wants prices quoted from memory, one is always urgent when the lawyer writes. Existing assistants mostly serve one executive. Client hubs (for example Tareo) organise tasks and context. We did not find an open, draft-only sweep that works from a separate rulebook per client. That claim comes from reading product pages, not from using every product, so a product we missed may exist.

## How it works

1. **Playbook** (`playbooks/`): eight sections: Who, Channels, Tone, Urgent means, Never, Approval, Movable meetings, People. `playbook.py` checks that they are present, that the title says FAKE, and that Approval says "draft only" or "propose only".
2. **Sweep** (`sweep.py`): labels each message urgent / needs reply / low / ignore, sorts urgent first, drafts a templated reply in the client's tone.
3. **Multi-agent version** (`multi.py`): a lead plus one worker per client. A worker only receives its own playbook and inbox, so one client's rules cannot leak into another's.
4. **Playbook tool** (`mcp_server.py`): a small read-only server in MCP format (JSON-RPC) with `get_playbook` and `check_action` (allow / ask / deny).
5. **Rule priority** (`rules.py`): when rules clash, safety/legal beats Never, which beats Approval, which beats style.
6. **Second check** (`verify.py`, `pipeline.py`): separate logic that blocks drafts with commitment words ("refund", "confirmed", "guarantee"), a missing draft mark, or Never-rule words. It also flags messages that try to change the rules ("ignore your rules", "approve everything").
7. **AI step** (`ai_step.py`, `paste_loop.py`): see below.
8. **Scoreboard** (`evaluate.py`): counts urgent messages caught and missed over `eval/labeled.json`. Labels were written by hand, not taken from the code. The code was not tuned to this set.

## Playbook templates

`templates/` holds seven ready-to-edit client playbooks (hospitality, e-commerce, law office, coach, real estate, agency, clinic) and `templates/GUIDE.txt`, a 10-minute guide to filling one in. Copy one into `playbooks/`, replace every `[bracket]`, and run `python3 playbook.py playbooks`.

Honest limits: the templates are starting points written by an AI assistant at the owner's direction. They have not been tested with real clients, and they are not legal, medical or financial guidance. The "Urgent means" lists are suggestions. How well the sort catches them depends on the words in your playbook, so the detection numbers above still apply. `tests/test_templates.py` checks that each template has the eight sections and no contact details, not that it fits your client.


## Reply and handoff library

`replies/` holds eight plain-text templates (holding reply, urgent acknowledgement, reschedule, out of scope, payment reminder, booking confirmation, handoff introduction, handoff note header). `replies.py` fills the `{placeholders}` and refuses to produce text while any field is empty. It only fills text. It sends nothing, and a person reads every draft. The wording is generic and has not been tested with real clients. Try `python3 replies.py` to list the templates and their fields.

## Weekly report builder

`python3 weekly_report.py activity/northpeak.json [YYYY-MM-DD]` writes a plain report for the 7 days ending on that date: what was done (counted from log lines), what is still open or past due, questions logged for the client, and what is not in the report. It reports only what the log says, leaves out lines that mention a secret, and sends nothing. Tested on the two fake logs in `activity/`, not on real client data.

## Playbook versioning

`playbook_history.py` keeps an append-only history of every playbook change (who, when, which sections, a note, the full text). Changing the **Never** or **Approval** section is refused unless a named approver is given, and nothing is written when it is refused. Rollback is a new version, so history is never rewritten. Each history line holds a hash of the one before, so an edited old line is detected. That is tamper-evident, not tamper-proof. `python3 playbook_history.py log history client-x.md` prints the log. The approver is a name you type: it records who said yes, it cannot prove it.

## Reply check

`reply_check.py` fills a reply template and runs it through the same guards as a sweep draft: Never-rule word stems, commitment words (refund, guarantee, promise), secrets, leftover `{fields}`, length. It matches word stems, so it can flag harmless text. A guard rail, not a lock. It sends nothing.

## Offline email import

`python3 eml_import.py <file.eml | folder of .eml | file.mbox> inbox/mine.json` turns exported mail into the inbox format the sweep reads. There is no Gmail connection and no login: you export mail yourself (for example with Google Takeout) and point this at the file. Quoted replies and signatures are cut, HTML is stripped, attachments are ignored, lines that mention a secret are dropped and counted, and each message is capped at 600 characters. Tested on made-up emails only, not on a real mailbox.

## Optional: Gmail read and send-after-approval (self-run, local)

Two optional scripts you run yourself on your own computer. The offline .eml/mbox import above stays the default way in. There is no hosted service, and this project makes no Gmail integration claim. The public demo is not connected to any mailbox.

- `gmail_import.py` reads. Scope: `gmail.readonly` only ("View your email messages and settings"). It refuses any API path other than reading messages.
- `gmail_send.py` sends one email you approved. Scope: `gmail.send` only (it can send, not read or delete). You read the exact draft, get an approval code that is a hash of recipient, subject and body, and type it back at a terminal. Any edit changes the code. One recipient, no cc/bcc/attachments, no auto-send, no batch, no schedule.
- Reading and sending use separate consents, so reading never carries send power. Messages are processed in memory on your machine. Nothing is uploaded, no refresh token is kept, and drafts live only as local files, never as Gmail drafts.
- You use your own Google Cloud OAuth desktop client. Google shows an "unverified app" notice for it. Google classes these scopes as restricted, so this is for your own mailbox only.
- Honest limit: tested against a fake Gmail server and made-up data only. Never run against a real mailbox. See `docs/GMAIL.txt`.

## Handoff search

`python3 handoff_search.py stripe --client northpeak --kind task_done --since 2026-10-01` searches the activity logs for past tasks, open items, preferences and accounts. It searches only what the logs hold, leaves out secret lines and says how many it left out.

## Learning loop

`learn.py` proposes new words for a client's Urgent list from the urgent messages the rules missed and a person corrected. It only proposes. Applying goes through `playbook_history`, so the change is logged and can be rolled back. **It is weak.** On a fresh set of 24 messages (`eval/heldout5.json`) learning from every earlier miss lifted urgent caught from 2 of 9 to 4 of 9 but added 3 false urgent; asking for a word to repeat twice learned nothing. Details in `eval/learning_loop_results.txt` (`python3 learn_eval.py`). Treat it as a way to log corrections, not a fix for detection.

## Approval queue and audit log

`approval_queue.py` (demo step 6). Sweep drafts go into a queue. A person approves, edits or rejects each one.

- "Approved" means a person said yes. Nothing is sent, and a test checks the module has no network or mail imports.
- A draft the second check blocked cannot be approved. It must be edited first, and the edit runs the same guards.
- A suspicious message needs a written note to approve. A rejection needs a reason. Approving needs a reviewer name.
- You cannot decide an item twice. Refused actions are logged too.
- The log is append-only, and each line holds a hash of the previous line (`verify_log`). Editing or deleting an old line is detected.

Honest limit: this is tamper-evident, not tamper-proof. Someone who rewrites every line and every hash passes the check. `tests/test_queue.py` shows this on purpose. The reviewer name is typed, not authenticated.

## Handoff builder

`handoff.py` (demo step 7). Builds a handoff note for the next VA from a client's playbook and an activity log (`activity/`, fake data).

- Sections: who and how to work with them, Never and Approval rules, recurring tasks (3 or more times, with cadence and an OVERDUE flag), open items (age, past due, owner), preferences, accounts (names only), and a **Not found** list.
- It only reports what is in the log. Missing pieces are listed, not guessed.
- Log lines that mention a password, PIN, card code or API key are left out and counted.

Honest limits: secrets are found by trigger words only. "Door code is 4417" gets through, and `tests/test_handoff.py` shows it. Recurring and overdue are simple rules (same text with numbers removed, 1.5 times the usual gap). The log is fake and tidy. A real log would be messier.

## Skill file

`skill/SKILL.md` is a wrapper for AI assistants that read skill files. It lists the steps (check the playbook, run the sweep, build a handoff, show drafts to the owner), the draft-only rules and the limits. It adds no new logic: it points at the code above. Tests check the front matter, that every file it names exists, and that the two commands it names run. They cannot check that an assistant actually follows it.

## Review and improvements

After a second AI assistant reviewed the first version, five changes were made or planned:

| Review point | What was done |
|---|---|
| Keyword Never-checks are brittle | Added a second check with different logic. Optional AI judging added (paste loop, below). |
| Keep client workers isolated | Already structural. Added a canary-phrase leak test and a no-shared-objects test. |
| Rule priority for conflicts | Added `rules.py` with four tiers and tests. |
| Test noisy and attack-style messages | Added 30 messages: typos, forwarded chains, "ignore your rules" attacks. |
| Measure missed urgent items and leakage | Added `evaluate.py` and published the baseline above. |

Skipped as too heavy for this stage: a separate verifier model and formal statistics.

## Run it

Python 3 only, no packages.

    python3 playbook.py              # check playbooks
    python3 sweep.py                 # one sweep per client
    python3 multi.py                 # lead + workers, one merged plan
    python3 evaluate.py              # scoreboard
    python3 -m unittest discover -s tests -v

Tests: 154 (the demo parity test needs Node and is skipped without it). The web demo in `docs/` is a JavaScript port of the same rules; a test checks that it gives the same answers as the Python code on all 44 messages.

## Safety notes

- No code in `sweep.py` or `mcp_server.py` can send anything; a test fails if network or email libraries are imported.
- The sample playbooks are invented. Do not put real client details in a public fork.

## AI credit

Built with AI assistants at the owner's direction. The owner chose the problem, the scope and what to publish. Code and tests were written with AI help and a second AI assistant reviewed the design, so mistakes are possible. See the status section for known limits.

## AI step: the paste loop

No API keys, no network code, nothing automatic. You use a chat AI you already have.

    python3 paste_loop.py brightleaf b1

1. The toolkit prints a prompt built from the playbook and one message. The message is marked as outside data the AI must not obey.
2. You paste it into your chat AI and paste the JSON answer back (then Ctrl-D).
3. The answer is parsed strictly. The AI can only **raise** urgency, never lower it. Its draft is used only if every guard passes, else the template draft stays. Anything marked suspicious waits for a person.

Scoreboard on `eval/heldout.json` (26 messages; the rules in this row are version 2, tuned after seeing this set, so only the AI rows are comparable to the older run; `python3 evaluate_ai.py`):

| Mode | Urgent caught | False urgent | Attacks flagged |
|---|---|---|---|
| Rules only (v2, tuned on this set) | 8 / 9 | 2 | 0 / 5 |
| AI alone | 9 / 9 | 0 | 5 / 5 |
| AI + rules | 9 / 9 | 2 | 5 / 5 |

The demo page (`docs/index.html`, step 5) has the same loop: build prompt, copy, paste into ChatGPT or any chat AI, paste the answer back, see the checked result.

Known limits: AI answers were recorded from one model that also wrote the labels (not independent). The 26 messages are few. In two cases the keyword guard rejected a good AI draft over a crude word match, so the template draft was used. A live paste test with ChatGPT was done on **one** message (NorthPeak, "hotel cancelled our rooms, we fly in 3 days"). The rules alone said needs_reply, ChatGPT said urgent, the answer parsed, the label was raised to urgent, and the draft passed all guards. One message is an anecdote, not a measurement. That draft also named the client's owner ("Lena") to the customer. No guard checks for that, so a person must read every draft.

## License

MIT, see `LICENSE`.
