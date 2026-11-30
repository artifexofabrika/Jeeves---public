"""Memory module: what he has recently told us, kept verbatim.

Two designs were tried here. The first asked the local 3B model to compress the
conversation into facts; it dropped two of four facts on one run and, on
another, invented a line that appeared nowhere in the input. A summariser that
can fabricate is worse than no summariser, because the falsehood is then
injected into every later prompt.

So there is no model in this loop. The module keeps the last few things he
said, trimmed, de-duplicated and in order. A 3B can read eight short lines
without help, and lines he actually wrote cannot be wrong.
"""
import datetime
import json
import os
import threading

from modules import Module

PATH = os.path.expanduser("~/.jeeves/memory.json")
KEEP = 8                # recent statements held
MAX_LINE = 220          # characters per statement
MAX_INJECT = 900        # characters offered to the prompt

_lock = threading.Lock()

# Not worth remembering: greetings, acknowledgements, bare commands.
_SKIP_PREFIX = ("/", "hello", "hi", "hey", "good morning", "good afternoon",
                "good evening", "thanks", "thank you", "ok", "okay", "yes", "no")


def _load():
    try:
        with open(PATH) as f:
            data = json.load(f)
        if isinstance(data, dict):
            data.setdefault("recent", [])
            return data
    except (OSError, ValueError):
        pass
    return {"recent": [], "updated": ""}


def _save(data):
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    tmp = PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
    os.chmod(tmp, 0o600)
    os.replace(tmp, PATH)


def recent_statements():
    return list(_load().get("recent") or [])


def summary_text():
    """What the prompt sees. Verbatim, recent, and capped."""
    lines = recent_statements()
    if not lines:
        return ""
    body = "\n".join("- " + ln for ln in lines)
    if len(body) > MAX_INJECT:
        body = body[-MAX_INJECT:]
    return ("Things he has told you recently, in his own words. Treat them as true, "
            "but as his statements rather than measurements:\n" + body)


def _worth_keeping(text):
    low = text.strip().lower()
    if len(low) < 12:
        return False
    if low.startswith(_SKIP_PREFIX):
        return False
    return low not in _SKIP_PREFIX


class Memory(Module):
    id = "memory"
    label = "Memory"
    icon = "\U0001F9E0"
    order = 15

    def standing_context(self):
        return summary_text()

    def capture(self, text, reply):
        if not text or not _worth_keeping(text):
            return
        line = " ".join(text.split())[:MAX_LINE]
        with _lock:
            data = _load()
            recent = [ln for ln in (data.get("recent") or []) if ln != line]
            recent.append(line)
            data["recent"] = recent[-KEEP:]
            data["updated"] = datetime.datetime.now().isoformat(timespec="seconds")
            _save(data)


MODULE = Memory()
