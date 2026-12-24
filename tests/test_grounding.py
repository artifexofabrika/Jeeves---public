"""C5: search grounding, proven with pages that never leave this file.

The scope of work rules (section 5A) that a figure answer fetches the page,
copies the figure exactly as the page states it, cites the page, and never
lets the model compose a number. Every case below runs on local strings:
fetchers and searchers are fakes, so the gate spends no search credit,
makes no network call, and never sends his words anywhere.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from core import grounding

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)[:180]) if detail and not ok else ""))


# --- a page that states the figure ------------------------------------------

GOLD_PAGE = (
    "The current Gold spot price is $2,648.10 per troy ounce as of "
    "09:16 ET. Gold rallied on the session. About GoldFacts: we track "
    "spot prices every minute. The price of silver is $29.44. "
    "Copyright 2026.")

GOLD_HIT = {
    "title": "Gold Price Today | GoldFacts",
    "url": "https://example.com/gold",
    "snippet": "The current Gold spot price is $2,648.10 per troy ounce.",
}

GOLD_FAKE = {"https://example.com/gold": GOLD_PAGE}


def gold_fetch(url, timeout=12):
    return GOLD_FAKE.get(url)


kind, reply = grounding.grounded_reply("price of gold today", [GOLD_HIT],
                                       fetch=gold_fetch)
check("the gold figure is copied from the page, not composed",
      kind == "answer" and "2,648.10" in reply and "2650" not in reply, reply)
check("the answer is quiet: no label, no address",
      "not your records" not in reply and "Source:" not in reply
      and "example.com" not in reply, reply)
check("the source is remembered for the asking",
      grounding.last_source() == ("Gold Price Today", "https://example.com/gold"),
      grounding.last_source())
check("the answer states the figure with its unit", "$2,648.10" in reply and "per troy ounce" in reply, reply)

# A snippet only, because the page will not fetch. The snippet is still the
# provider's figure, never the model's.
kind, reply = grounding.grounded_reply("price of gold today", [GOLD_HIT], fetch=None)
check("a page that will not fetch falls back to the snippet",
      kind == "answer" and "2,648.10" in reply and "Source:" not in reply, reply)

# A query whose page and snippet state no figure at all.
EMPTY_HIT = {"title": "Gold notes", "url": "https://example.com/no",
             "snippet": "Gold has been valued for centuries."}
kind, reply = grounding.grounded_reply("price of gold today", [EMPTY_HIT],
                                       fetch=lambda u, timeout=12: None)
check("no figure anywhere is a plain refusal, never a guess",
      kind == "refusal" and "will not" in reply, reply)

# --- the figure-hunting rules ------------------------------------------------

check("a price question hunts money",
      grounding.figure_hint("what is the price of gold today") == ("$",), "")
check("a weather question hunts temperature",
      grounding.figure_hint("what is the weather in Columbus tomorrow") == ("°",), "")
check("a rain question hunts percent",
      grounding.figure_hint("chance of rain today") == ("%",), "")
check("a price and rain question hunts both",
      set(grounding.figure_hint("price of gold and chance of rain")) == {"$", "%"}, "")
check("a personal question hunts no figure",
      grounding.figure_hint("what is my temperature") == (), "")
check("a words question hunts no figure",
      grounding.figure_hint("what does rhodiola rosea do") == (), "")
check("a single-word hint matches whole words only",
      grounding.figure_hint("golden retriever facts") == ()
      and grounding.figure_hint("brain training games") == (), "")

# His own number in the query is not the answer he is looking for.
WX_PAGE = ("Today's forecast for Columbus: high 36 F, low 22 F, "
           "10% chance of precipitation. Wind light. Tomorrow: high 38 F.")
WX_HIT = {"title": "Columbus Weather Forecast", "url": "https://example.com/wx",
          "snippet": "Today's forecast for Columbus: high 36 F, low 22 F, 10% chance of precipitation."}
WX_FAKE = {"https://example.com/wx": WX_PAGE}

kind, reply = grounding.grounded_reply("weather in Columbus today", [WX_HIT],
                                       fetch=lambda u, timeout=12: WX_FAKE.get(u))
check("the weather figure is copied from the page",
      kind == "answer" and ("36" in reply or "22" in reply), reply)
check("the weather answer remembers the page",
      grounding.last_source() == ("Columbus Weather Forecast", "https://example.com/wx"),
      grounding.last_source())

# A year is not a price, even when the query carries one.
YEAR_PAGE = "Gold historical prices. In 2026 gold opened at $2,530.00. Data set 2026."
YEAR_HIT = {"title": "Gold prices", "url": "https://example.com/y",
            "snippet": "In 2026 gold opened at $2,530.00."}
kind, reply = grounding.grounded_reply("price of gold 2026", [YEAR_HIT],
                                       fetch=lambda u, timeout=12: YEAR_PAGE)
check("a bare year is not given as the price",
      kind == "answer" and "2,530.00" in reply and "2026 is" not in reply, reply)

# --- the page-shaped query ---------------------------------------------------

check("a gold query is reshaped to ask for the page",
      grounding.search_page_terms("spot price of gold today") == "gold price page", "")
check("a weather query names the place",
      grounding.search_page_terms("what is the weather in Columbus tomorrow") == "Columbus weather forecast", "")
check("a plain question is left as content words",
      grounding.search_page_terms("what does rhodiola rosea do for focus") ==
      "rhodiola rosea focus", "")
check("a words question with nothing left is not reshaped",
      grounding.search_page_terms("what is the weather") == "", "")

# --- the speech-side strip ----------------------------------------------------

SPEECH = grounding.spoken_text(
    "The price of gold is $2,648.10 per ounce, up 0.8%. High 36 F, low 22 F, 10% chance of rain.")
check("the spoken text spells out dollars",
      "$" not in SPEECH and "2,648 dollars and 10 cents" in SPEECH, SPEECH)
check("the spoken text spells out percent",
      "10 percent chance" in SPEECH and "%" not in SPEECH, SPEECH)
check("the spoken text spells out degrees",
      "36 degrees F" in SPEECH, SPEECH)

# --- module-level note -------------------------------------------------------

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
