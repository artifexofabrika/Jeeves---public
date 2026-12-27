"""Render the page the way the route does, without importing the whole app."""
html = open("static/app.html", encoding="utf-8").read()

page = html.replace("<!--NAV-->", '<div class="brand">Beeker</div>\n<a href="/">Chat</a>')
page = page.replace("Jeeves", "Beeker")          # the route's single substitution
page = page.replace("Good day, sir.", "Good day, Randy.")

checks = [
    ("nav filled", "<!--NAV-->" not in page and 'class="brand"' in page),
    ("name substituted everywhere", "Jeeves" not in page),
    ("address substituted", "Good day, Randy." in page),
    ("stylesheet linked", 'href="/app.css"' in page),
    ("script loaded", 'src="/app.js"' in page),
    ("composer present", 'id="q"' in page and 'id="mic"' in page and 'id="send"' in page),
    ("rail present", 'id="rail"' in page),
    ("no inline style block", "<style>" not in page),
    ("no inline script block", "<script>" not in page),
    ("the old name survives nowhere", "Speak to Jeeves" not in page
     and 'content="Jeeves"' not in page),
]

js = open("static/app.js", encoding="utf-8").read()

checks += [
    ("the end-of-turn pause is the server's, not a constant",
     "var SILENCE_MS = 3000" not in js),
    ("the page injects the timing defaults", "<!--TIMING-->" in html),
    ("the script reads the injected waits", "TIMING.silence_ms" in js
     and "TIMING.resume_ms" in js),
    ("the old three-second resume default is gone", "RESUME_MS = 3000" not in js),
    ("the reply speaks from its first sentence", "firstSentence" in js
     and "/tts?text=" in js),
    ("the rest of the reply is prefetched", "createObjectURL" in js),
    ("one audio element for the life of the page", js.count("new Audio(") == 1),
]

bad = 0
for name, ok in checks:
    print(("PASS " if ok else "FAIL ") + name)
    bad += 0 if ok else 1

print()
print("page size:", len(page), "characters")
if bad:
    print(bad, "failed")
    raise SystemExit(1)
print("the page assembles correctly")
