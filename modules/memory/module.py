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

import config
import os
import threading

from modules import Module

PATH = os.path.expanduser("~/.jeeves/memory.json")
KEEP = 4                # recent statements held; eight cost a second of prefill
MAX_LINE = 220          # characters per statement
MAX_INJECT = 600        # characters offered to the prompt; was 900, which cost ~75 tokens a turn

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


TRANSCRIPT = os.path.expanduser("~/.jeeves/transcript.jsonl")

_PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Memory</title>
<link rel="icon" type="image/png" href="/favicon.png">
<style>
 body { background:#16161a; color:#e8e6e1; font-family:"Segoe UI",system-ui,sans-serif; margin:0; padding:26px; font-size:15px; }
 .card { max-width:840px; margin:0 auto 18px; background:#1e1e24; border:1px solid #2c2c34; border-radius:14px; padding:22px; }
 h1 { color:#c0a878; font-size:18px; margin:0 0 8px; font-weight:600; }
 h2 { font-size:13px; color:#8d8a84; margin:16px 0 8px; font-weight:600; text-transform:uppercase; letter-spacing:.4px; }
 .muted { color:#8d8a84; font-size:13px; line-height:1.5; }
 ul { list-style:none; padding:0; margin:0; }
 li { display:flex; gap:10px; align-items:flex-start; padding:7px 0; border-bottom:1px solid #26262e; font-size:14px; }
 li span { flex:1; }
 button { background:#c0a878; color:#16161a; border:none; border-radius:8px; padding:7px 14px; font-size:13px; font-weight:600; cursor:pointer; }
 button.ghost { background:transparent; border:1px solid #4a3a3a; color:#e0a8a8; padding:3px 9px; font-weight:400; }
 .msg { color:#c0a878; font-size:14px; margin-bottom:10px; }
 .danger { border-color:#4a3a3a; }
</style></head><body>
<div class="card">
  <h1>Memory</h1>
  {% if msg %}<div class="msg">{{ msg }}</div>{% endif %}
  <div class="muted">These are the things you have told him recently, kept word for word and offered to the model on
  every turn. Nothing here is generated &mdash; each line is something you said. Removing one takes effect immediately.</div>
  <h2>Recent statements ({{ lines|length }})</h2>
  {% if lines %}
    <ul>
    {% for line in lines %}
      <li><span>{{ line }}</span>
        <form method="post" action="/memory/forget">
          <input type="hidden" name="line" value="{{ line }}">
          <button class="ghost" type="submit">Forget</button>
        </form>
      </li>
    {% endfor %}
    </ul>
  {% else %}
    <div class="muted">Nothing remembered yet. Statements appear here as you talk.</div>
  {% endif %}
</div>
<div class="card">
  <h1>Conversation transcript</h1>
  <div class="muted">{{ transcript_count }} messages stored on this machine, restored when the page loads.
  Deleting them clears the chat window for good; the memory lines above are separate.</div>
  <h2>Danger zone</h2>
  <form method="post" action="/memory/clear_transcript" style="display:inline"
        onsubmit="return confirm('Delete the stored conversation?')">
    <button class="ghost" type="submit">Delete transcript</button>
  </form>
  <form method="post" action="/memory/clear_all" style="display:inline"
        onsubmit="return confirm('Forget every remembered statement?')">
    <button class="ghost" type="submit">Forget everything</button>
  </form>
</div>
</body></html>"""


def transcript_count():
    try:
        with open(TRANSCRIPT) as f:
            return sum(1 for line in f if line.strip())
    except OSError:
        return 0


def forget(line):
    with _lock:
        data = _load()
        data["recent"] = [x for x in (data.get("recent") or []) if x != line]
        _save(data)


def clear_all():
    with _lock:
        data = _load()
        data["recent"] = []
        _save(data)


def clear_transcript():
    try:
        with open(TRANSCRIPT, "w") as f:
            f.write("")
        os.chmod(TRANSCRIPT, 0o600)
    except OSError:
        pass


def _search_wellness(terms, entries=None):
    """Dated wellness lines that mention the terms."""
    if entries is None:
        try:
            import modules.wellness.module as wellness
            entries = wellness.recent_entries(200)
        except Exception:
            entries = []
    out = []
    for entry in entries or []:
        low = (entry or "").lower()
        score = sum(1 for t in set(terms) if t in low)
        if not score:
            continue
        when = (entry or "")[:10] if (entry or "")[:4].isdigit() else ""
        body = (entry or "")[17:] if when and len(entry) > 17 else (entry or "")
        out.append((score, body.strip(), when))
    return out


def _search_transcript(terms, path=None, limit=600):
    """His own lines from the transcript, newest last."""
    if path is None:
        try:
            path = config.data_path("transcript.jsonl")
        except Exception:
            return []
    try:
        with open(path) as f:
            lines = f.readlines()[-limit:]
    except OSError:
        return []
    out = []
    for raw in lines:
        try:
            record = json.loads(raw)
        except ValueError:
            continue
        if record.get("r") != "user":
            continue
        body = (record.get("x") or "").strip()
        if len(body) < 5:
            continue
        score = sum(1 for t in set(terms) if t in body.lower())
        if score:
            out.append((score, body, (record.get("t") or "")[:10]))
    return out


def compose(hits, how_many=2):
    """One or two dated quotes, best first, without repeating itself."""
    ordered = sorted(hits, key=lambda item: -item[0])
    said, seen = [], set()
    for score, body, when in ordered:
        key = " ".join((body or "").lower().split())[:80]
        if key in seen:
            continue
        seen.add(key)
        said.append(((body or "")[:180].strip(), when))
        if len(said) >= how_many:
            break
    if not said:
        return ""
    first, first_when = said[0]
    reply = "You told me" + ((" on " + first_when) if first_when else "") + ": \u201c" + first + "\u201d"
    if len(said) > 1:
        second, second_when = said[1]
        reply += ". You also said" + ((" on " + second_when) if second_when else "") + \
                 ": \u201c" + second + "\u201d"
    return reply + "."


def recent_statements():
    return list(_load().get("recent") or [])


def _age_label(stamp):
    """How long ago, in words. Empty when the entry carries no timestamp."""
    try:
        when = datetime.datetime.fromisoformat(stamp)
    except (TypeError, ValueError):
        return ""
    minutes = (datetime.datetime.now() - when).total_seconds() / 60.0
    if minutes < 50:
        return "just now"
    if minutes < 60 * 20:
        return "%d hours ago" % int(minutes // 60)
    days = int(minutes // (60 * 24))
    if days <= 1:
        return "yesterday"
    if days < 30:
        return "%d days ago" % days
    return "over a month ago"


def summary_text():
    """What the prompt sees. Verbatim, recent, and capped.

    Each line carries how old it is. Without that, "I had a bad night" from
    three days ago reads as this morning, and a valet who cannot tell the
    difference is not keeping a record, he is reciting one.
    """
    lines = recent_statements()
    if not lines:
        return ""
    stamps = _load().get("times") or {}
    body_lines = []
    for line in lines:
        age = _age_label(stamps.get(line, ""))
        body_lines.append(("- (" + age + ") " + line) if age else ("- " + line))
    body = "\n".join(body_lines)
    if len(body) > MAX_INJECT:
        body = body[-MAX_INJECT:]
    return ("Things he has told you recently, in his own words. Treat them as true, "
            "but as his statements rather than measurements, and note how old each one "
            "is:\n" + body)


def _worth_keeping(text):
    low = text.strip().lower()
    if len(low) < 12:
        return False
    if low.startswith(_SKIP_PREFIX):
        return False
    # Questions are not memories. Storing them drowned the real statements and
    # made "what did I tell you" searches noisy.
    if low.rstrip().endswith("?"):
        return False
    if low.startswith(("what", "when", "where", "how", "who", "why", "do ", "did ",
                       "is ", "are ", "can ", "could ", "should ", "was ", "were ",
                       "have i", "did i")):
        return False
    return low not in _SKIP_PREFIX


class Memory(Module):
    id = "memory"
    label = "Memory"
    icon = "\U0001F9E0"
    order = 15
    path = "/memory"

    def register(self, app):
        from flask import Blueprint, redirect, render_template_string, request

        bp = Blueprint("memory_bp", __name__)

        @bp.route("/memory")
        def memory_page():
            return render_template_string(_PAGE, lines=recent_statements(),
                                          msg=request.args.get("msg", ""),
                                          transcript_count=transcript_count())

        @bp.route("/memory/forget", methods=["POST"])
        def memory_forget():
            forget(request.form.get("line", ""))
            return redirect("/memory?msg=Forgotten.")

        @bp.route("/memory/clear_all", methods=["POST"])
        def memory_clear():
            clear_all()
            return redirect("/memory?msg=Memory+cleared.")

        @bp.route("/memory/clear_transcript", methods=["POST"])
        def memory_clear_transcript():
            clear_transcript()
            return redirect("/memory?msg=Transcript+deleted.")

        app.register_blueprint(bp)

    def standing_context(self):
        return summary_text()

    def handle(self, text):
        """Answer 'what did I tell you about X' from the stored lines themselves.

        The 3B model was asked this and replied with a document fact that
        contradicted what he had just said. Recall does not need a model.
        """
        import re
        low = (text or "").strip().lower()
        triggers = ("what did i say", "what did i tell", "what have i told",
                    "what have i said", "do you remember", "remind me what i")
        if not any(t in low for t in triggers):
            return None
        stop = {"what", "did", "say", "tell", "told", "have", "about", "the", "you",
                "me", "my", "i", "that", "this", "was", "were", "is", "are", "do",
                "remember", "remind", "of", "and", "to", "a", "an"}
        terms = [w for w in re.findall(r"[a-z0-9]+", low) if w not in stop and len(w) > 2]
        hits = []
        for line in recent_statements():
            score = sum(1 for t in set(terms) if t in line.lower())
            if score:
                hits.append((score, line, ""))
        # The four kept for the prompt are not the whole record.
        if not hits:
            hits.extend(_search_wellness(terms))
        if not hits:
            hits.extend(_search_transcript(terms))
        if not hits:
            return ("You have not told me anything about that, sir. I looked in the recent "
                    "statements, the wellness log and the transcript.")
        return compose(hits)

    def capture(self, text, reply):
        if not text or not _worth_keeping(text):
            return
        line = " ".join(text.split())[:MAX_LINE]
        with _lock:
            data = _load()
            recent = [ln for ln in (data.get("recent") or []) if ln != line]
            recent.append(line)
            data["recent"] = recent[-KEEP:]
            now_iso = datetime.datetime.now().isoformat(timespec="seconds")
            stamps = data.get("times") or {}
            stamps[line] = now_iso
            data["times"] = {k: v for k, v in stamps.items() if k in data["recent"]}
            data["updated"] = now_iso
            _save(data)


MODULE = Memory()
