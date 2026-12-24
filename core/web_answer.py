"""C6 and C25: figures from the web, answered above the dispatcher.

The owner ruled both rows out of the modules they used to live in: no
hardcoded asset table, no dedicated weather path. Both go through the
search path on three conditions (section 5A of the scope of work): fetch
the page, copy the figure exactly as the page states it and cite the page,
and never let the model compose the number. This module decides that a
weather or price question is a search-figure question, hands the query to
the grounding module with its search and page fetch injectable, and never
calls the model at all. The dispatcher can keep its opinion; the answer
does not travel through it, so no misrouting can file a record or spend
the turn on small talk.

The search action itself also travels through grounding now (C5), so a
plain question the model may summarise still gets checked, and any figure
it might produce is grounded first or refused.
"""
import re

from core import grounding

_WX_WORDS = ("weather", "forecast", "temperature", "temperatures",
             "how hot", "how cold", "chance of rain", "chance of snow",
             "will it rain", "will it snow", "humidity", "raining",
             "snowing")
# These words say weather, but "What is the temperature of my fridge?" is
# not a weather question and neither is "melting point of gold". A question
# about him is never about the sky.
_WX_ONLY_IF_NOT_MINE = ("temperature", "temperatures", "degrees",
                         "how hot", "how cold", "cold", "hot", "snow",
                         "wind")

_PRICE_WORDS = ("price", "cost", "worth", "how much is", "how much are",
                "trading at", "trades at", "going for", "sell for",
                "per ounce", "spot price", "exchange rate", "interest rate")


def _has_any(low, words):
    for w in words:
        if " " in w:
            if w in low:
                return True
        elif re.search(r"\b" + re.escape(w) + r"\b", low):
            return True
    return False


def is_weather(text):
    """A weather question, or not. Never true for a question about him."""
    low = " " + (text or "").lower() + " "
    if re.search(r"\b(?:my|our|mine|ours)\b", low):
        return False
    if _has_any(low, _WX_WORDS):
        return True
    # "is it cold outside" and "how is the weather" carry no listed word.
    if re.search(r"\b(?:is it|does it|will it|how is|what(?:'s| is) the)\b",
                 low) and _has_any(low, _WX_ONLY_IF_NOT_MINE):
        return True
    return False


def is_price(text):
    """A price question, or not. Gold, crypto and indices count."""
    low = " " + (text or "").lower() + " "
    if re.search(r"\b(?:my|our|mine|ours)\b", low):
        return False
    if _has_any(low, _PRICE_WORDS):
        return True
    return False


def weather_answer(text, searcher=None, fetch=None):
    """The forecast copied from a fetched page, or a plain word back.

    No place named means the question is not answered by guessing: the
    reply asks which place. A refusal or an unreachable web is reported
    plainly, never papered over with an invented number.
    """
    query = grounding.search_page_terms(text)
    place = grounding._weather_place(text)
    if not place:
        return ("Which place, sir? Name a town and I will fetch its "
                "forecast.")
    if searcher is None:
        import web_search

        def searcher(q):
            return web_search.search(q, max_results=3, daily_limit=30)
    try:
        results = searcher(query) or []
    except Exception:
        results = []
    if not results:
        return "I could not reach the web, sir, so I have no forecast to give."
    # The government page first. The commercial pages are built of menus
    # and answer nothing, and fetching three of them is where the wait
    # came from: the National Weather Service states the forecast in plain
    # sentences, so it is tried before anything else and one fetch usually
    # ends the question.
    results = _gov_first(results)
    # The page whose text answers the day he asked about. The NWS point
    # forecast states every day in one page, so the hunt is scoped to the
    # paragraph for today, tonight or tomorrow before a figure is chosen.
    # A page that yields no unit-bearing answer is passed over: a nav bar
    # with a temperature in it is not a forecast.
    for hit in list(results)[:3]:
        url = str(hit.get("url") or "")
        page = grounding.fetch_page(url, fetch=fetch) if url.startswith("http") else None
        if not page:
            continue
        window = _forecast_window(page, text)
        scoped = [dict(hit, snippet=window[:500])]
        grounded = grounding.grounded_reply(query, scoped, fetch=lambda u, timeout=12: window)
        if grounded and grounded[0] == "answer" and _states_forecast(grounded[1]):
            return grounded[1]
    # Nothing unit-bearing yet, so a second query asks for the government
    # page by name. One extra search, only when the first pass failed.
    try:
        more = searcher("%s site:forecast.weather.gov" % place) or []
        known = {str(h.get("url") or "") for h in results}
        for h in more:
            if str(h.get("url") or "") not in known:
                results.append(h)
    except Exception:
        pass
    for hit in list(results)[:5]:
        url = str(hit.get("url") or "")
        if "weather.gov" not in url:
            continue
        page = grounding.fetch_page(url, fetch=fetch) if url.startswith("http") else None
        if not page:
            continue
        window = _forecast_window(page, text)
        scoped = [dict(hit, snippet=window[:500])]
        grounded = grounding.grounded_reply(query, scoped, fetch=lambda u, timeout=12: window)
        if grounded and grounded[0] == "answer" and _states_forecast(grounded[1]):
            return grounded[1]
    grounded = grounding.grounded_reply(query, results, fetch=fetch)
    if not grounded:
        # The page did not state a figure at all. Say so plainly rather
        # than let anything compose one.
        return grounding.NO_FIGURE
    if grounded[0] == "answer" and not _states_forecast(grounded[1]):
        return grounding.NO_SENTENCE
    return grounded[1]


