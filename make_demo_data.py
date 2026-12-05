"""Writes docs/data.js from playbooks/ and inbox/ so the demo uses the same files."""
import json, pathlib
R = pathlib.Path(__file__).resolve().parent
pb = {p.stem: p.read_text() for p in sorted((R / "playbooks").glob("*.md"))}
ib = {p.stem: json.loads(p.read_text()) for p in sorted((R / "inbox").glob("*.json"))}
(R / "docs" / "data.js").write_text("window.DEMO_DATA = " + json.dumps({"playbooks": pb, "inboxes": ib}, indent=1) + ";\n")
print("wrote docs/data.js")
act = {p.stem: json.loads(p.read_text()) for p in sorted((R / "activity").glob("*.json"))}
(R / "docs" / "activity.js").write_text("window.DEMO_ACTIVITY = " + json.dumps(act, indent=1) + ";\n")
print("wrote docs/activity.js")
