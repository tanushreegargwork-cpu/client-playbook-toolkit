import base64, json, pathlib, sys, os, unittest, urllib.parse
from email.message import EmailMessage
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); os.chdir(R)
import gmail_import as g


def raw(frm, subj, body):
    m = EmailMessage(); m["From"] = frm; m["Subject"] = subj; m.set_content(body)
    return base64.urlsafe_b64encode(bytes(m)).decode().rstrip("=")


class FakeGmail:
    def __init__(self): self.calls = []
    def __call__(self, url, data=None, headers=None):
        self.calls.append((url, data, headers))
        if url.endswith("/token") : return {"access_token": "tok"}
        path = urllib.parse.urlparse(url).path
        if path.endswith("/messages"): return {"messages": [{"id": "a"}, {"id": "b"}]}
        if path.endswith("/messages/a"): return {"raw": raw("Priya <p@x.test>", "Booking down", "System is down.\nmy password is hunter2")}
        if path.endswith("/messages/b"): return {"raw": raw("Rohan <r@x.test>", "Catalogue", "No rush.")}
        raise AssertionError(url)


class GmailTests(unittest.TestCase):
    def test_scope_is_read_only_and_nothing_else(self):
        url = g.auth_url("cid", "http://127.0.0.1:1/", "s")
        scope = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["scope"]
        self.assertEqual(scope, ["https://www.googleapis.com/auth/gmail.readonly"])

    def test_no_offline_access_so_no_refresh_token(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(g.auth_url("c", "r", "s")).query)
        self.assertEqual(q["access_type"], ["online"])

    def test_fetch_builds_rows_and_drops_secrets(self):
        f = FakeGmail()
        rows, dropped = g.fetch("tok", "newer_than:1d", 5, f)
        self.assertEqual([r["from"] for r in rows], ["Priya", "Rohan"])
        self.assertEqual(dropped, 1)
        self.assertNotIn("hunter2", json.dumps(rows))

    def test_only_get_requests_with_bearer_token(self):
        f = FakeGmail(); g.fetch("tok", "x", 5, f)
        for url, data, headers in f.calls:
            self.assertIsNone(data)
            self.assertEqual(headers["Authorization"], "Bearer tok")

    def test_non_message_paths_are_refused(self):
        for bad in ("/messages/a/send", "/drafts", "/settings/filters", "/profile"):
            with self.assertRaises(ValueError): g.api_get(bad, "tok", None, FakeGmail())

    def test_source_has_no_write_or_send_calls(self):
        src = (R / "gmail_import.py").read_text()
        code = src.split('"""', 2)[2]
        for word in ("/send", "modify", "trash", "delete", "insert", "drafts"):
            self.assertNotIn(word, code.replace('"/drafts"', ""), word)

    def test_token_exchange_sends_no_refresh_request(self):
        f = FakeGmail(); t = g.get_token({"client_id": "c", "client_secret": "s"}, "code", "http://127.0.0.1:1/", f)
        self.assertEqual(t, "tok"); self.assertIn(b"authorization_code", f.calls[0][1])

    def test_rows_sweep_to_urgent_when_complaint(self):
        import sweep, playbook
        f = FakeGmail(); rows, _ = g.fetch("tok", "x", 5, f)
        out = sweep.sweep(playbook.load("playbooks/client-brightleaf.md"), rows)
        self.assertIn("urgent", [r["label"] for r in out])


if __name__ == "__main__":
    unittest.main()