def _gov_first(hits):
    """Government forecast pages before commercial menu pages."""
    gov = [h for h in hits if "weather.gov" in str(h.get("url") or "")]
    rest = [h for h in hits if "weather.gov" not in str(h.get("url") or "")]
    return gov + rest


def _states_forecast(reply):
    """A forecast answer names its unit, so it is not a nav fragment."""
    low = (reply or "").lower()
    return any(u in low for u in ("°f", "°c", "degrees", "percent",
                                  "chance of", "high near", "low around"))


def price_answer(text, searcher=None, fetch=None):
    """The market figure copied from a fetched page and cited, or refusal."""
    query = grounding.search_page_terms(text)
    if not query:
        query = " ".join((text or "").split())
    if searcher is None:
        import web_search

        def searcher(q):
            return web_search.search(q, max_results=3, daily_limit=30)
    try:
        results = searcher(query) or []
    except Exception:
        results = []
    if not results:
        return "I could not reach the web, sir, so I have no price to give."
    grounded = grounding.grounded_reply(query, results, fetch=fetch)
    if not grounded:
        return grounding.NO_FIGURE
    return grounded[1]


_HOLIDAYS = {
    "dec 25": "christmas", "december 25": "christmas", "dec 24": "christmas eve",
    "december 24": "christmas eve", "dec 31": "new year", "december 31": "new year",
    "jan 1": "new year", "january 1": "new year",
}


def _tomorrow_words():
    import datetime
    d = datetime.date.today() + datetime.timedelta(days=1)
    words = [d.strftime("%A").lower()]
    key = d.strftime("%b %d").lower()
    if key in _HOLIDAYS:
        words.append(_HOLIDAYS[key])
    return words


def _forecast_window(text, when):
    """The page's own sentences for today, tonight or tomorrow.

    The NWS Detailed Forecast runs one paragraph per period, headed by the
    period name: "This Afternoon ... Tonight ... Christmas Day ...". The
    window is the text from the matching period to the next one, so the
    figure quoted is the day he asked about and not one nine days out.
    Tomorrow is matched by its weekday name or its holiday name, because
    the service writes "Christmas Day" rather than "Tomorrow".
    """
    low = (text or "")
    # The detailed paragraphs, when the page has them; the summary table
    # above states the same figures more tersely.
    at = low.lower().find("detailed forecast")
    if at >= 0:
        low = low[at:]
    spans = [(m.start(), m.group(0)) for m in re.finditer(
        r"\b(?:This Afternoon|Tonight|Today|Tomorrow|[A-Z][a-z]+day(?: Night)?"
        r"|(?:Christmas|New Year(?:'s)?)(?: Day| Eve| Night)?)\b", low)]
    if not spans:
        return low
    low_when = (when or "").lower()
    wanted = _period_names(low_when)
    if "tomorrow" in low_when:
        wanted = wanted + tuple(_tomorrow_words())
    for i, (at, head) in enumerate(spans):
        if any(w == head.lower() or w in head.lower() for w in wanted
               if w not in ("today", "this afternoon", "morning")) \
                or (head.lower() in wanted):
            end = spans[i + 1][0] if i + 1 < len(spans) else len(low)
            return low[at:end]
    for i, (at, head) in enumerate(spans):
        if head.lower() in wanted:
            end = spans[i + 1][0] if i + 1 < len(spans) else len(low)
            return low[at:end]
    # No head names the day. The periods run in order, so today is the
    # first block and tomorrow the second; tonight is whichever block
    # says Tonight.
    if "tonight" in low_when:
        for i, (at, head) in enumerate(spans):
            if "tonight" in head.lower():
                end = spans[i + 1][0] if i + 1 < len(spans) else len(low)
                return low[at:end]
    idx = 1 if ("tomorrow" in low_when and len(spans) > 1) else 0
    at = spans[idx][0]
    end = spans[idx + 1][0] if idx + 1 < len(spans) else len(low)
    return low[at:end]


def _period_names(when):
    low = (when or "").lower()
    if "tomorrow" in low:
        return ("tomorrow",)
    if "tonight" in low:
        return ("tonight", "evening", "night")
    return ("today", "this afternoon", "morning")


def web_answer(text, searcher=None, fetch=None):
    """(handled, reply) for a weather or price question above the
    dispatcher. (False, "") when the text is neither, and the caller goes
    on to the dispatcher as before."""
    low = " " + (text or "").lower() + " "
    if is_weather(text):
        return True, weather_answer(text, searcher=searcher, fetch=fetch)
    if is_price(text):
        return True, price_answer(text, searcher=searcher, fetch=fetch)
    return False, ""
