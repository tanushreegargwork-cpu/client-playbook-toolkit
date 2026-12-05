import sys, json, pathlib, subprocess, unittest
R = pathlib.Path(__file__).resolve().parent.parent

def talk(*reqs):
    p = subprocess.run([sys.executable, str(R / "mcp_server.py")], input="\n".join(json.dumps(r) for r in reqs) + "\n",
                       capture_output=True, text=True, cwd=R, timeout=10)
    return [json.loads(l) for l in p.stdout.splitlines()]

def chk(client, action):
    out = talk({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"check_action","arguments":{"client":client,"action":action}}})
    return json.loads(out[0]["result"]["content"][0]["text"])["decision"]

class T(unittest.TestCase):
    def test_initialize_and_list(self):
        o = talk({"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}, {"jsonrpc":"2.0","id":2,"method":"tools/list"})
        self.assertEqual(o[0]["result"]["serverInfo"]["name"], "playbook-tool")
        self.assertEqual([t["name"] for t in o[1]["result"]["tools"]], ["get_playbook", "check_action"])
    def test_get_playbook(self):
        o = talk({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_playbook","arguments":{"client":"northpeak"}}})
        self.assertIn("Never", json.loads(o[0]["result"]["content"][0]["text"])["sections"])
    def test_deny_never_rules(self):
        self.assertEqual(chk("brightleaf", "give the customer a refund"), "deny")
        self.assertEqual(chk("northpeak", "confirm a booking for the Silva family"), "deny")
        self.assertEqual(chk("maya", "share the cap table with a vendor"), "deny")
    def test_ask_for_outgoing(self):
        self.assertEqual(chk("northpeak", "send an email to Tomas"), "ask")
        self.assertEqual(chk("maya", "schedule a vendor call"), "ask")
    def test_allow_read_only(self):
        self.assertEqual(chk("brightleaf", "read the inbox"), "allow")
    def test_unknown_client_is_error(self):
        o = talk({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_playbook","arguments":{"client":"nobody"}}})
        self.assertTrue(o[0]["result"]["isError"])
    def test_server_has_no_send_code(self):
        src = (R / "mcp_server.py").read_text().lower()
        for bad in ("smtplib", "requests", "urllib", "socket", "subprocess", "os.system"):
            self.assertNotIn(bad, src)
if __name__ == "__main__": unittest.main(verbosity=2)
