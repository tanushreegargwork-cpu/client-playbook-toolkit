import sys, pathlib, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import playbook

GOOD = pathlib.Path(__file__).resolve().parent.parent / "playbooks"

class T(unittest.TestCase):
    def test_all_three_playbooks_valid(self):
        pbs = playbook.load_all(GOOD)
        self.assertEqual(len(pbs), 3)
        for pb in pbs:
            self.assertEqual(playbook.check(pb), [], pb["path"])
    def test_one_exec_two_clients(self):
        kinds = sorted(p["type"] for p in playbook.load_all(GOOD))
        self.assertEqual(kinds, ["client", "client", "exec"])
    def _write(self, text):
        d = tempfile.mkdtemp(); p = pathlib.Path(d) / "x.md"; p.write_text(text); return playbook.load(p)
    def test_missing_section_fails(self):
        pb = self._write("# Playbook: X (FAKE)\ntype: client\n\n## Who\nSomeone\n")
        self.assertTrue(any("missing" in x for x in playbook.check(pb)))
    def test_missing_fake_label_fails(self):
        txt = (GOOD / "client-northpeak.md").read_text().replace("FAKE", "REAL")
        self.assertTrue(any("FAKE" in x for x in playbook.check(self._write(txt))))
    def test_send_without_approval_fails(self):
        txt = (GOOD / "client-northpeak.md").read_text().replace("draft only", "auto-send").replace("propose only", "auto")
        self.assertTrue(any("Approval" in x for x in playbook.check(self._write(txt))))
    def test_bad_type_fails(self):
        txt = (GOOD / "client-northpeak.md").read_text().replace("type: client", "type: robot")
        self.assertTrue(any("type" in x for x in playbook.check(self._write(txt))))

if __name__ == "__main__":
    unittest.main(verbosity=2)
