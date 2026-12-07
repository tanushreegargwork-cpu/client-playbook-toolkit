import pathlib, unittest
import playbook

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATES = sorted((ROOT / "templates").glob("client-*.md"))


class TemplateTests(unittest.TestCase):
    def test_there_are_seven_templates(self):
        self.assertEqual(len(TEMPLATES), 7)

    def test_each_template_passes_the_playbook_check(self):
        for path in TEMPLATES:
            pb = playbook.load(path)
            self.assertEqual(playbook.check(pb), [], path.name)

    def test_each_template_has_placeholders_and_never_rules(self):
        for path in TEMPLATES:
            text = path.read_text()
            self.assertIn("[", text, path.name)
            never = playbook.load(path)["sections"]["Never"]
            self.assertTrue(all(n.startswith("Never") for n in never), path.name)

    def test_templates_hold_no_real_looking_contact_details(self):
        for path in TEMPLATES:
            text = path.read_text()
            self.assertNotIn("@", text.replace("[", "").replace("]", ""), path.name)
            self.assertNotIn("http", text, path.name)

    def test_guide_exists_and_states_limits(self):
        guide = (ROOT / "templates" / "GUIDE.txt").read_text()
        self.assertIn("not legal, medical or financial guidance", guide)


if __name__ == "__main__":
    unittest.main()
