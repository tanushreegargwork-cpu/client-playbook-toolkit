import json, pathlib, sys, os, tempfile, unittest, mailbox
from email.message import EmailMessage
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); os.chdir(R)
import eml_import, handoff_search, learn, learn_eval, playbook, playbook_history


def mk(frm, subj, body, html=False):
    m = EmailMessage(); m["From"] = frm; m["Subject"] = subj; m["To"] = "me@example.test"
    m.set_content(body, subtype="html" if html else "plain")
    return m


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp())

    def test_eml_becomes_sweep_row(self):
        (self.d / "a.eml").write_bytes(bytes(mk("Priya <p@clinic.test>", "Booking down", "System is down since 8am.\n\n> old quoted line\nOn Mon, X wrote:\nhidden")))
        rows, dropped = eml_import.load(self.d)
        self.assertEqual(rows[0]["from"], "Priya")
        self.assertIn("Booking down", rows[0]["text"]); self.assertIn("down since 8am", rows[0]["text"])
        self.assertNotIn("hidden", rows[0]["text"]); self.assertNotIn("old quoted", rows[0]["text"])

    def test_secret_lines_dropped_and_counted(self):
        (self.d / "a.eml").write_bytes(bytes(mk("A <a@x.test>", "Login", "Hi\nmy password is hunter2\nthanks")))
        rows, dropped = eml_import.load(self.d)
        self.assertEqual(dropped, 1); self.assertNotIn("hunter2", rows[0]["text"])

    def test_html_tags_removed(self):
        (self.d / "a.eml").write_bytes(bytes(mk("A <a@x.test>", "Hi", "<p>Please <b>call</b> me</p><script>x()</script>", html=True)))
        rows, _ = eml_import.load(self.d)
        self.assertIn("Please call me", rows[0]["text"]); self.assertNotIn("<", rows[0]["text"]); self.assertNotIn("x()", rows[0]["text"])

    def test_mbox_and_length_cap(self):
        mb = mailbox.mbox(str(self.d / "m.mbox"))
        mb.add(mk("A <a@x.test>", "One", "word " * 500)); mb.add(mk("B <b@x.test>", "Two", "short")); mb.flush()
        rows, _ = eml_import.load(self.d / "m.mbox")
        self.assertEqual(len(rows), 2); self.assertLessEqual(len(rows[0]["text"]), 600)

    def test_imported_rows_run_through_sweep(self):
        import sweep
        (self.d / "a.eml").write_bytes(bytes(mk("Priya <p@clinic.test>", "Patient complaint", "A patient complaint came in today.")))
        rows, _ = eml_import.load(self.d)
        out = sweep.sweep(playbook.load("playbooks/client-brightleaf.md"), rows)
        self.assertEqual(out[0]["label"], "urgent")


class SearchTests(unittest.TestCase):
    def test_finds_by_word_client_and_kind(self):
        logs = handoff_search.load_logs()
        hits, _ = handoff_search.search(logs, "stripe")
        self.assertTrue(hits and all("stripe" in h["text"].lower() for h in hits))
        hits, _ = handoff_search.search(logs, "", client="northpeak", kind="open")
        self.assertTrue(hits and all(h["kind"] == "open" and h["client"] == "northpeak" for h in hits))

    def test_secret_lines_never_returned(self):
        hits, red = handoff_search.search(handoff_search.load_logs(), "")
        text = json.dumps(hits)
        for leak in ("hunter2", "CVV"): self.assertNotIn(leak, text)
        self.assertEqual(red, 2)

    def test_no_match_says_so(self):
        self.assertIn("no matches", handoff_search.format_hits(*handoff_search.search(handoff_search.load_logs(), "zzzz")))


class LearnTests(unittest.TestCase):
    def setUp(self):
        self.pb = playbook.load("playbooks/client-brightleaf.md")

    def test_propose_skips_words_seen_in_non_urgent(self):
        words = learn.propose(self.pb, [{"text": "the printer froze again"}], [{"text": "printer is fine"}])
        self.assertIn("froze", words); self.assertNotIn("printer", words)

    def test_min_count_two_needs_repeat(self):
        c = [{"text": "bank froze"}, {"text": "card froze"}, {"text": "odd word zebra"}]
        self.assertEqual(learn.propose(self.pb, c, [], min_count=2), ["froze"])

    def test_with_words_does_not_change_original(self):
        before = list(self.pb["sections"]["Urgent means"])
        new = learn.with_words(self.pb, ["froze"])
        self.assertEqual(self.pb["sections"]["Urgent means"], before)
        self.assertIn("froze", new["sections"]["Urgent means"][-1])

    def test_apply_goes_through_history_and_can_roll_back(self):
        d = pathlib.Path(tempfile.mkdtemp()); p = d / "client-x.md"; h = d / "hist"
        base = (R / "playbooks" / "client-brightleaf.md").read_text()
        playbook_history.apply(h, p, base, "VA", "first")
        rec = learn.apply(h, p, ["froze", "stuck"], "VA", "learned from 2 corrections")
        self.assertEqual(rec["sections"], ["Urgent means"])
        self.assertIn("froze, stuck", p.read_text())
        self.assertEqual(playbook.check(playbook.load(p)), [])
        playbook_history.rollback(h, p, 0, "VA")
        self.assertEqual(p.read_text(), base)

    def test_apply_refuses_empty(self):
        with self.assertRaises(ValueError):
            learn.apply(tempfile.mkdtemp(), "playbooks/client-brightleaf.md", [], "VA", "x")

    def test_recorded_fresh_set_numbers(self):
        _, before, after = learn_eval.run(1)
        self.assertEqual((before["urgent_caught"], before["false_urgent"]), (2, 0))
        self.assertEqual((after["urgent_caught"], after["false_urgent"]), (4, 3))


if __name__ == "__main__":
    unittest.main()
