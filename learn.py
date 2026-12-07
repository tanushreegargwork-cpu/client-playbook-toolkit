"""Learning loop. A person corrects a label to urgent that the rules missed. This proposes new words for that client's
'Urgent means' section, taken from the corrected messages. It only proposes. A person applies the words, and the change is
written to the playbook history with a name and a note, so it can be rolled back.
It learns single words, so it can pick up harmless ones ("guide"). Always re-test on messages it has not seen."""
import re, pathlib
import playbook, playbook_history, sweep

STOP = set("""about above after again also another because been before being below between both came come could does doing down during each
even every from have here into just like made make many more most much must never only other over said same should since some such than that
their them then there these they this those through under until upon very want well were what when where which while will with would your
please thanks thank hello team today tomorrow tonight morning week next last sometime whenever there""".split())


def tokens(text):
    return [w for w in re.findall(r"[a-z]+", text.lower()) if len(w) > 3 and w not in STOP]


def propose(pb, corrected, background, min_count=1, limit=8):
    """corrected: messages a person says were urgent but the rules missed. background: messages that were not urgent."""
    have = sweep.words(" ".join(pb["sections"].get("Urgent means", []))) | {"complaint", "outage", "failed", "down", "unconfirmed"}
    other = {w for m in background for w in tokens(m["text"])}
    count = {}
    for m in corrected:
        for w in set(tokens(m["text"])):
            if w not in have and w not in other: count[w] = count.get(w, 0) + 1
    ranked = sorted((w for w, c in count.items() if c >= min_count), key=lambda w: (-count[w], w))
    return ranked[:limit]


def with_words(pb, words):
    """A copy of the playbook with the words added. Does not touch any file."""
    new = {**pb, "sections": {k: list(v) for k, v in pb["sections"].items()}}
    if words: new["sections"]["Urgent means"].append("Also urgent when a message says: " + ", ".join(words))
    return new


def apply(history_folder, path, words, actor, note):
    """Write the words into the playbook file through the history, so it is logged and can be rolled back."""
    text = pathlib.Path(path).read_text()
    if not words: raise ValueError("no words to add")
    line = "- Also urgent when a message says: " + ", ".join(words)
    head, rest = text.split("## Urgent means\n", 1)
    block, tail = (rest.split("\n## ", 1) + [None])[:2] if "\n## " in rest else (rest, None)
    new = head + "## Urgent means\n" + block.rstrip("\n") + "\n" + line + "\n" + ("\n## " + tail if tail is not None else "")
    return playbook_history.apply(history_folder, path, new, actor, note)
