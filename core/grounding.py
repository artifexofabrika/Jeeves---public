"""C5: grounding for search answers. Fetch the page, copy the figure,
never let the model compose a number, and keep the citation quiet.

The first rebuild's search action handed three snippets to the model and
trusted it to quote a figure. A 3B model with that licence produced
"429.40 USD/oz" for gold on 2026-12-04, a figure that appeared nowhere, and
on another evening it invented a gold price while summarising a weather
page. The scope of work now rules (section 5A): the page is fetched, the
figure is copied exactly as the page states it, and if the page cannot be
fetched or the figure is not on it, the answer says so plainly.

The owner's ruling from the 2026-12-24 phone test: he knows he asked the
web, so no label prefixes the answer and no address is read aloud. The
page behind the figure is still remembered (LAST_SOURCE) and named only
when he asks for it. Honesty kept, chatter dropped. Nothing here calls the
model. Weather (C25) and market prices (C6) travel through here too, on
the same three conditions, so no hardcoded asset table and no weather
module come back.
"""
import re

import requests

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36"}
# The owner's ruling from the 2026-12-24 phone test: he knows he asked the
# web, so no label prefixes the answer and no address is read aloud. The
# figure is still copied exactly and the page is still remembered; the
# citation is spoken only when he asks for it.
NO_FIGURE = ("I could not fetch a page with that figure, sir, and I will "
             "not guess at one.")
NO_SENTENCE = ("The pages I found do not state it plainly enough for me to "
               "repeat, sir.")
LAST_SOURCE = None

_MONEY = r"\$\s?\d{1,6}(?:,\d{3})*(?:\.\d+)?"
_MONEY_PRE = r"\b(?:USD|EUR|GBP|CAD|AUD)\s?\d{1,6}(?:,\d{3})*(?:\.\d+)?\b"
_MONEY_SUF = r"\b\d{1,6}(?:,\d{3})*(?:\.\d+)?\s?(?:USD|EUR|GBP)\b"
_PCT = r"\d{1,3}(?:\.\d+)?\s?(?:%|percent\b|per cent\b)"
_DEG = (r"(-?\d{1,3}(?:\.\d+)?\s*°\s*[CFcf]?\b"
        r"|-?\d{1,3}(?:\.\d+)?\s*°\b"
        r"|-?\d{1,3}(?:\.\d+)?\s*degrees?\b)")
_DEG_WORD = (r"(?:high|low|temperature|temp|max|min|colder|warmer)[a-z]*"
             r"(?:\s+(?:near|around|about|of|reaching|to))?"
             r"\s+(-?\d{1,3}(?:\.\d+)?\s*(?:°\s*)?[CFcf])\b")
_NUM = r"\b\d[\d,]*(?:\.\d+)?\b"

# Word degrees with no symbol: the NWS writes "a high near 34" with no °.
# Only a temperature word leads it, so a bare 34 elsewhere is not hunted.
_DEG_NUM = (r"\b(?:high|low|temps?|temperature|wind chill|dewpoint|gusts?)\b"
            r"[a-z ,]{0,30}?(?:near|around|about|of|as high as|to)?\s*"
            r"(-?\d{1,3}(?:\.\d+)?)\b")
# words match whole words only, so "gold" never fires inside "golden" and
# "rain" never inside "brain". Possessives turn every hint off: his own
# numbers live in his records, and a question like "what is my temperature"
# must not be sent figure-hunting on the web.
_HINTS = (
    ("$", ("price", "cost", "worth", "trading at", "trades at",
           "going for", "sell for", "per ounce", "exchange rate",
           "interest rate", "stock price", "share price", "gold", "silver",
           "bitcoin", "ethereum", "btc", "eth", "nasdaq", "dow")),
    ("%", ("chance of rain", "chance of snow", "precipitation", "humidity",
           "percent chance", "probability of")),
    ("°", ("weather", "forecast", "temperature", "temperatures", "degrees",
           "how hot", "how cold")),
)


def _has(low, word):
    if " " in word:
        return word in low
    return re.search(r"\b" + re.escape(word) + r"\b", low) is not None


