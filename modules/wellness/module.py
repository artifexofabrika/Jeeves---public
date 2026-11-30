"""Wellness module: the health record.

Skeleton stage: owns the count and the brief, while the add/retrieve handlers
still live in the chat router. Moving them here is step two of the migration.
"""
import datetime
import os

from modules import Module

# Words that mean "this is about my body or my head". Deliberately narrow:
# capturing everything would bury the signal and store small talk forever.
SIGNALS = (
    "stress", "stressed", "exhausted", "tired", "sleep", "insomnia", "woke",
    "pain", "ache", "headache", "migraine", "back", "knee", "shoulder", "hip",
    "mood", "anxious", "anxiety", "depress", "sad", "angry", "frustrat", "overwhelm",
    "ate", "eating", "breakfast", "lunch", "dinner", "meal", "snack", "coffee",
    "drank", "water", "alcohol", "beer", "wine",
    "medication", "medicine", "pill", "dose", "mg", "supplement", "vitamin",
    "doctor", "clinic", "appointment", "sick", "nausea", "dizzy", "fever", "cough",
    "workout", "exercise", "walked", "ran", "gym", "lifted", "weight", "pounds",
    "blood pressure", "glucose", "sugar", "cholesterol",
)


def _col():
    import lake_utils
    return lake_utils.lake_collection("memory_lake")


def recent_entries(limit=40):
    """Wellness entries newest first. Timestamps are ISO-ish, so lexical sort works."""
    try:
        docs = _col().get(where={"filename": "wellness_log.txt"}).get("documents") or []
    except Exception:
        return []
    docs = [d for d in docs if d]
    docs.sort(reverse=True)
    return docs[:limit]


_PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Health</title>
<style>
 body { background:#16161a; color:#e8e6e1; font-family:"Segoe UI",system-ui,sans-serif; margin:0; padding:26px; font-size:15px; }
 .card { max-width:840px; margin:0 auto 18px; background:#1e1e24; border:1px solid #2c2c34; border-radius:14px; padding:22px; }
 h1 { color:#c0a878; font-size:18px; margin:0 0 6px; font-weight:600; }
 h2 { font-size:13px; color:#8d8a84; margin:18px 0 8px; font-weight:600; text-transform:uppercase; letter-spacing:.4px; }
 .stats { color:#8d8a84; font-size:14px; margin-bottom:8px; }
 .stats b { color:#e8e6e1; }
 input[type=text], textarea { width:100%; box-sizing:border-box; background:#232329; border:1px solid #33333c; color:#e8e6e1;
        border-radius:9px; padding:10px 12px; font-size:14px; font-family:inherit; margin-bottom:10px; }
 textarea { min-height:210px; resize:vertical; line-height:1.5; }
 .row { display:flex; gap:10px; align-items:flex-start; }
 .row input { flex:1; }
 button { background:#c0a878; color:#16161a; border:none; border-radius:9px; padding:10px 18px; font-size:15px; font-weight:600; cursor:pointer; white-space:nowrap; }
 ul.entries { list-style:none; padding:0; margin:0; max-height:340px; overflow-y:auto; }
 ul.entries li { padding:7px 0; border-bottom:1px solid #26262e; font-size:14px; }
 .muted { color:#8d8a84; font-size:13px; }
 .msg { color:#c0a878; font-size:14px; margin-bottom:10px; }
 a { color:#c0a878; }
</style></head><body>
<div class="card">
  <h1>Health</h1>
  {% if msg %}<div class="msg">{{ msg }}</div>{% endif %}
  <div class="stats"><b>{{ total }}</b> wellness entries on file &middot; <b>{{ today }}</b> logged today</div>
  <h2>Log something</h2>
  <form method="post" action="/health/add">
    <div class="row">
      <input type="text" name="text" placeholder="e.g. two eggs and coffee; back ache eased after stretching; slept 7h">
      <button type="submit">Log</button>
    </div>
  </form>
</div>
<div class="card">
  <h1>Recent entries</h1>
  <h2>Newest first</h2>
  {% if entries %}
    <ul class="entries">{% for e in entries %}<li>{{ e }}</li>{% endfor %}</ul>
  {% else %}
    <div class="muted">Nothing logged yet. Entries appear here when you log them, or when a passing remark about your body or mood is recorded.</div>
  {% endif %}
</div>
<div class="card">
  <h1>Standing rules</h1>
  <div class="muted" style="margin-bottom:10px">These are injected into every reply. Edit the wording and save; no restart needed.</div>
  <form method="post" action="/health/rules">
    <textarea name="rules">{{ rules }}</textarea>
    <button type="submit">Save rules</button>
  </form>
</div>
</body></html>"""


def counts():
    """(total entries, entries dated today). Truthful zero on any failure."""
    try:
        col = _col()
        docs = col.get(where={"filename": "wellness_log.txt"}).get("documents") or []
    except Exception:
        return (0, 0)
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    total = len([d for d in docs if d])
    today_n = len([d for d in docs if d and today in d])
    return (total, today_n)


class Wellness(Module):
    id = "wellness"
    label = "Health"
    order = 20
    path = "/health"

    def register(self, app):
        from flask import Blueprint, redirect, render_template_string, request

        bp = Blueprint("health_bp", __name__)

        @bp.route("/health", methods=["GET"])
        def health_page():
            return render_template_string(_PAGE, msg=request.args.get("msg", ""),
                                          total=counts()[0], today=counts()[1],
                                          entries=recent_entries(40),
                                          rules=self.standing_context())

        @bp.route("/health/add", methods=["POST"])
        def health_add():
            text = (request.form.get("text") or "").strip()
            if not text:
                return redirect("/health?msg=Nothing+to+log.")
            try:
                import lake_utils
                stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
                lake_utils.store_wellness_entry(f"{stamp}: {text}")
                return redirect("/health?msg=Logged.")
            except Exception as exc:  # noqa: BLE001
                return redirect(f"/health?msg=Failed:+{type(exc).__name__}")

        @bp.route("/health/rules", methods=["POST"])
        def health_rules():
            body = (request.form.get("rules") or "").strip()
            path = os.path.expanduser("~/.jeeves/health-rules.md")
            try:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w") as f:
                    f.write(body + "\n")
                os.chmod(path, 0o600)
                return redirect("/health?msg=Rules+saved.")
            except Exception as exc:  # noqa: BLE001
                return redirect(f"/health?msg=Save+failed:+{type(exc).__name__}")

        app.register_blueprint(bp)

    def standing_context(self):
        """Rules that must be present on every turn, not just when retrieved.

        Kept in ~/.jeeves/health-rules.md so he can tune the wording without a
        code change, and outside the repository because it is his.
        """
        path = os.path.expanduser("~/.jeeves/health-rules.md")
        try:
            with open(path) as f:
                text = f.read().strip()
            return text[:4000]
        except OSError:
            return ""

    def capabilities(self):
        return ("wellness entries you log \u2014 food, symptoms, mood, medication, sleep \u2014 "
                "stored on this machine and sent nowhere.")

    def brief(self):
        total, today = counts()
        if total == 0:
            return ""
        if today == 0:
            return f"{total} wellness {'entry' if total == 1 else 'entries'} on file, none logged today."
        return (f"{total} wellness {'entry' if total == 1 else 'entries'} on file, "
                f"{today} logged today.")

    def capture(self, text, reply):
        """Record a passing remark that carries health signal.

        Called after every exchange by the core. Explicit 'add to wellness'
        messages are already stored by their own handler, so they are skipped
        here to avoid double entries.
        """
        low = (text or "").lower()
        if "add to wellness" in low:
            return
        if len(text.strip()) < 15:
            return
        if not any(s in low for s in SIGNALS):
            return
        try:
            import re
            import lake_utils
            clean = re.sub(r"^\s*(jeeves|hey|hi|well|so|and)\b[,\s]+", "", text.strip(),
                           flags=re.IGNORECASE)
            stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            lake_utils.store_wellness_entry(f"{stamp}: {clean}")
        except Exception:
            pass


MODULE = Wellness()
