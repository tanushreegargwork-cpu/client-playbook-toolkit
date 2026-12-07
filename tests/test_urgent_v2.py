import json, pathlib, sys, os, unittest
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); os.chdir(R)
import evaluate


def caught(path):
    s = evaluate.score(evaluate.run(path))
    return s["urgent_caught"], s["urgent_caught"] + s["urgent_missed"], s["false_urgent"]


class UrgentV2Tests(unittest.TestCase):
    def test_every_eval_set_has_labels(self):
        for name in ("labeled", "heldout", "heldout2", "heldout3", "heldout4"):
            data = json.loads((R / "eval" / f"{name}.json").read_text())
            self.assertTrue(all(r["expect"] in ("urgent", "needs_reply", "low", "ignore") for r in data), name)

    def test_fair_test_numbers_do_not_silently_change(self):
        self.assertEqual(caught("eval/heldout4.json"), (5, 9, 0))

    def test_fresh_set_has_no_false_urgent(self):
        self.assertEqual(caught("eval/heldout4.json")[2], 0)

    def test_results_file_states_the_limit(self):
        text = (R / "eval" / "rules_v2_results.txt").read_text()
        self.assertIn("The only fair test", text)

    def test_auto_replies_are_ignored_not_urgent(self):
        import sweep
        pb = {"sections": {}}
        self.assertEqual(sweep.classify(pb, {"from": "Mailer", "text": "Automatic reply: I am away"}), "ignore")

    def test_plain_thanks_is_low(self):
        import sweep
        pb = {"sections": {}}
        self.assertEqual(sweep.classify(pb, {"from": "A", "text": "Great, thanks"}), "low")


if __name__ == "__main__":
    unittest.main()