def figure_hint(query):
    """The figure marks a query asks for: "$", "%" and "°", or () for none."""
    low = " " + (query or "").lower() + " "
    if re.search(r"\b(?:my|our|mine|ours)\b", low):
        return ()
    out = set()
    for mark, words in _HINTS:
        if any(_has(low, w) for w in words):
            out.add(mark)
    return tuple(sorted(out))


def fetch_page(url, timeout=8, fetch=None):
    """The page as text, or None. HTML tags and scripts are stripped so the
    figure hunt runs over words, and JSON bodies pass through untouched."""
    if fetch is None:
        def fetch(u, timeout=timeout):
            r = requests.get(u, headers=UA, timeout=timeout,
                             allow_redirects=True)
            if r.ok and r.text:
                return r.text
            return None
    try:
        raw = fetch(url, timeout)
    except Exception:
        return None
    if not raw:
        return None
    text = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", raw)
    text = re.sub(r"(?is)<!--.*?-->", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = (text.replace("&nbsp;", " ").replace("&amp;", "&")
            .replace("&#39;", "'").replace("&quot;", '"')
            .replace("&lt;", "<").replace("&gt;", ">")
            .replace("&deg;", "\u00b0").replace("&deg", "\u00b0")
            .replace("&plusmn;", "\u00b1").replace("&times;", "x")
            # Em and en dashes do not belong in anything he reads; a
            # comma does their job in a quoted sentence.
            .replace("&mdash;", ", ").replace("&ndash;", " ")
            .replace("\u2014", ", ").replace("\u2013", " "))
    text = re.sub(r"\s+", " ", text).strip()
    return text or None


def _regexes_for(hint):
    """The figure patterns a hint hunts for.

    A price is only ever matched formatted, with a sign or a currency code:
    a bare number on a page is as likely a karat, a countdown or a chart
    title ("24 Hour Spot Chart") as a price, and on 2026-12-24 that exact
    title beat the real figure in the scoring. Pages state prices as
    $2,648.10 or 3,631.30 USD, so that is what is accepted. Weather needs
    the wider net: the NWS writes "a high near 34" with no symbol at all.
    """
    regs = []
    if "$" in hint:
        regs += [_MONEY, _MONEY_PRE, _MONEY_SUF]
    if "%" in hint:
        regs.append(_PCT)
    if "°" in hint:
        regs += [_DEG_WORD, _DEG, _DEG_NUM]
    return regs


def _norm_digits(text):
    return re.sub(r"\D", "", text or "")


def _is_year(figure):
    return re.fullmatch(r"(?:19|20)\d{2}", (figure or "").strip()) is not None


def _figures_on(text, query, hint):
    """(figure, position) for every figure the text states, in order.

    A number he said himself is not the answer, and neither is a year when
    he asked for a price: "gold price 2026" must not come back as 2026. A
    latitude or longitude is a location, not a temperature, so a figure
    with a compass letter beside it is skipped.
    """
    if not text:
        return []
    his = _norm_digits(query or "")
    out = []
    seen = set()
    for pattern in _regexes_for(hint):
        for m in re.finditer(pattern, text):
            figure = (m.group(1) if m.lastindex else m.group(0)).strip()
            if not figure or m.start() in seen:
                continue
            seen.add(m.start())
            after = text[m.end():m.end() + 2]
            if re.match(r"\s?[NSns]\b", after):
                continue  # a latitude or longitude, not a reading
            digits = _norm_digits(figure)
            if his and digits and digits in his:
                continue
            if "$" in hint and _is_year(figure):
                continue
            out.append((figure, m.start()))
    return out


def _score(figure, hit, at, hint):
    """Which figure the page is actually about.

    The headline figure sits near the top, appears in the snippet the
    provider chose, and often in the title too; a number buried mid-page
    that no snippet echoes is usually not the answer.
    """
    s = 0
    if any(mark in figure for mark in hint):
        s += 3
    snippet = str(hit.get("snippet") or "")
    if figure.lower() in snippet.lower():
        s += 2
    elif _norm_digits(figure) and _norm_digits(figure) in _norm_digits(snippet):
        s += 1
    if figure.lower() in str(hit.get("title") or "").lower():
        s += 2
    if at < 400:
        s += 1
    return s


def _occurrences(text, figure):
    """How many times the text states this figure. A figure a page states
    five times is the page's subject; one stated once is trivia."""
    if not text or not figure:
        return 0
    pat = re.escape(figure).replace(r"\ ", r"\s+")
    return len(re.findall(pat, text))


# A sentence that names its currency and its unit is the page stating a
# live quote. A sentence carrying a date prefix or a news verb is a
# headline about yesterday's move. On 2026-12-24 the headlines ("Gold
# price at $3,582/oz after U.S.") repeated four times and the live quote
# ("Gold price USD $3,631.30 / oz") once, so repetition alone picks the
# stale figure and the quote must outrank it.
_LIVE_RE = re.compile(
    r"\b(?:usd|dollars?|euros?|eur|gbp)\b.{0,40}"
    r"(?:/?\s?(?:per\s+)?(?:troy\s+)?(?:ounce|gram|kilo|oz)\b|/\s?oz)",
    re.I)
_NEWS_RE = re.compile(
    r"\b(?:dec|nov|jan|feb|mar|apr|may|jun|jul|aug|sep|oct)\s+\d{1,2}\b"
    r"|\b(?:slips?|reclaims?|dips?|falls below|surprise[ds]?|jobless|"
    r"after u\.s)\b", re.I)


def _sentence_for(text, figure):
    """The page's own sentence containing the figure, or empty.

    A live quote sentence, one with a unit word in it, is preferred over
    a bare fragment of a nav bar or a dated news headline, and the
    sentence is trimmed at the table's middle dot so a row of figures
    does not run on.
    """
    if not text or not figure:
        return ""
    pat = re.escape(figure).replace(r"\ ", r"\s+")
    best_any, best_unit, best_live = "", "", ""
    for part in re.split(r"(?<=[.!?])\s+|\n+", text):
        if re.search(pat, part):
            p = part.strip().replace("**", "")
            p = p.split("\u00b7")[0].strip()
            p = p[:240]
            if best_live == "" and _LIVE_RE.search(p):
                best_live = p
            if best_unit == "" and any(
                    u in p.lower() for u in ("ounce", "oz", "gram", "kilo",
                                             "percent", "per cent",
                                             "degrees", "usd", "dollars",
                                             "chance", "precipitation",
                                             "humidity")):
                if not _NEWS_RE.search(p):
                    best_unit = p
            if best_any == "":
                best_any = p
    return best_live or best_unit or best_any


_TRAIL_RE = re.compile(r"\s+(?=[+-]\$\s?\d)")


def _trim_tail(sentence):
    """Drop the change-and-gram tail after the figure.

    "Gold price USD $3,631.20 / oz +$6.40 ( +0.18% ) $116.75 / gram" says
    more than he asked for and reads badly aloud; the quote up to the
    change clause is the whole answer.
    """
    return _TRAIL_RE.split(sentence.strip())[0]


def _source_parts(hit):
    """(title, url) of the page a figure was copied from.

    The title is trimmed at its first "|" because provider titles run long
    ("Gold Spot Prices | Silver Prices | KITCO") and he asked for the page,
    not the site's whole menu.
    """
    title = " ".join(str(hit.get("title") or "").split())
    title = title.split("|")[0].strip()
    url = str(hit.get("url") or "").strip()
    # A provider redirect is not an address anyone can type or trust.
    if url and not url.startswith("http"):
        url = ""
    return title, url


def remember_source(hit):
    """Record the page behind a web answer, for when he asks for it."""
    global LAST_SOURCE
    LAST_SOURCE = _source_parts(hit)


def last_source():
    """The page behind the most recent web answer, or None."""
    return LAST_SOURCE


def _finish(sentence):
    s = sentence.strip()
    if s and s[-1] not in ".!?":
        s += "."
    return s


def grounded_reply(query, hits, fetch=None):
    """(kind, text) for a figure question.

    "answer": the figure is copied from the fetched page and the page is
    cited. "refusal": nothing repeatable was found, and the text says so
    plainly. None: the query asks for no figure at all, and the caller may
    let the model summarise.
    """
    hint = figure_hint(query)
    if not hint:
        return None
    best = None
    for hit in list(hits or [])[:3]:
        url = str(hit.get("url") or "")
        page = fetch_page(url, fetch=fetch) if url.startswith("http") else None
        if page is None:
            continue
        # All figures the page states, gathered before choosing, so the
        # choice can weigh them against each other. A figure the page
        # states many times is the page's subject; a karat or a chart
        # title is stated once.
        cands = _figures_on(page, query, hint)
        if not cands:
            continue
        counts = {f: _occurrences(page, f) for f, _ in cands}
        best_here = None
        for figure, at in cands:
            score = _score(figure, hit, at, hint) + counts.get(figure, 1)
            # A figure whose best sentence is a live quote outranks one
            # whose only sentences are dated news headlines, whatever the
            # repetition says. On 2026-12-24 the headlines stated $3,582
            # four times and the live quote $3,631.30 once.
            sentence = _sentence_for(page, figure)
            if _LIVE_RE.search(sentence):
                score += 10
            if _NEWS_RE.search(sentence) and not _LIVE_RE.search(sentence):
                score -= 10
            if best_here is None or score > best_here[0]:
                best_here = (score, figure, page, hit)
        if best is None or best_here[0] > best[0]:
            best = best_here
        if best and best[0] >= 6:
            break
    # A figure the snippet carries stands in when no page will fetch: it
    # is still the provider's figure, never the model's.
    if best is None:
        for hit in list(hits or [])[:3]:
            snippet = str(hit.get("snippet") or "")
            for figure, at in _figures_on(snippet, query, hint):
                score = _score(figure, hit, at, hint) + 1
                if best is None or score > best[0]:
                    best = (score, figure, snippet, hit)
    if best is None:
        return ("refusal", NO_FIGURE)
    _, figure, source_text, hit = best
    # Among every place the winning figure appears, the sentence that
    # states it as a fact wins over the table row and the nav fragment.
    # Tables carry their unit in the same cell, so "Gold price per ounce
    # $3,631.30" reads as a statement too.
    sentence = _sentence_for(source_text, figure)
    if not sentence:
        return ("refusal", NO_SENTENCE)
    # The figure is copied, the page is remembered, and the citation waits
    # for him to ask.
    global LAST_SOURCE
    LAST_SOURCE = _source_parts(hit)
    return ("answer", _finish(_trim_tail(sentence)))


_QSTOP = {"what", "whats", "is", "are", "was", "were", "the", "a", "an",
          "today", "tonight", "tomorrow", "now", "right", "please", "sir",
          "tell", "how", "much", "many", "does", "do", "did", "this", "that",
          "there", "for", "and", "like", "going", "be", "will", "it", "in",
          "at", "of", "on", "me", "my", "you", "can", "could", "would",
          "find", "search", "web", "internet", "google", "look", "lookup",
          "up", "current", "spot", "price", "quote", "rate", "worth",
          "value", "per", "ounce", "ounces", "week", "page", "pages",
          "weather", "forecast"}

_WX = {"weather", "forecast", "temperature", "temperatures", "outside"}

_TAIL = ("today", "tonight", "tomorrow", "this", "week", "now", "right",
         "please", "sir", "outside", "like", "going", "be", "again", "will")

# A place is a capitalised phrase after a preposition: "Columbus, Ohio".
_PLACE_AFTER = re.compile(
    r"\b(?:in|for|at|near|around|of)\s+"
    r"([A-Z][\w.'-]*(?:\s+[A-Z][\w.'-]*)*(?:,\s*[A-Za-z]{2,})?)")
_PLACE_TAIL = re.compile(r"\s+(?:today|tonight|tomorrow|right now|now|please|sir)\b.*$", re.I)


def _weather_place(query):
    """The place out of a weather query, or empty.

    Typed questions name the place after a preposition in capitals
    ("weather in Columbus, Ohio"); the dispatcher hands search a trimmed
    lowercase query ("weather columbus tomorrow") where the place is the
    word after weather. Guessing is worse than asking: his own name once
    became a Dutch town and the word No became one in Denmark, so anything
    that is not a name is left out and the caller asks which place.
    """
    said = " ".join((query or "").split())
    if not said:
        return ""
    m = _PLACE_AFTER.search(said)
    if m:
        place = m.group(1)
    else:
        low = said.lower()
        m2 = re.search(r"\b(?:weather|forecast)\s+(.*)$", low)
        if not m2:
            return ""
        words = [w for w in re.findall(r"[a-z0-9.'-]+", m2.group(1))
                 if w not in _TAIL and w not in _WX and w not in _QSTOP]
        if not words:
            return ""
        place = " ".join(words[:2])
    place = _PLACE_TAIL.sub("", place).strip(" ,.")
    if not place or place.lower() in ("weather", "forecast", "today",
                                      "tomorrow", "tonight"):
        return ""
    return place


def search_page_terms(query):
    """A query shaped to reach the page that states the figure.

    The provider's snippet truncated at "The current Gold spot price is a
    cli...", so answers became refusals half the time, which is why a quotes
    module with a hardcoded asset table once existed. This asks for the page
    instead: "gold price page", "Columbus weather forecast". Empty when
    there is nothing better than the query itself.
    """
    low = " " + " ".join((query or "").lower().split()) + " "
    hint = figure_hint(low)
    place = _weather_place(query)
    if place:
        return "%s weather forecast" % place.title()
    if "°" in hint:
        return ""
    words = [w for w in re.findall(r"[a-z0-9&']+", low) if w not in _QSTOP]
    if not words:
        return ""
    if "$" in hint:
        words.append("price")
        words.append("page")
    return " ".join(words[:6])[:60]


# --- the speech side ---------------------------------------------------------

_SAY_MONEY = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)")
_SAY_MONEY_SUF = re.compile(r"\b(\d[\d,]*(?:\.\d+)?)\s*(USD|EUR|GBP)\b")
_SAY_PCT = re.compile(r"(\d+(?:\.\d+)?)\s?%")
_SAY_DEG = re.compile(r"(-?\d+(?:\.\d+)?)\s*°\s*([CFcf])?")
_SAY_DEG_WORD = re.compile(
    r"\b(high|low|temps?|temperature|degrees|near|around|about|colder|warmer)"
    r"(\s+(-?\d+(?:\.\d+)?)\s*([CF])\b)", re.I)
