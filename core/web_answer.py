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
    grounded = grounding.grounded_reply(query, results, fetch=fetch)
    if not grounded:
        # The page did not state a figure at all. Say so plainly rather
        # than let anything compose one.
        return grounding.NO_FIGURE
    return grounded[1]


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
