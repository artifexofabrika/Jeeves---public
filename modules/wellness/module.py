"""Wellness module: the health record.

Skeleton stage: owns the count and the brief, while the add/retrieve handlers
still live in the chat router. Moving them here is step two of the migration.
"""
import datetime
import os
import re

from modules import Module

# Words that mean "this is about my body or my head". Deliberately narrow:
# capturing everything would bury the signal and store small talk forever.
ACTIVITY_WORDS = ("ran", "run", "running", "walked", "walk", "walking", "cycled", "cycle",
                  "bike", "biked", "swam", "swim", "hiked", "hike", "lifted", "gym",
                  "workout", "exercise", "yoga", "row", "rowed", "elliptical", "steps")

SIGNALS = (
    "stress", "stressed", "exhausted", "tired", "sleep", "insomnia", "woke",
    "pain", "ache", "headache", "migraine", "back pain", "my back", "lower back",
    "knee", "shoulder", "hip",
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


def _label_key(label):
    """Chronological key for labels like 'Late Oct' or '16 Nov'."""
    months = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6, "Jul": 7,
              "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}
    parts = label.split()
    if label.strip().lower() == "late oct":
        return (10, 31)
    try:
        if len(parts) == 2 and parts[1] in months:
            return (months[parts[1]], int(parts[0]))
    except ValueError:
        pass
    return (0, 0)


def weight_series():
    """(label, lb) pairs in chronological order, parsed from the weight tables.

    Chroma returns chunks in no guaranteed order, so the rows are sorted by
    parsed date rather than trusted as they arrive. De-duplicated on the label,
    because the export and the handoff repeat the same readings.
    """
    import re
    rows, seen = [], set()
    try:
        col = _col()
        for source in ("health-export-2026-11", "health-handoff-current"):
            try:
                docs = col.get(where={"source": source}).get("documents") or []
            except Exception:
                docs = []
            for doc in docs:
                for line in (doc or "").splitlines():
                    m = re.match(r"\|\s*([A-Za-z0-9 ]{3,12}?)\s*\|\s*(\d{2,3}(?:\.\d)?)\s*\|", line)
                    if not m:
                        continue
                    label = m.group(1).strip()
                    if label.lower() == "date" or label.startswith("---"):
                        continue
                    if label in seen:
                        continue
                    seen.add(label)
                    rows.append((label, float(m.group(2))))
    except Exception:
        return []
    if not rows:
        return []
    year = datetime.datetime.now().year
    rows.sort(key=lambda r: (_label_key(r[0]), r[1]))
    # Late Oct belongs before 5 Nov, and any unparsable label sorts last.
    return [(label, value) for label, value in rows if _label_key(label) != (0, 0)] or rows


def weight_svg(points, width=560, height=150, pad=26):
    """Minimal inline sparkline. No library, no network, no canvas."""
    if len(points) < 2:
        return ""
    values = [v for _, v in points]
    lo, hi = min(values) - 1.0, max(values) + 1.0
    span = max(hi - lo, 0.1)
    step = (width - 2 * pad) / (len(values) - 1)
    coords = []
    for i, v in enumerate(values):
        x = pad + i * step
        y = height - pad - ((v - lo) / span) * (height - 2 * pad)
        coords.append((round(x, 1), round(y, 1)))
    line = " ".join(f"{x},{y}" for x, y in coords)
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#c0a878"/>' for x, y in coords)
    first, last = points[0], points[-1]
    return (
        f'<svg viewBox="0 0 {width} {height}" width="100%" height="{height}" '
        f'style="background:#191920;border:1px solid #2c2c34;border-radius:10px">'
        f'<polyline points="{line}" fill="none" stroke="#c0a878" stroke-width="2"/>'
        f'{dots}'
        f'<text x="{pad}" y="{height-6}" fill="#8d8a84" font-size="11">{first[0]} · {first[1]:g}</text>'
        f'<text x="{width-pad}" y="{height-6}" fill="#8d8a84" font-size="11" text-anchor="end">'
        f'{last[0]} · {last[1]:g}</text>'
        f'</svg>'
    )


_SIGNAL_RE = None


def _signal_re():
    """Word-boundary match for signals and activities.

    Substring matching put "I would leave it in the future state" into the
    wellness log, because "state" contains "ate". A record that quietly acquires
    sentences like that is worse than no record.
    """
    global _SIGNAL_RE
    if _SIGNAL_RE is None:
        import re
        terms = sorted(set(SIGNALS) | set(ACTIVITY_WORDS), key=len, reverse=True)
        _SIGNAL_RE = re.compile(
            r"\b(?:" + "|".join(re.escape(t) for t in terms) + r")(?:s|es)?\b", re.IGNORECASE)
    return _SIGNAL_RE


def recent_entries(limit=40):
    """Wellness entries newest first. Timestamps are ISO-ish, so lexical sort works."""
    try:
        docs = _col().get(where={"filename": "wellness_log.txt"}).get("documents") or []
    except Exception:
        return []
    docs = [d for d in docs if d]
    docs.sort(reverse=True)
    return docs[:limit]


def entries_detailed(limit=40):
    """Entries with their record ids, so one can be corrected or removed."""
    try:
        got = _col().get(where={"filename": "wellness_log.txt"})
        ids = got.get("ids") or []
        docs = got.get("documents") or []
    except Exception:
        return []
    rows = [{"id": i, "text": d} for i, d in zip(ids, docs) if d]
    rows.sort(key=lambda r: r["text"], reverse=True)
    return rows[:limit]


def forget_entry(entry_id):
    if not entry_id:
        return 0
    try:
        _col().delete(ids=[entry_id])
        return 1
    except Exception:
        return 0


def update_entry(entry_id, text):
    if not entry_id or not text.strip():
        return False
    try:
        _col().update(ids=[entry_id], documents=[text.strip()])
        return True
    except Exception:
        return False


_PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Health</title>
<link rel="icon" type="image/png" href="/favicon.png">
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
 ul.entries li { display:flex; gap:10px; align-items:center; padding:7px 0; border-bottom:1px solid #26262e; font-size:14px; }
 ul.entries .etext { flex:1; }
 .edit { color:#c0a878; font-size:12px; text-decoration:none; }
 button.ghost { background:transparent; border:1px solid #4a3a3a; color:#e0a8a8; padding:3px 9px; font-size:12px; font-weight:400; }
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
  <h1>Weight trend</h1>
  {% if series %}
    <div class="stats"><b>{{ series[-1][1]|round(1) }}</b> lb latest &middot; {{ '%+.1f'|format(delta) }} lb across {{ span }} readings</div>
    {{ svg|safe }}
  {% else %}
    <div class="muted">No weight readings found in the lake yet. They appear once a document containing a dated weight table is ingested.</div>
  {% endif %}
</div>
<div class="card">
  <h1>Heart rate</h1>
  {% if hearts %}
    <div class="stats"><b>{{ heart_avg|round(0)|int }}</b> bpm average over {{ hearts|length }} reading{% if hearts|length != 1 %}s{% endif %}</div>
    {{ heart_svg|safe }}
  {% else %}
    <div class="muted">No dated heart rate readings yet. A line like "waking HR 62 bpm" is enough.</div>
  {% endif %}
</div>
<div class="card">
  <h1>Calories</h1>
  {% if calories %}
    <div class="stats"><b>{{ calorie_avg|round(0)|int }}</b> average across {{ calories|length }} logged day{% if calories|length != 1 %}s{% endif %}</div>
    {{ calorie_svg|safe }}
  {% else %}
    <div class="muted">No calorie figures logged yet. Say the number, as in "lunch was 600 calories".</div>
  {% endif %}
</div>
<div class="card">
  <h1>What stands out</h1>
  {% if notes %}
    <ul class="entries">
    {% for n in notes %}<li><span class="etext">{{ n }}</span></li>{% endfor %}
    </ul>
  {% else %}
    <div class="muted">Nothing unusual in the entries I can see. These are counting, not judgement.</div>
  {% endif %}
</div>
<div class="card">
  <h1>Recent entries</h1>
  <h2>Newest first</h2>
  {% if entries %}
    <ul class="entries">
    {% for e in entries %}
      <li>
        <span class="etext">{{ e.text }}</span>
        <a class="edit" href="/health/edit?id={{ e.id }}">Correct</a>
        <form method="post" action="/health/forget" style="display:inline"
              onsubmit="return confirm('Remove this entry for good?')">
          <input type="hidden" name="id" value="{{ e.id }}">
          <button class="ghost" type="submit">Forget</button>
        </form>
      </li>
    {% endfor %}
    </ul>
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


_EDIT = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Correct entry</title>
<link rel="icon" type="image/png" href="/favicon.png">
<style>
 body { background:#16161a; color:#e8e6e1; font-family:"Segoe UI",system-ui,sans-serif; margin:0; padding:26px; }
 .card { max-width:760px; margin:0 auto; background:#1e1e24; border:1px solid #2c2c34; border-radius:14px; padding:22px; }
 h1 { color:#c0a878; font-size:18px; margin:0 0 12px; font-weight:600; }
 textarea { width:100%; box-sizing:border-box; min-height:120px; background:#232329; border:1px solid #33333c;
            color:#e8e6e1; border-radius:9px; padding:10px 12px; font-size:14px; font-family:inherit; margin-bottom:12px; }
 button { background:#c0a878; color:#16161a; border:none; border-radius:9px; padding:10px 18px; font-size:15px; font-weight:600; cursor:pointer; }
 a { color:#8d8a84; margin-left:12px; font-size:14px; }
 .muted { color:#8d8a84; font-size:13px; margin-bottom:12px; }
</style></head><body>
<div class="card">
  <h1>Correct entry</h1>
  <div class="muted">Edit the wording and save. The old text is replaced, not kept.</div>
  <form method="post" action="/health/save">
    <input type="hidden" name="id" value="{{ id }}">
    <textarea name="text">{{ text }}</textarea>
    <button type="submit">Save correction</button>
    <a href="/health">Cancel</a>
  </form>
</div>
</body></html>"""


def get_entry(entry_id):
    try:
        got = _col().get(ids=[entry_id])
        docs = got.get("documents") or []
        return docs[0] if docs else ""
    except Exception:
        return ""


class Wellness(Module):
    id = "wellness"
    label = "Health"
    icon = "\U0001F49A"
    order = 20
    path = "/health"

    def register(self, app):
        from flask import Blueprint, redirect, render_template_string, request

        bp = Blueprint("health_bp", __name__)

        @bp.route("/health", methods=["GET"])
        def health_page():
            series = weight_series()
            delta = (series[-1][1] - series[0][1]) if len(series) > 1 else 0.0
            # The tab and the chat read the same arithmetic, from the same lines.
            import core.health as health_core
            said = recent_entries(400)
            drawn = health_core.summary_for(said)
            return render_template_string(_PAGE, msg=request.args.get("msg", ""),
                                          total=counts()[0], today=counts()[1],
                                          entries=entries_detailed(40),
                                          rules=self.standing_context(),
                                          series=series, svg=weight_svg(series),
                                          delta=delta, span=len(series),
                                          hearts=health_core.labelled(drawn["hearts"]),
                                          heart_svg=weight_svg(health_core.labelled(drawn["hearts"])),
                                          heart_avg=drawn["heart_average"],
                                          calories=health_core.labelled(drawn["calories"]),
                                          calorie_svg=weight_svg(health_core.labelled(drawn["calories"])),
                                          calorie_avg=drawn["calorie_average"],
                                          notes=drawn["notes"])

        @bp.route("/health/forget", methods=["POST"])
        def health_forget():
            n = forget_entry(request.form.get("id", ""))
            return redirect(f"/health?msg={('Entry+removed.' if n else 'Entry+not+found.')}")

        @bp.route("/health/edit", methods=["GET"])
        def health_edit():
            entry_id = request.args.get("id", "")
            return render_template_string(_EDIT, id=entry_id, text=get_entry(entry_id))

        @bp.route("/health/save", methods=["POST"])
        def health_save():
            ok = update_entry(request.form.get("id", ""), request.form.get("text", ""))
            return redirect(f"/health?msg={('Correction+saved.' if ok else 'Could+not+save.')}")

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
        here to avoid double entries. Questions are never stored: asking what
        the weight was is not a measurement, and storing it pollutes the record
        with the system talking to itself.
        """
        low = (text or "").strip().lower()
        if "add to wellness" in low:
            return
        if len(text.strip()) < 15:
            return
        if low.endswith("?") or low.startswith(
                ("what", "when", "where", "how", "who", "why", "do ", "did ",
                 "is ", "are ", "can ", "could ", "should ", "was ", "were ")):
            return
        # Ambient speech must not become a medical record. Something he happens
        # to say near the microphone — a lyric, a remark about the code — is not
        # a measurement, and on 2026-11-30 a Bowie lyric and a sentence about the
        # model both went into the wellness log. An entry now needs either an
        # explicit logging phrase or a first-person statement naming something
        # concrete, which is what separates "my knee ached on the walk" from
        # "the kids will just crash with God-given ass".
        import re
        explicit = any(m in low for m in ("log ", "note that", "record that", "log that"))
        first_person = bool(re.search(r"\b(i|i've|i'm|i'd|my|we|we've|our)\b", low))
        if not (explicit or first_person):
            return
        if not _signal_re().search(low):
            return
        try:
            import lake_utils
            clean = re.sub(r"^\s*(jeeves|hey|hi|well|so|and)\b[,\s]+", "", text.strip(),
                           flags=re.IGNORECASE)
            stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            # A watch or an app is a report, not a measurement made here. Say so
            # in the entry, so a later answer never presents it as counted.
            reported = any(w in low for w in ("strava", "watch", "tracker", "app says",
                                              "app told me", "my phone says"))
            lake_utils.store_wellness_entry(f"{stamp}: {clean}{' (as reported)' if reported else ''}")
        except Exception:
            pass

    def handle(self, text):
        """Answer weight questions from dated records, never from guesswork."""
        import re
        low = (text or "").strip().lower()
        if "weight" not in low:
            return None
        if not any(k in low for k in ("this morning", "today", "latest", "current",
                                      "right now", "most recent", "last")):
            return None
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        for entry in recent_entries(40):
            if entry.startswith(today) and "weight" in entry.lower():
                # Skip the "YYYY-MM-DD HH:MM: " prefix: matching against the
                # whole line once returned the year as the weight.
                body = entry[17:] if len(entry) > 17 else entry
                m = re.search(r"(\d{2,3}(?:\.\d)?)\s*(?:lb|lbs|pounds)", body, re.IGNORECASE)
                if not m:
                    m = re.search(r"(?:weight\s+(?:was|is)\s+|weighed\s+)(\d{2,3}(?:\.\d)?)",
                                  body, re.IGNORECASE)
                if m:
                    return (f"Today's log has {m.group(1)} lb at {entry[11:16]}, from your own entry, "
                            f"sir.")
        series = weight_series()
        if series:
            label, value = series[-1]
            return (f"Nothing logged today, sir. The most recent dated reading in your records is "
                    f"{value:g} lb on {label} \u2014 that comes from your documents, not from this morning.")
        return "Nothing logged today, and no dated readings on file."


MODULE = Wellness()


# --- What he says when he is telling me to write something down -------------
# He asked for his own phrasing, not one magic sentence, so several ways of
# saying "put this in my record" all land in the same place.
ADD_PHRASES = (
    "add to wellness", "add to my health", "add this to my health",
    "log this to my health", "log to my health", "put this in my health",
    "note this in my health", "add this to wellness", "log this in my health",
)


def is_log_request(text):
    """True when the sentence is an instruction to store something."""
    low = (text or "").lower()
    return any(p in low for p in ADD_PHRASES)


def note_from(text):
    """The note itself: the instruction, the address and the punctuation gone.

    "Beeker, add to wellness: back aching after the walk" stores as
    "back aching after the walk". Anything else puts the command into the
    medical record, which is how the old code ended up storing his instructions
    as if they were symptoms.
    """
    body = text or ""
    for phrase in sorted(ADD_PHRASES, key=len, reverse=True):
        body = re.sub(re.escape(phrase), "", body, flags=re.IGNORECASE)
    # The address and the joining words that survive the phrase being cut out.
    body = re.sub(
        r"^[\s,;:.\-]*(?:(?:beeker|jeeves|amanuensis|hey|hi|ok|okay|so|well|and)\b[\s,;:.\-]*)*",
        "", body, flags=re.IGNORECASE)
    body = re.sub(r"\s+([,;:])", r"\1", body)
    body = re.sub(r"^[\s,;:.\-]+", "", body)
    body = re.sub(r"\s{2,}", " ", body).strip()
    return body or (text or "").strip()
