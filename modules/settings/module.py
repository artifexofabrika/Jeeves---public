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
    <button type="submit">Save</button>
  </form>
  <div class="hint">Saved to <code>~/.jeeves/settings.json</code>, outside the repository.
  Changes apply to the next reply. <a href="/">Back to the chat</a></div>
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
                return redirect("/settings")
            from flask import render_template_string
            return render_template_string(_PAGE, s=identity(),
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
