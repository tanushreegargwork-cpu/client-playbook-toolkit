import json, pathlib, sys, os, unittest
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); os.chdir(R)
import weekly_report


def act(name):
    return json.loads(pathlib.Path(f"activity/{name}.json").read_text())


class WeeklyReportTests(unittest.TestCase):
    def test_counts_match_the_log(self):
        out = weekly_report.build(act("northpeak"))
        self.assertIn("Post Slack summary of open trips (5 times)", out)
        self.assertIn("Tasks done: 6 this week, 0 the week before.", out)

    def test_past_due_and_missing_owner_are_flagged(self):
        out = weekly_report.build(act("northpeak"))
        self.assertIn("PAST DUE since 2026-11-28", out)
        self.assertIn("owner not set", out)

    def test_secrets_left_out_and_counted(self):
        out = weekly_report.build(act("northpeak"))
        for leak in ("hunter2", "CVV"):
            self.assertNotIn(leak, out)
        self.assertIn("2 log line(s) mentioned a secret", out)

    def test_earlier_week_uses_only_that_weeks_lines(self):
        out = weekly_report.build(act("brightleaf"), "2026-11-13")
        self.assertIn("Tasks done: 1 this week, 6 the week before.", out)

    def test_empty_week_says_so_and_does_not_claim_work(self):
        out = weekly_report.build(act("brightleaf"), "2026-09-01")
        self.assertIn("No log lines in the last 7 days", out)
        self.assertIn("- nothing logged", out)

    def test_open_items_after_the_week_end_are_not_listed(self):
        out = weekly_report.build(act("brightleaf"), "2026-09-01")
        self.assertIn("- none in the log", out)


if __name__ == "__main__":
    unittest.main()
