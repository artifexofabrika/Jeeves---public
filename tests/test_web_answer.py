"""C6 and C25: figures from the web, proven on fake pages.

The owner's three conditions (scope of work section 5A): fetch the page,
copy the figure exactly as the page states it and cite the page, and never
let the model compose a number. The model is not consulted at all here,
which is the proof. Every case runs on local strings, so the gate spends
no search credit and touches no network.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from core import grounding, web_answer

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)[:180]) if detail and not ok else ""))


# --- the two questions, with the web replaced by two strings -----------------

GOLD_PAGE = ("The current Gold spot price is $2,648.10 per troy ounce "
             "as of 09:16 ET.")
GOLD_HITS = [{"title": "Gold Price Today | GoldFacts",
              "url": "https://example.com/gold",
              "snippet": "The current Gold spot price is $2,648.10 per troy ounce."}]
PAGES = {"https://example.com/gold": GOLD_PAGE}

WX_PAGE = ("Columbus, Ohio forecast. Today: high 36 F, low 22 F, "
           "10% chance of precipitation.")
WX_HITS = [{"title": "Columbus Weather Forecast",
            "url": "https://example.com/wx",
            "snippet": "Columbus, Ohio forecast. Today: high 36 F, low 22 F, 10% chance of precipitation."}]
PAGES["https://example.com/wx"] = WX_PAGE


def fake_searcher(query):
    return GOLD_HITS if "gold" in query.lower() else WX_HITS


def fake_fetch(url, timeout=12):
    return PAGES.get(url)


r = web_answer.price_answer("What is the price of gold today?",
                            searcher=fake_searcher, fetch=fake_fetch)
check("a price question is answered from the page",
      "2,648.10" in r, r)
check("the price answer is quiet: no label, no address",
      "not your records" not in r and "example.com" not in r, r)
check("the page behind the figure is remembered",
      grounding.last_source() is not None, grounding.last_source())
check("the price answer never passes through the model",
      "indisposed" not in r, r)

r = web_answer.weather_answer("What is the weather in Columbus tomorrow?",
                              searcher=fake_searcher, fetch=fake_fetch)
check("a weather question is answered from the page",
      ("36" in r or "22" in r), r)
check("the weather answer is quiet: no label, no address",
      "not your records" not in r and "example.com" not in r, r)

# --- what counts as a weather or price question -------------------------------

check("the weather question is a weather question",
      web_answer.is_weather("What is the weather in Columbus tomorrow?"), "")
check("the forecast question is a weather question",
      web_answer.is_weather("what is the forecast for tonight"), "")
check("the temperature question is a weather question",
      web_answer.is_weather("is it cold outside today"), "")
check("the fridge question is not a weather question",
      not web_answer.is_weather("what is the temperature of my fridge"), "")
check("the gold question is a price question",
      web_answer.is_price("What is the price of gold today?"), "")
check("the spot price question is a price question",
      web_answer.is_price("what is the spot price of silver"), "")
check("the worth question is a price question",
      web_answer.is_price("how much is bitcoin worth"), "")
check("a question about him is never a price question",
      not web_answer.is_price("what is my net worth"), "")
check("a words question is neither",
      not web_answer.is_weather("what does rhodiola rosea do")
      and not web_answer.is_price("what does rhodiola rosea do"), "")

# --- the refusal paths ---------------------------------------------------------

r = web_answer.price_answer("What is the price of gold today?",
                            searcher=fake_searcher, fetch=lambda u, timeout=12: None)
check("a page that will not fetch still answers from the snippet",
      "2,648.10" in r, r)

r = web_answer.price_answer("What is the price of gold today?",
                            searcher=lambda q: [], fetch=fake_fetch)
check("no results is a plain refusal",
      "no price to give" in r.lower(), r)

r = web_answer.price_answer(
    "What is the price of gold today?",
    searcher=lambda q: [{"title": "Gold notes", "url": "https://example.com/no",
                         "snippet": "Gold has been valued for centuries."}],
    fetch=lambda u, timeout=12: None)
check("no figure on any page is a refusal, never a guess",
      "will not" in r, r)

r = web_answer.weather_answer("What is the weather?", searcher=fake_searcher)
check("no place named asks which place",
      "which place" in r.lower(), r)

# --- the router ----------------------------------------------------------------

handled, r = web_answer.web_answer("What is the weather in Columbus tomorrow?",
                                   searcher=fake_searcher, fetch=fake_fetch)
check("the router hands weather to the weather path",
      handled and "36" in r, r)
handled, r = web_answer.web_answer("What is the price of gold today?",
                                   searcher=fake_searcher, fetch=fake_fetch)
check("the router hands prices to the price path",
      handled and "2,648.10" in r, r)
handled, r = web_answer.web_answer("What does rhodiola rosea do?",
                                   searcher=fake_searcher, fetch=fake_fetch)
check("the router hands a plain question onward, untouched",
      not handled and r == "", (handled, r))

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
