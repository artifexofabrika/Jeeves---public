"""The general notes store: what he says "remember this" lands in.

Distinct from core/notes.py, which is the legacy tuning-notes path. The old
valet answered "noted" and wrote nothing; this is the fix. A note is a line in
a dated file, and recall reads it back. Nothing is claimed to be stored unless
the write actually returns.

Data lives at ~/.jeeves/notebook.jsonl (his words, off the repo). The path is
a parameter so tests can point at a scratch file.
"""
import json
import os
import re
import time

DEFAULT_PATH = os.path.join(os.path.expanduser("~"), ".jeeves", "notebook.jsonl")


def note(text, tag="", path=DEFAULT_PATH):
    """Append one note and return it. Raises on failure, so a caller cannot
    claim "noted" without a successful write."""
    entry = {
        "t": time.strftime("%Y-%m-%d %H:%M:%S"),
        "text": (text or "").strip(),
        "tag": (tag or "").strip(),
    }
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def recall(query, path=DEFAULT_PATH, limit=5):
    """Newest-first notes whose text or tag contains a word of the query."""
    if not os.path.exists(path):
        return []
    terms = [w.lower() for w in re.findall(r"[A-Za-z0-9']+", query or "") if len(w) > 2]
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except Exception:
                continue
            hay = (e.get("text", "") + " " + e.get("tag", "")).lower()
            if terms and not any(t in hay for t in terms):
                continue
            out.append(e)
    return out[-limit:]
