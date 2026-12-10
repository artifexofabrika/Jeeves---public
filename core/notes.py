"""Requests to tune go somewhere real.

"please queue for an Amanuensis recall of this conversation for future tuning"
answered "Understood, the conversation will be queued", and nothing was queued.
A false agreement is worse than a refusal: he believed it. This writes the line
to tuning-notes.jsonl and says where it went.
"""
import datetime
import json
import re

_PATTERNS = (
    r"\b(queue|flag|note|save|log)\b.{0,60}\b(tuning|tune|recall)\b",
    r"\bfor (later |future )?tuning\b",
)


def is_note_request(text):
    low = (text or "").lower()
    return any(re.search(p, low) for p in _PATTERNS)


def record(path, said, reply=""):
    """Append one line. Returns how many notes are now in the file."""
    line = {"t": datetime.datetime.now().isoformat(timespec="seconds"),
            "said": " ".join((said or "").split())[:500],
            "replied": " ".join((reply or "").split())[:500]}
    count = 0
    try:
        with open(path) as f:
            count = sum(1 for ln in f if ln.strip())
    except OSError:
        count = 0
    with open(path, "a") as f:
        f.write(json.dumps(line) + "\n")
    return count + 1
