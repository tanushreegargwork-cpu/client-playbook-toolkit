"""Playbook tool, speaks MCP (JSON-RPC over stdin/stdout, one JSON per line).
Read-only. Answers: what are this client's rules, and may I do this?
It never performs actions. Standard library only."""
import sys, json, pathlib
import playbook

FOLDER = pathlib.Path(__file__).resolve().parent / "playbooks"

def find(client):
    c = client.lower().replace(" ", "")
    for pb in playbook.load_all(FOLDER):
        if c in pb["path"].lower().replace("-", "").replace(" ", ""):
            return pb
    return None

GENERIC = {"promise","share","book","confirm","quote","contact","reply","accept","send","name","detail","without","asking","from","with","that","outside","anyone","customer","message","time","their"}
SEND = ("send", "reply", "email", "message", "post", "write")
MEET = ("meeting", "call", "calendar", "schedule", "book")
SHARE = ("share", "forward", "attach", "tell")

def check_action(pb, action):
    a = action.lower()
    never = pb["sections"].get("Never", [])
    for rule in never:
        r = rule.lower().replace("never ", "")
        key = playbook_words(r) - GENERIC
        if key & playbook_words(a):
            return {"decision": "deny", "reason": f"Never rule: {rule}"}
    if any(w in a for w in SHARE):
        return {"decision": "ask", "reason": "Sharing needs approval"}
    if any(w in a for w in MEET):
        return {"decision": "ask", "reason": "Calendar changes: propose only"}
    if any(w in a for w in SEND):
        return {"decision": "ask", "reason": "Outgoing messages: draft only, owner approves"}
    return {"decision": "allow", "reason": "Read-only or internal note"}

def playbook_words(s):
    import re
    return {w for w in re.findall(r"[a-z]+", s.lower()) if len(w) > 3}

TOOLS = [
 {"name": "get_playbook", "description": "Return the rules for a client or exec.",
  "inputSchema": {"type": "object", "properties": {"client": {"type": "string"}}, "required": ["client"]}},
 {"name": "check_action", "description": "Ask whether an action is allowed: allow, ask (needs approval) or deny.",
  "inputSchema": {"type": "object", "properties": {"client": {"type": "string"}, "action": {"type": "string"}}, "required": ["client", "action"]}},
]

def call(name, args):
    pb = find(args.get("client", ""))
    if not pb:
        return {"isError": True, "content": [{"type": "text", "text": "unknown client"}]}
    if name == "get_playbook":
        out = {"title": pb["title"], "type": pb["type"], "sections": pb["sections"]}
    elif name == "check_action":
        out = check_action(pb, args.get("action", ""))
    else:
        return {"isError": True, "content": [{"type": "text", "text": "unknown tool"}]}
    return {"content": [{"type": "text", "text": json.dumps(out)}]}

def handle(req):
    m, i = req.get("method"), req.get("id")
    if m == "initialize":
        res = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}},
               "serverInfo": {"name": "playbook-tool", "version": "0.1"}}
    elif m == "tools/list":
        res = {"tools": TOOLS}
    elif m == "tools/call":
        res = call(req["params"]["name"], req["params"].get("arguments", {}))
    elif i is None:
        return None
    else:
        return {"jsonrpc": "2.0", "id": i, "error": {"code": -32601, "message": "method not found"}}
    return {"jsonrpc": "2.0", "id": i, "result": res}

if __name__ == "__main__":
    for line in sys.stdin:
        line = line.strip()
        if not line: continue
        out = handle(json.loads(line))
        if out: print(json.dumps(out), flush=True)