_SAY_LB = re.compile(r"\b(\d+(?:\.\d+)?)\s?(?:lb|lbs)\b", re.I)
_SAY_OH = re.compile(r"\bOH\b")


def spoken_text(text):
    """The reply as the voice should say it.

    Piper reads "$" as nothing useful, "%", "°" and "lb" as letters or not
    at all, and "OH" as the interjection "oh" when it is Ohio. Dollars,
    percent, degrees, pounds and the state are spelled out, because a
    spoken answer that drops its units is a wrong answer.
    """
    t = (text or "").replace("**", "")

    def _dollars(m):
        amount = m.group(1)
        if "." in amount:
            whole, cents = amount.split(".", 1)
            cents = (cents + "0")[:2]
            return "%s dollars and %s cents" % (whole, cents)
        return "%s dollars" % amount

    t = _SAY_MONEY.sub(_dollars, t)
    t = _SAY_MONEY_SUF.sub(
        lambda m: "%s %s" % (m.group(1), {"USD": "US dollars", "EUR": "euros",
                                          "GBP": "pounds"}[m.group(2)]), t)
    t = _SAY_PCT.sub(lambda m: "%s percent" % m.group(1), t)
    t = _SAY_DEG.sub(lambda m: "%s degrees%s" % (
        m.group(1), " " + m.group(2).upper() if m.group(2) else ""), t)
    t = _SAY_DEG_WORD.sub(lambda m: "%s %s degrees %s" % (
        m.group(1), m.group(3), m.group(4)), t)
    t = _SAY_LB.sub(lambda m: "%s pounds" % m.group(1), t)
    t = _SAY_OH.sub("Ohio", t)
    return t

