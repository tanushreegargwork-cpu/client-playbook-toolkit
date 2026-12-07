"""Live Gmail import, read-only. Fetches recent messages through the Gmail API and writes the inbox format the sweep reads.

What it can do: read. The only permission it asks for is https://www.googleapis.com/auth/gmail.readonly.
That scope cannot send, delete or change mail. This file has no send code and calls only the list and get endpoints.
Secrets: the access token lives in memory for one run. Nothing is written to disk except the inbox JSON you ask for,
and lines that mention a secret are dropped and counted. No refresh token is requested or kept, so each run asks for consent again.
You bring your own Google OAuth client (a desktop-app client from your own Google Cloud project). See docs/GMAIL.txt.
NOT tested against a real Gmail account. The tests use a fake server."""
import base64, email, email.policy, http.server, json, pathlib, sys, threading, urllib.parse, urllib.request, webbrowser
import eml_import

SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = "https://oauth2.googleapis.com/token"
API = "https://gmail.googleapis.com/gmail/v1/users/me"


def auth_url(client_id, redirect, state):
    q = {"client_id": client_id, "redirect_uri": redirect, "response_type": "code", "scope": SCOPE,
         "access_type": "online", "state": state, "prompt": "consent"}
    return AUTH + "?" + urllib.parse.urlencode(q)


def _http(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def get_token(client, code, redirect, http=_http):
    body = urllib.parse.urlencode({"code": code, "client_id": client["client_id"], "client_secret": client["client_secret"],
                                   "redirect_uri": redirect, "grant_type": "authorization_code"}).encode()
    return http(TOKEN, body, {"Content-Type": "application/x-www-form-urlencoded"})["access_token"]


def api_get(path, token, params=None, http=_http):
    """The only way this file talks to Gmail. Refuses anything that is not a message list or message read."""
    parts = path.strip("/").split("/")
    if not (parts[0] == "messages" and len(parts) <= 2 and all(p.isalnum() for p in parts)): raise ValueError("only message reads are allowed")
    url = API + path + (("?" + urllib.parse.urlencode(params)) if params else "")
    return http(url, None, {"Authorization": "Bearer " + token})


def fetch(token, query="newer_than:2d", limit=25, http=_http):
    ids = api_get("/messages", token, {"q": query, "maxResults": min(limit, 100)}, http).get("messages", [])
    rows, dropped = [], 0
    for n, m in enumerate(ids[:limit], 1):
        raw = api_get("/messages/" + m["id"], token, {"format": "raw"}, http)["raw"]
        msg = email.message_from_bytes(base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)), policy=email.policy.default)
        row, d = eml_import.to_row(msg, n, prefix="g")
        rows.append(row); dropped += d
    return rows, dropped


def consent(client, port=8765, opener=webbrowser.open, build=None):
    """Open the Google consent page and wait for the redirect on localhost. Returns the one-time code."""
    redirect = f"http://127.0.0.1:{port}/"; state = base64.urlsafe_b64encode(__import__("os").urandom(12)).decode()
    got = {}
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if q.get("state", [""])[0] == state and "code" in q: got["code"] = q["code"][0]
            self.send_response(200); self.end_headers(); self.wfile.write(b"You can close this tab.")
        def log_message(self, *a): pass
    srv = http.server.HTTPServer(("127.0.0.1", port), H); t = threading.Thread(target=srv.handle_request); t.start()
    url = (build or auth_url)(client["client_id"], redirect, state); print("Open this link if the browser does not open:", url); opener(url)
    t.join(300); srv.server_close()
    if "code" not in got: raise SystemExit("no consent received")
    return got["code"], redirect


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit("usage: python3 gmail_import.py <client_secret.json> <out.json> [gmail search query] [limit]")
    raw = json.loads(pathlib.Path(sys.argv[1]).read_text()); client = raw.get("installed") or raw.get("web") or raw
    code, redirect = consent(client)
    token = get_token(client, code, redirect)
    rows, dropped = fetch(token, sys.argv[3] if len(sys.argv) > 3 else "newer_than:2d", int(sys.argv[4]) if len(sys.argv) > 4 else 25)
    pathlib.Path(sys.argv[2]).write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    print(f"{len(rows)} messages written to {sys.argv[2]}; {dropped} line(s) mentioning a secret were dropped. Nothing was sent or changed.")
