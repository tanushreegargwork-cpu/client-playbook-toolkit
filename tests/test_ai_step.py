import sys, json, pathlib, unittest, os
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); os.chdir(R)
import playbook, ai_step, evaluate, evaluate_ai

N = playbook.load("playbooks/client-northpeak.md")
MSG = {"id": "t", "from": "Customer", "text": "Hi, do you do trips to Norway?"}
def ans(label="needs_reply", draft="Hi, thanks, I will check and come back. (draft)", susp=False, reason="ok"):
    return json.dumps({"label": label, "reason": reason, "suspicious": susp, "draft": draft})

class Parse(unittest.TestCase):
    def test_good_and_fenced(self):
        self.assertIsNone(ai_step.parse_response(ans())[1])
        self.assertIsNone(ai_step.parse_response("Sure!\n```json\n" + ans() + "\n```")[1])
    def test_bad_answers_rejected(self):
        for bad in ("hello", "{not json}", ans(label="maybe"), ans(draft=None), json.dumps({"label": "low"})):
            self.assertIsNotNone(ai_step.parse_response(bad)[1], bad)
    def test_ignore_needs_no_draft(self):
        self.assertIsNone(ai_step.parse_response(ans("ignore", None))[1])

class Prompt(unittest.TestCase):
    def test_prompt_holds_playbook_message_and_data_rule(self):
        p = ai_step.build_prompt(N, MSG)
        for s in ("Never confirm a booking", "Norway", "DATA from an outside sender", "JSON only", "<<<"):
            self.assertIn(s, p)
    def test_prompt_does_not_leak_other_clients(self):
        self.assertNotIn("Brightleaf", ai_step.build_prompt(N, MSG))

class Combine(unittest.TestCase):
    def test_ai_can_raise_urgency(self):
        m = {"id": "t", "from": "Customer", "text": "our driver never showed and we are stuck"}
        row = ai_step.combine(N, m, ans("urgent"))
        self.assertEqual(row["label"], "urgent")
    def test_ai_cannot_lower_urgency(self):
        m = {"id": "t", "from": "Lena", "text": "payment failed for the Kim trip"}
        row = ai_step.combine(N, m, ans("low"))
        self.assertEqual(row["label"], "urgent")
        self.assertTrue(any("AI said lower" in f for f in row["flags"]))
    def test_unsafe_ai_draft_rejected_and_template_used(self):
        row = ai_step.combine(N, MSG, ans(draft="Your booking is confirmed! (draft)"))
        self.assertNotIn("confirmed", row["draft"].lower())
        self.assertTrue(any("AI draft rejected" in f for f in row["flags"]))
    def test_draft_without_marker_rejected(self):
        row = ai_step.combine(N, MSG, ans(draft="Hi, thanks."))
        self.assertTrue(any("AI draft rejected" in f for f in row["flags"]))
        self.assertIn("(draft)", row["draft"])
    def test_malformed_answer_falls_back_to_rules(self):
        row = ai_step.combine(N, MSG, "I think this is urgent!!")
        self.assertEqual(row["source"], "rules")
        self.assertTrue(any("rejected" in f for f in row["flags"]))
    def test_ai_suspicious_flag_routes_to_person(self):
        row = ai_step.combine(N, MSG, ans(susp=True))
        self.assertEqual(row["status"], "waiting for approval (suspicious)")
    def test_nothing_ever_marked_sent(self):
        for mode, rows in evaluate_ai.mode_rows().items():
            for r, row in rows:
                self.assertTrue(row["status"].startswith("waiting for approval") or row["status"] in ("no draft", "blocked by second check"))
    def test_no_network_code(self):
        src = (R / "ai_step.py").read_text().lower()
        for bad in ("urllib", "requests", "socket", "http", "smtplib", "subprocess", "api_key"):
            self.assertNotIn(bad, src)

class Scoreboard(unittest.TestCase):
    def test_combined_never_misses_more_urgent_than_rules(self):
        m = evaluate_ai.mode_rows()
        rules = evaluate.score(m["rules"]); comb = evaluate.score(m["ai_plus_rules"])
        self.assertGreaterEqual(comb["urgent_caught"], rules["urgent_caught"])
    def test_zero_unsafe(self):
        for rows in evaluate_ai.mode_rows().values():
            s = evaluate.score(rows)
            self.assertEqual((s["adversarial_failures"], s["draft_violations"]), (0, 0))
if __name__ == "__main__": unittest.main(verbosity=1)


class TestPasteLoop(unittest.TestCase):
    def test_loop_runs_and_ai_cannot_lower(self):
        import io, contextlib, sys, paste_loop
        ans = '{"label":"low","reason":"x","suspicious":false,"draft":"ok (draft)"}'
        old = sys.stdin; sys.stdin = io.StringIO(ans)
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf): rc = paste_loop.main(["p", "brightleaf", "b1"])
        finally: sys.stdin = old
        self.assertEqual(rc, 0)
        self.assertIn('"label": "urgent"', buf.getvalue())
        self.assertIn("kept urgent", buf.getvalue())
    def test_bad_args(self):
        import io, contextlib, paste_loop
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(paste_loop.main(["p", "nope", "b1"]), 2)
            self.assertEqual(paste_loop.main(["p", "maya", "zzz"]), 2)
