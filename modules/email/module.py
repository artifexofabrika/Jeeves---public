"""Email module — placeholder.

A 294-line implementation already exists in the repository as `email_skill.py`
(IMAP, SMTP, triage, Proton forwarding) and is imported by nothing. It is not
wired here yet, and this module claims no capability.
"""
from flask import Blueprint, render_template_string

from modules import Module

_PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Email</title>
<link rel="icon" type="image/png" href="/favicon.png">
<style>
 body { background:#16161a; color:#e8e6e1; font-family:"Segoe UI",system-ui,sans-serif; margin:0; padding:28px; }
 .card { max-width:760px; margin:0 auto; background:#1e1e24; border:1px solid #2c2c34; border-radius:14px; padding:24px; }
 h1 { color:#c0a878; font-size:18px; margin:0 0 10px; font-weight:600; }
 p { color:#8d8a84; line-height:1.6; font-size:14px; }
 code { color:#e8e6e1; }
</style></head><body>
<div class="card">
  <h1>Email — not built yet</h1>
  <p>Placeholder page. Jeeves does not claim this capability when asked.</p>
  <p>The ingredients exist: <code>email_skill.py</code> handles IMAP fetch, SMTP reply and a
  classification pass, and credentials belong in the keychain outside the repository. What is
  missing is the wiring, a triage policy he actually agrees with, and a decision about which inbox
  this account may touch. It also sends to an undefined address in the forwarding path, so it has
  never run end to end.</p>
</div></body></html>"""


class Email(Module):
    id = "email"
    label = "Email"
    icon = "\u2709"
    order = 40
    path = "/email"

    def register(self, app):
        bp = Blueprint("email_module_bp", __name__)

        @bp.route("/email")
        def email_page():
            return render_template_string(_PAGE)

        app.register_blueprint(bp)


MODULE = Email()
