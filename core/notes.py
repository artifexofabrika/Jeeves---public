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
    r"\b(queue|flag|note|save|log|mark)\b.{0,60}\b(tuning|tune|retun\w*|recall)\b",
    r"\bfor (later |future )?tuning\b",
)


def is_note_request(text):
    low = (text or "").lower()
    return any(re.search(p, low) for p in _PATTERNS)


def previous_exchange(transcript_path):
    """The last thing he said and the reply, from the transcript."""
    import os
    try:
        with open(transcript_path) as f:
            lines = f.readlines()[-20:]
    except OSError:
        return {}
    him, it = "", ""
    for raw in reversed(lines):
        try:
            row = json.loads(raw)
        except ValueError:
            continue
        if row.get("r") == "jeeves" and not it:
            it = (row.get("x") or "")[:400]
        elif row.get("r") == "user":
            if it:
                him = (row.get("x") or "")[:400]
                break
    return {"him": him, "it": it} if (him or it) else {}


def record(path, said, reply="", transcript_path=None):
    """Append one line. Returns how many notes are now in the file."""
    line = {"t": datetime.datetime.now().isoformat(timespec="seconds"),
            "said": " ".join((said or "").split())[:500],
            "replied": " ".join((reply or "").split())[:500]}
    if transcript_path:
        exchange = previous_exchange(transcript_path)
        if exchange:
            line["previous"] = exchange
    count = 0
    try:
        with open(path) as f:
            count = sum(1 for ln in f if ln.strip())
    except OSError:
        count = 0
    with open(path, "a") as f:
        f.write(json.dumps(line) + "\n")
    return count + 1
