"""Stocks module — placeholder.

Declares no capabilities by design: the page must be the only thing claiming
anything, and it claims only that this is not built.
"""
from flask import Blueprint, render_template_string

from modules import Module

_PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Stocks</title>
<link rel="icon" type="image/png" href="/favicon.png">
<style>
 body { background:#16161a; color:#e8e6e1; font-family:"Segoe UI",system-ui,sans-serif; margin:0; padding:28px; }
 .card { max-width:760px; margin:0 auto; background:#1e1e24; border:1px solid #2c2c34; border-radius:14px; padding:24px; }
 h1 { color:#c0a878; font-size:18px; margin:0 0 10px; font-weight:600; }
 p { color:#8d8a84; line-height:1.6; font-size:14px; }
 code { color:#e8e6e1; }
</style></head><body>
<div class="card">
  <h1>Stocks — not built yet</h1>
  <p>Placeholder page, so the navigation shows the intended product. Jeeves does not claim this
  capability when asked.</p>
  <p><code>trading_advisor.py</code> already talks to Alpaca's paper API and can place an order, but
  its <code>main()</code> raises <code>NameError</code> on any run after the first of the day: it
  reads <code>portfolio_value</code> before assigning it, and the daily-loss limit is a placeholder
  returning <code>False</code>. No scheduler runs it either. That is M7 work, and it is the part of
  this project where being wrong costs money.</p>
</div></body></html>"""


class Stocks(Module):
    id = "stocks"
    label = "Stocks"
    icon = "\U0001F4C8"
    order = 35
    path = "/stocks"

    def register(self, app):
        bp = Blueprint("stocks_bp", __name__)

        @bp.route("/stocks")
        def stocks_page():
            return render_template_string(_PAGE)

        app.register_blueprint(bp)


MODULE = Stocks()
