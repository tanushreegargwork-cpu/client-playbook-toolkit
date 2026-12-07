import json, pathlib, sys, os, unittest, urllib.parse, base64, email
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); os.chdir(R)
import gmail_send as s

DRAFT = "To: priya@x.test\nSubject: Re: Booking down\n\nHi Priya, we are looking into it and will update you today.\n"


class Fake:
    def __init__(self): self.calls = []
    def __call__(self, url, data=None, headers=None):
        self.calls.append((url, data, headers)); return {"id": "m1"}


class SendTests(unittest.TestCase):
    def test_scope_is_send_only(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(s.auth_url("c", "http://127.0.0.1:1/", "st")).query)
        self.assertEqual(q["scope"], ["https://www.googleapis.com/auth/gmail.send"])
        self.assertEqual(q["access_type"], ["online"])

    def test_wrong_code_sends_nothing(self):
        d = s.parse(DRAFT); f = Fake()
        with self.assertRaises(PermissionError): s.send(d, "nope", "tok", f, True)
        self.assertEqual(f.calls, [])

    def test_no_terminal_means_no_send(self):
        d = s.parse(DRAFT); f = Fake()
        with self.assertRaises(PermissionError): s.send(d, s.code(d), "tok", f, False)
        self.assertEqual(f.calls, [])

    def test_edit_changes_code_so_old_approval_fails(self):
        d = s.parse(DRAFT); old = s.code(d)
        d2 = s.parse(DRAFT.replace("today", "tomorrow")); f = Fake()
        self.assertNotEqual(old, s.code(d2))
        with self.assertRaises(PermissionError): s.send(d2, old, "tok", f, True)

    def test_approved_draft_sends_exact_text_to_one_recipient(self):
        d = s.parse(DRAFT); f = Fake()
        r = s.send(d, s.code(d), "tok", f, True)
        self.assertEqual(r["id"], "m1"); self.assertEqual(len(f.calls), 1)
        url, data, h = f.calls[0]
        self.assertTrue(url.endswith("/messages/send")); self.assertEqual(h["Authorization"], "Bearer tok")
        m = email.message_from_bytes(base64.urlsafe_b64decode(json.loads(data)["raw"]))
        self.assertEqual(m["To"], "priya@x.test"); self.assertIn("update you today", m.get_payload(decode=True).decode())
        self.assertIsNone(m["Cc"]); self.assertIsNone(m["Bcc"])

    def test_bad_drafts_are_refused(self):
        for bad in ("To: a@x.test, b@x.test\nSubject: s\n\nhi", "Cc: a@x.test\nTo: b@x.test\nSubject: s\n\nhi",
                    "Bcc: a@x.test\nTo: b@x.test\nSubject: s\n\nhi", "To: a@x.test\nSubject: s\n\n", "To: a@x.test\n\nhi"):
            with self.assertRaises(ValueError): s.parse(bad)

    def test_only_one_url_is_ever_posted_to(self):
        src = (R / "gmail_send.py").read_text()
        self.assertEqual(src.count("SEND_URL"), 2)
        for word in ("modify", "trash", "delete", "drafts", "/messages/"+"batch"):
            self.assertNotIn(word, src.split('"""', 2)[2], word)

    def test_import_script_still_read_only(self):
        import gmail_import as g
        self.assertEqual(g.SCOPE, "https://www.googleapis.com/auth/gmail.readonly")


if __name__ == "__main__":
    unittest.main()
