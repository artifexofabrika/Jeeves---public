"""Crypto module — placeholder.

Present so the navigation shows what the appliance is meant to become, and so
the page can say plainly that it is not built. It declares no capabilities:
the model must not claim a feature that does not exist.
"""
from flask import Blueprint, render_template_string

from modules import Module

_PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Crypto</title>
<link rel="icon" type="image/png" href="/favicon.png">
<style>
 body { background:#16161a; color:#e8e6e1; font-family:"Segoe UI",system-ui,sans-serif; margin:0; padding:28px; }
 .card { max-width:760px; margin:0 auto; background:#1e1e24; border:1px solid #2c2c34; border-radius:14px; padding:24px; }
 h1 { color:#c0a878; font-size:18px; margin:0 0 10px; font-weight:600; }
 p { color:#8d8a84; line-height:1.6; font-size:14px; }
 code { color:#e8e6e1; }
</style></head><body>
<div class="card">
  <h1>Crypto — not built yet</h1>
  <p>This page is a placeholder so the navigation reflects the intended product rather than only
  what exists. Nothing here is wired up, and Jeeves does not claim this capability when asked.</p>
  <p>The old code holds three competing implementations: <code>crypto_sim.py</code> (paper trading,
  working), <code>crypto_sim_advisor.py</code> (an LLM brain for it), and
  <code>live_trading_advisor.py</code> with <code>broker.py</code> and the exchange adapters
  (Coinbase, never called). Milestone M7 collapses those to one path with real caps and an approval
  step before anything orders anything.</p>
</div></body></html>"""


class Crypto(Module):
    id = "crypto"
    label = "Crypto"
    icon = "\u20bf"
    order = 30
    path = "/crypto"

    def register(self, app):
        bp = Blueprint("crypto_bp", __name__)

        @bp.route("/crypto")
        def crypto_page():
            return render_template_string(_PAGE)

        app.register_blueprint(bp)


MODULE = Crypto()
