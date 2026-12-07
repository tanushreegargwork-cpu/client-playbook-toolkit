import pathlib, sys, os, tempfile, unittest
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); os.chdir(R)
import playbook, playbook_history as ph, reply_check

BASE = (R / "playbooks" / "client-brightleaf.md").read_text()


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.pb = pathlib.Path(self.d) / "client-x.md"
        self.h = pathlib.Path(self.d) / "history"
        ph.apply(self.h, self.pb, BASE, "VA", "first version")

    def test_style_change_needs_no_approval(self):
        new = BASE.replace("Full sentences.", "Full sentences. Short.")
        rec = ph.apply(self.h, self.pb, new, "VA", "tone tweak")
        self.assertEqual(rec["sections"], ["Tone"])
        self.assertEqual(len(ph.read(self.h, self.pb)), 2)

    def test_never_change_is_refused_without_approver(self):
        new = BASE.replace("Never book on Sundays", "Never book on Mondays")
        with self.assertRaises(ph.NeedsApproval):
            ph.apply(self.h, self.pb, new, "VA", "swap day")
        self.assertEqual(self.pb.read_text(), BASE)
        self.assertEqual(len(ph.read(self.h, self.pb)), 1)

    def test_approval_change_goes_through_with_named_approver(self):
        new = BASE.replace("Priya approves", "Priya and Dr. Mehta approve")
        rec = ph.apply(self.h, self.pb, new, "VA", "add approver", approved_by="Dr. Mehta")
        self.assertEqual(rec["approved_by"], "Dr. Mehta")
        self.assertIn("approved by Dr. Mehta", ph.log_lines(self.h, self.pb)[-1])

    def test_rollback_is_a_new_version_and_needs_approval_if_it_touches_never(self):
        new = BASE.replace("Never book on Sundays", "Never book on Mondays")
        ph.apply(self.h, self.pb, new, "VA", "swap day", approved_by="Dr. Mehta")
        with self.assertRaises(ph.NeedsApproval):
            ph.rollback(self.h, self.pb, 0, "VA")
        ph.rollback(self.h, self.pb, 0, "VA", approved_by="Dr. Mehta")
        self.assertEqual(self.pb.read_text(), BASE)
        self.assertEqual(len(ph.read(self.h, self.pb)), 3)

    def test_edited_history_is_detected(self):
        ph.apply(self.h, self.pb, BASE.replace("Full sentences.", "Short."), "VA", "tone")
        f = ph.history_file(self.h, self.pb)
        f.write_text(f.read_text().replace('"actor": "VA"', '"actor": "someone else"', 1))
        self.assertFalse(ph.verify_chain(self.h, self.pb))
        with self.assertRaises(ValueError):
            ph.apply(self.h, self.pb, BASE, "VA", "more")

    def test_actor_and_note_are_required(self):
        with self.assertRaises(ValueError):
            ph.apply(self.h, self.pb, BASE + "\n", "", "x")

    def test_diff_shows_the_change(self):
        ph.apply(self.h, self.pb, BASE.replace("Full sentences.", "Short."), "VA", "tone")
        self.assertIn("Short.", ph.diff(self.h, self.pb, 0, 1))


class ReplyCheckTests(unittest.TestCase):
    def setUp(self):
        self.pb = playbook.load("playbooks/client-brightleaf.md")

    def test_clean_reply_passes(self):
        text, bad = reply_check.render(self.pb, "holding", name="Priya", when="Friday", signoff="Kind regards")
        self.assertEqual(bad, [])
        self.assertIn("Friday", text)

    def test_commitment_word_is_flagged(self):
        text, bad = reply_check.render(self.pb, "out-of-scope", name="Priya", topic="the refund", owner="Dr. Mehta", who="Dr. Mehta", when="Friday", signoff="Thanks")
        self.assertTrue(any("refund" in b for b in bad), bad)

    def test_secret_is_flagged(self):
        self.assertIn("mentions a secret", reply_check.issues(self.pb, "My password is hunter2"))

    def test_leftover_field_is_flagged(self):
        self.assertIn("unfilled field left in the text", reply_check.issues(self.pb, "Hi {name}"))

    def test_empty_field_is_refused(self):
        with self.assertRaises(ValueError):
            reply_check.render(self.pb, "holding", name="", when="Friday", signoff="Thanks")


if __name__ == "__main__":
    unittest.main()
