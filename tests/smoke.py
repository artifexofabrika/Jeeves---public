"""Smoke test the running appliance. Run on the board: python3 tests/smoke.py

Every check is something a person would notice if it broke: the login page, the
chat page, its stylesheet and script, the icons a phone installs from, the
protected routes staying protected, and the two chat paths that do not need the
model. Exit code 0 means all of it is true.
"""
import json
import os
import ssl
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("JEEVES_BASE", "https://127.0.0.1:8443")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + (("  " + detail) if detail and not ok else ""))


def cookie():
    """A signed session, minted from the board's own key, so no password is typed."""
    import flask
    from flask.sessions import SecureCookieSessionInterface
    import jeeves_auth
    app = flask.Flask("smoke")
    app.secret_key = jeeves_auth.session_secret()
    return SecureCookieSessionInterface().get_signing_serializer(app).dumps({"ok": True})


def get(path, session=None, as_json=False):
    req = urllib.request.Request(BASE + path)
    if session:
        req.add_header("Cookie", "session=" + session)
    try:
        with urllib.request.urlopen(req, context=CTX, timeout=30) as r:
            body = r.read()
            return r.status, r.headers, body
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def post(path, payload, session=None):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(BASE + path, data=data,
                                 headers={"Content-Type": "application/json"})
    if session:
        req.add_header("Cookie", "session=" + session)
    try:
        with urllib.request.urlopen(req, context=CTX, timeout=120) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


s = cookie()

# --- the gate ------------------------------------------------------------
code, _, body = get("/login")
check("login page answers", code == 200, f"status {code}")
check("login page is a password form", b'type="password"' in body)

code, headers, _ = get("/")
check("the chat page requires a login", code in (301, 302), f"status {code}")

code, _, _ = get("/history")
check("history requires a login", code == 401, f"status {code}")

# --- the page and its files ---------------------------------------------
code, _, page = get("/", session=s)
check("the chat page answers when signed in", code == 200, f"status {code}")
check("the page links its stylesheet", b'href="/app.css"' in page)
check("the page loads its script", b'src="/app.js"' in page)
check("the page is not an unfilled template", b"<!--NAV-->" not in page)

code, headers, css = get("/app.css")
check("stylesheet answers", code == 200, f"status {code}")
check("stylesheet is served as css", "text/css" in headers.get("Content-Type", ""))
check("stylesheet is not empty", len(css) > 1000, f"{len(css)} bytes")
disk_css = open(os.path.join(ROOT, "static", "app.css"), "rb").read()
check("stylesheet is the file on disk", css == disk_css)

code, headers, js = get("/app.js")
check("script answers", code == 200, f"status {code}")
check("script is served as javascript", "javascript" in headers.get("Content-Type", ""))
check("script is not empty", len(js) > 10000, f"{len(js)} bytes")
disk_js = open(os.path.join(ROOT, "static", "app.js"), "rb").read()
check("script is the file on disk", js == disk_js)

# --- what a phone installs from -----------------------------------------
code, _, mf = get("/manifest.webmanifest")
check("manifest answers", code == 200, f"status {code}")
try:
    manifest = json.loads(mf)
    check("manifest is JSON", True)
except Exception as exc:
    manifest = {}
    check("manifest is JSON", False, str(exc))

check("manifest names the appliance", bool(manifest.get("name")),
      repr(manifest.get("name")))
check("manifest is installable", manifest.get("display") == "standalone")
for icon in manifest.get("icons", []):
    code, headers, blob = get(icon["src"])
    check(f"icon {icon['src']} answers", code == 200, f"status {code}")
    check(f"icon {icon['src']} is a png", "image/png" in headers.get("Content-Type", ""))

code, headers, _ = get("/favicon.png")
check("favicon answers", code == 200 and "image/png" in headers.get("Content-Type", ""))

# --- speech endpoints refuse an anonymous caller ------------------------
code, headers, body = get("/stt")
check("/stt refuses an anonymous caller", code in (401, 405), f"status {code}")
if code == 401:
    try:
        json.loads(body)
        check("/stt refuses in JSON, not an HTML page", True)
    except Exception:
        check("/stt refuses in JSON, not an HTML page", False, body[:80].decode("utf-8", "replace"))

code, _, body = get("/tts?text=hello")
check("/tts refuses an anonymous caller", code == 401, f"status {code}")

# --- the two chat paths that do not need the model ----------------------
code, raw = post("/chat", {"message": "hello"}, session=s)
check("greeting answers", code == 200, f"status {code}")
try:
    reply = json.loads(raw).get("reply", "")
except Exception:
    reply = ""
check("greeting is the greeting, not a model guess",
      reply.startswith("Doing well"), repr(reply[:80]))
check("greeting does not recite the inventory", "ingested" not in reply.lower(),
      repr(reply[:120]))

code, raw = post("/chat", {"message": "for wellness weight"}, session=s)
check("a wellness question answers", code == 200, f"status {code}")

# --- summary -------------------------------------------------------------
bad = [r for r in results if not r[1]]
print()
print(f"{len(results) - len(bad)} passed, {len(bad)} failed")
if bad:
    for name, _, detail in bad:
        print("  FAILED:", name, detail)
    raise SystemExit(1)
print("the appliance is smoke clean")
