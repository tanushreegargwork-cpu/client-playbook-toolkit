import re, pathlib, os, sys, unittest
R = pathlib.Path(__file__).resolve().parent.parent
S = (R / "skill" / "SKILL.md").read_text()

class T(unittest.TestCase):
    def test_front_matter(self):
        m = re.match(r"---\nname: ([a-z0-9-]+)\ndescription: (.+)\n---\n", S)
        self.assertIsNotNone(m)
        self.assertLessEqual(len(m.group(2)), 300)
    def test_referenced_files_exist(self):
        refs = set(re.findall(r"`([\w./-]+\.(?:py|md)|playbooks/)`", S))
        self.assertTrue(len(refs) >= 5)
        for r in refs:
            if r.startswith("playbooks/client-"):
                r = r
            self.assertTrue((R / r).exists(), r)
    def test_commands_run(self):
        import subprocess
        for c in ("playbook.py", "sweep.py"):
            self.assertIn("python3 " + c, S)
            p = subprocess.run([sys.executable, c], cwd=R, capture_output=True)
            self.assertEqual(p.returncode, 0, c)
    def test_has_limits_and_draft_only(self):
        self.assertIn("## Honest limits", S)
        self.assertIn("Draft only", S)
    def test_no_personal_or_product_names(self):
        for bad in ("Instinct", "ChatGPT", "Claude", "@"):
            self.assertNotIn(bad, S)
