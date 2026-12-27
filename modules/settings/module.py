"""Settings module: who Jeeves is, and what he calls you.

Deliberately first: it proves the contract on something small, and the identity
it stores is consumed by every other module's prompts.
"""
import json
import os

from flask import Blueprint, redirect, request

from modules import Module

SETTINGS_DIR = os.path.expanduser("~/.jeeves")
SETTINGS_PATH = os.path.join(SETTINGS_DIR, "settings.json")

_PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Settings</title>
<link rel="icon" type="image/png" href="/favicon.png">
<style>
 body { background:#16161a; color:#e8e6e1; font-family:"Segoe UI",system-ui,sans-serif; margin:0; padding:28px; }
 .card { max-width:520px; margin:0 auto; background:#1e1e24; border:1px solid #2c2c34; border-radius:14px; padding:24px; }
 h1 { color:#c0a878; font-size:18px; margin:0 0 18px; font-weight:600; }
 label { display:block; font-size:13px; color:#8d8a84; margin:14px 0 6px; }
 input { width:100%; box-sizing:border-box; background:#232329; border:1px solid #33333c; color:#e8e6e1;
         border-radius:9px; padding:11px 12px; font-size:15px; }
 button { margin-top:20px; background:#c0a878; color:#16161a; border:none; border-radius:9px;
          padding:11px 18px; font-size:15px; font-weight:600; cursor:pointer; }
 .hint { color:#8d8a84; font-size:12px; margin-top:16px; line-height:1.5; }
 a { color:#c0a878; }
</style></head><body>
<div class="card">
  <h1>Identity</h1>
  <form method="post" action="/settings">
    <label>What I am called</label>
    <input name="self_name" value="{{ s.self_name }}" placeholder="Jeeves">
    <label>Your name</label>
    <input name="user_name" value="{{ s.user_name }}" placeholder="Randy">
    <label>What I call you</label>
    <input name="user_address" value="{{ s.user_address }}" placeholder="sir">
    <label>Quiet before he stops listening (milliseconds)</label>
    <input type="number" name="silence_ms" min="500" max="10000" step="100"
           value="{{ v.silence_ms }}">
    <label>Quiet after a reply before the microphone reopens (milliseconds)</label>
    <input type="number" name="resume_ms" min="200" max="10000" step="100"
           value="{{ v.resume_ms }}">
    <button type="submit">Save</button>
  </form>
  <div class="hint">Saved to <code>~/.jeeves/settings.json</code>, outside the repository.
  Identity changes apply to the next reply; the microphone waits apply on the next
  page load. <a href="/">Back to the chat</a></div>
</div>
<div class="card">
  <h1>Password</h1>
  {% if msg %}<div class="hint" style="color:#c0a878">{{ msg }}</div>{% endif %}
  <form method="post" action="/settings/password">
    <label>Current password</label>
    <input type="password" name="current" autocomplete="current-password">
    <label>New password (at least 8 characters)</label>
    <input type="password" name="new" autocomplete="new-password">
    <label>Repeat new password</label>
    <input type="password" name="confirm" autocomplete="new-password">
    <button type="submit">Change password</button>
  </form>
  <div class="hint">Stored only as a scrypt verifier in <code>~/.jeeves/auth.json</code>; the password
  itself is never written anywhere. Five wrong attempts locks that address out for fifteen minutes.</div>
</div>
<div class="card">
  <h1>Phone &amp; certificate</h1>
  <div class="hint">To trust this appliance on your phone, install its certificate once:
  <b><a href="/rootca.pem">download the certificate</a></b>. Then on Android, Settings &rarr;
  Security &rarr; Encryption &amp; credentials &rarr; Install a certificate &rarr; CA certificate,
  and pick the file from Downloads. Android will warn that the network could be monitored; that
  warning stays for any private certificate and is not a fault.</div>
  <div class="hint">Once the padlock is ordinary, Chrome's menu offers <b>Install app</b>, and the
  chat opens full screen with no address bar. No typing needed for any of it.</div>
</div>
<div class="card">
  <h1>Backup</h1>
  {% if b.health == 'ok' %}
  <div class="hint">Last snapshot <b>{{ b.when }}</b> — {{ b.size }}, {{ b.records }} records,
  {{ b.retained }} archives kept. Proved restorable at the time of writing.</div>
  {% else %}
  <div class="hint" style="color:#c0a878">{{ b.note }}</div>
  {% endif %}
  <div class="hint">Archives land in <code>/mnt/jeeves-backup</code>, encrypted with a key held
  outside the repository, and are pruned to the newest 30. Each run is decrypted and proved
  restorable before it counts. Runbook: <code>backup/README.md</code>.</div>
</div>
</body></html>"""


def defaults():
    """Environment-backed fallbacks, so a fresh install needs no file."""
    return {
        "self_name": os.getenv("JEEVES_SELF_NAME", os.getenv("AI_NAME", "Jeeves")),
        "user_name": os.getenv("JEEVES_USER_NAME", os.getenv("USER_NAME", "")),
        "user_address": os.getenv("JEEVES_USER_ADDRESS", "sir"),
    }


def identity():
    """Current identity: file values over environment defaults."""
    values = defaults()
    try:
        with open(SETTINGS_PATH) as f:
            stored = json.load(f)
        for key in values:
            if isinstance(stored.get(key), str) and stored[key].strip():
                values[key] = stored[key].strip()
    except (OSError, ValueError):
        pass
    return values


def save_identity(values):
    os.makedirs(SETTINGS_DIR, exist_ok=True)
    current = identity()
    for key in current:
        if key in values and isinstance(values[key], str):
            current[key] = values[key].strip() or current[key]
    tmp = SETTINGS_PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(current, f, indent=2)
    os.chmod(tmp, 0o600)
    os.replace(tmp, SETTINGS_PATH)
    return current


# --- the microphone waits, the owner's to set (C28, C29) ----------------------

VOICE_DEFAULTS = {"silence_ms": 3000, "resume_ms": 800}
VOICE_MIN = {"silence_ms": 500, "resume_ms": 200}
VOICE_MAX = 10000


def _voice():
    """The two microphone waits, from the settings file, defaults honoured.

    silence_ms is how long a pause ends the recording: the owner asked for
    three seconds on 22 December after 1100 cut him off mid-thought and
    1400 was a compromise. resume_ms is the dead air after a reply before
    the microphone reopens, which costs nothing to shorten. Both are his
    to set on the settings page; neither is to be changed in code.
    """
    values = dict(VOICE_DEFAULTS)
    try:
        with open(SETTINGS_PATH) as f:
            stored = json.load(f)
        voice = stored.get("voice") or {}
        for key in values:
            raw = voice.get(key)
            try:
                n = int(raw)
            except (TypeError, ValueError):
                continue
            if VOICE_MIN[key] <= n <= VOICE_MAX:
                values[key] = n
    except (OSError, ValueError):
        pass
    return values


def save_voice(values):
    """Merge the two waits into the settings file, clamped, never clobbering
    the identity fields the same file holds."""
    current = _voice()
    for key in current:
        try:
            n = int(str(values.get(key, "")).strip())
        except (TypeError, ValueError):
            continue
        if VOICE_MIN[key] <= n <= VOICE_MAX:
            current[key] = n
    try:
        with open(SETTINGS_PATH) as f:
            stored = json.load(f)
    except (OSError, ValueError):
        stored = {}
    if not isinstance(stored, dict):
        stored = {}
    stored["voice"] = current
    tmp = SETTINGS_PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(stored, f, indent=2)
    os.chmod(tmp, 0o600)
    os.replace(tmp, SETTINGS_PATH)
    return current


BACKUP_STATUS_PATH = os.path.join(SETTINGS_DIR, "backup-status.json")
BACKUP_STALE_HOURS = float(os.getenv("JEEVES_BACKUP_STALE_HOURS", "36"))


def _age_hours(stamp):
    from datetime import datetime, timezone
    try:
        when = datetime.fromisoformat(stamp)
    except (TypeError, ValueError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - when).total_seconds() / 3600.0


def _ago(hours):
    """Hours as something a person reads: minutes, hours, days."""
    if hours is None:
        return "unknown"
    minutes = int(round(hours * 60))
    if minutes < 1:
        return "just now"
    if minutes < 90:
        return "%d minutes ago" % minutes
    if hours < 36:
        return "%d hours ago" % int(round(hours))
    return "%d days ago" % int(round(hours / 24.0))


def backup_status():
    """What the backup job last recorded, plus how old that record is.

    The age carries more information than the file does: a timer that stops
    firing leaves a success in the past and nothing else to notice it. A backup
    that has silently stopped is worse than one that never started, because it
    reads as protection.
    """
    try:
        with open(BACKUP_STATUS_PATH) as f:
            stored = json.load(f)
    except (OSError, ValueError):
        return {"health": "never", "note": "the record has never been backed up",
                "last_success": "", "last_verified": "", "archive": "",
                "size": "", "records": 0, "age_hours": None, "retained": 0, "when": "never"}

    age = _age_hours(stored.get("last_success"))
    records = sum(c.get("count", 0) for c in (stored.get("collections") or {}).values()) \
        if isinstance(stored.get("collections"), dict) else 0
    status = {
        "last_attempt": stored.get("last_attempt", ""),
        "last_success": stored.get("last_success", ""),
        "last_verified": stored.get("last_verified", ""),
        "archive": stored.get("archive", ""),
        "error": stored.get("error", ""),
        "retained": stored.get("retained", 0),
        "records": records,
        "age_hours": round(age, 1) if age is not None else None,
        "when": _ago(age),
        "size": "",
    }
    size = stored.get("bytes")
    if isinstance(size, int) and size:
        status["size"] = "%d KB" % (size // 1024) if size < 1024 * 1024 else "%.1f MB" % (size / (1024.0 * 1024))

    if stored.get("verify_error"):
        status["health"] = "failed"
        status["note"] = "the last backup did not verify: %s" % stored["verify_error"]
    elif stored.get("state") == "failed" or status["error"]:
        status["health"] = "failed"
        status["note"] = "the last backup failed: %s" % (status["error"] or "no reason recorded")
    elif age is None:
        status["health"] = "unknown"
        status["note"] = "the last backup is recorded but cannot be dated"
    elif age > BACKUP_STALE_HOURS:
        status["health"] = "stale"
        status["note"] = "the last backup was %d hours ago" % age
    else:
        status["health"] = "ok"
        status["note"] = ""
    return status


class Settings(Module):
    id = "settings"
    label = "Settings"
    icon = "\u2699"
    order = 90
    path = "/settings"

    def register(self, app):
        bp = Blueprint("settings_bp", __name__)

        @bp.route("/settings", methods=["GET", "POST"])
        def settings_page():
            if request.method == "POST":
                save_identity({
                    "self_name": request.form.get("self_name", ""),
                    "user_name": request.form.get("user_name", ""),
                    "user_address": request.form.get("user_address", ""),
                })
                save_voice({
                    "silence_ms": request.form.get("silence_ms", ""),
                    "resume_ms": request.form.get("resume_ms", ""),
                })
                return redirect("/settings?msg=Saved.")
            from flask import render_template_string
            return render_template_string(_PAGE, s=identity(), v=_voice(),
                                          b=backup_status(),
                                          msg=request.args.get("msg", ""))

        @bp.route("/settings/password", methods=["POST"])
        def settings_password():
            import jeeves_auth
            from flask import session as _session
            current = request.form.get("current", "")
            new = request.form.get("new", "")
            confirm = request.form.get("confirm", "")
            if not jeeves_auth.verify(current):
                return redirect("/settings?msg=Current+password+is+incorrect.")
            if new != confirm:
                return redirect("/settings?msg=The+two+new+passwords+do+not+match.")
            try:
                jeeves_auth.set_password(new)
            except ValueError as exc:
                return redirect("/settings?msg=" + str(exc).replace(" ", "+"))
            jeeves_auth.rotate_session_secret()
            _session.clear()
            _session["ok"] = True
            return redirect("/settings?msg=Password+changed.+Other+sessions+signed+out.")

        app.register_blueprint(bp)

    def capabilities(self):
        return "identity settings: what you are called and how I address you."

    def brief(self):
        """Say it in the greeting when the backup has failed or gone quiet.

        Not when there has never been one: a fresh install would nag on every
        greeting and the warning would be trained out of him by the time it
        mattered. 'Never' is on the Settings page instead. A failure is
        different — it reads as protection that is not there.
        """
        status = backup_status()
        if status["health"] in ("failed", "stale", "unknown"):
            note = status["note"].strip()
            return note if note.endswith(".") else note + "."
        return ""

    def handle(self, text):
        low = text.strip().lower()
        if low.startswith("/call me ") or low.startswith("call me "):
            value = text.split("me", 1)[1].strip().rstrip(".")
            if value:
                save_identity({"user_address": value, "user_name": value})
                return f"As you wish. I shall call you {value} from now on."
        if low.startswith("/your name ") or low.startswith("your name is "):
            value = text.split("name", 1)[1].lstrip(" is").strip().rstrip(".")
            if value:
                save_identity({"self_name": value})
                return f"Very good. {value} it is."
        return None


MODULE = Settings()
