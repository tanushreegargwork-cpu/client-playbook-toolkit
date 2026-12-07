import unittest
import replies


class ReplyTests(unittest.TestCase):
    def test_eight_templates_exist(self):
        self.assertEqual(len(replies.names()), 8)

    def test_fill_replaces_every_field(self):
        for n in replies.names():
            vals = {f: "X" for f in replies.fields(n)}
            self.assertNotIn("{", replies.fill(n, **vals), n)

    def test_missing_or_blank_field_is_refused(self):
        with self.assertRaises(ValueError):
            replies.fill("holding", name="Sam", when="Friday")
        with self.assertRaises(ValueError):
            replies.fill("holding", name="Sam", when="  ", signoff="Thanks")

    def test_unknown_template_is_refused(self):
        with self.assertRaises(KeyError):
            replies.load("nope")

    def test_templates_make_no_promises_about_money_or_advice(self):
        for n in replies.names():
            t = replies.load(n).lower()
            for bad in ("refund", "guarantee", "legal advice", "medical advice"):
                self.assertNotIn(bad, t, n)

    def test_templates_hold_no_links_or_addresses(self):
        for n in replies.names():
            t = replies.load(n)
            self.assertNotIn("http", t)
            self.assertNotIn("@", t)


if __name__ == "__main__":
    unittest.main()
