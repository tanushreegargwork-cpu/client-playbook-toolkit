"""Check a filled reply against one client's playbook before a person sees it.
Uses the same guards as a sweep draft: Never-rule words, commitment words, secrets, leftover {fields}, length.
Crude on purpose: it matches word stems, so it can flag harmless text. It is a guard rail, not a lock. It sends nothing."""
import re
import handoff, replies, verify

LIMIT = 700


def issues(pb, text):
    d = text.lower(); out = []
    if re.search(r"\{[a-z_]+\}", text): out.append("unfilled field left in the text")
    if len(text) > LIMIT: out.append("too long")
    for w in verify.COMMIT:
        if w in d: out.append(f"commitment word: {w}")
    for st in sorted(verify.forbidden_stems(pb)):
        if st in d: out.append(f"never-rule stem: {st}")
    if handoff.SECRET.search(text): out.append("mentions a secret")
    return out


def render(pb, template, **values):
    """Fill a template, then check it. Returns (text, issues). Raises ValueError if a field is empty."""
    text = replies.fill(template, **values)
    return text, issues(pb, text)
