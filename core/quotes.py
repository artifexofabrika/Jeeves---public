"""A price that is a number, from a source that returns numbers.

Search snippets are a coin flip for figures: the gold page's snippet stopped at
"The current Gold spot price is a cli...", so the answer became a refusal half the
time. This asks a market data endpoint instead, and the figure comes back as a
field. No key, no account.

Spot gold has no public symbol on this endpoint, so gold is quoted as the COMEX
front month contract, and the label says so rather than pretending otherwise.
"""
import datetime
import json
import re
import urllib.parse
import urllib.request

ENDPOINT = "https://query1.finance.yahoo.com/v8/finance/chart/%s?interval=1d&range=1d"

_ASSETS = (
    # words he uses, symbol, spoken name, venue
    (("gold", "xau"), "GC=F", "gold", "COMEX front month"),
    (("silver",), "SI=F", "silver", "COMEX front month"),
    (("crude", "oil", "wti"), "CL=F", "crude oil", "NYMEX front month"),
    (("bitcoin", "btc"), "BTC-USD", "bitcoin", "crypto"),
    (("ethereum", "eth"), "ETH-USD", "ethereum", "crypto"),
    (("s&p", "s and p", "sp500", "s&p 500"), "^GSPC", "the S&P 500", "index"),
    (("nasdaq",), "^IXIC", "the Nasdaq", "index"),
    (("dow", "dow jones"), "^DJI", "the Dow", "index"),
    (("amazon",), "AMZN", "Amazon", "NasdaqGS"),
    (("apple",), "AAPL", "Apple", "NasdaqGS"),
    (("microsoft",), "MSFT", "Microsoft", "NasdaqGS"),
    (("tesla",), "TSLA", "Tesla", "NasdaqGS"),
    (("nvidia",), "NVDA", "Nvidia", "NasdaqGS"),
    (("alphabet", "google"), "GOOGL", "Alphabet", "NasdaqGS"),
    (("meta", "facebook"), "META", "Meta", "NasdaqGS"),
    (("netflix",), "NFLX", "Netflix", "NasdaqGS"),
    (("intel",), "INTC", "Intel", "NasdaqGS"),
    (("boeing",), "BA", "Boeing", "NYSE"),
)

_PRICE_ASKS = ("price", "cost", "worth", "trading at", "trades at", "going for",
               "sell for", "how much is", "quote", "how is", "doing")

_TICKER = re.compile(r"\b[A-Z]{1,5}\b")
_STOPWORDS = {"I", "A", "THE", "AND", "OR", "IS", "IT", "AT", "TO", "OF", "FOR", "ON",
              "IN", "MY", "ME", "DO", "HOW", "WHAT", "USD", "CEO", "AI"}


def asks_price(text):
    low = (text or "").lower()
    return any(k in low for k in _PRICE_ASKS)


def symbol_for(text):
    """(symbol, spoken name, venue) for something it can quote, or None."""
    low = (text or "").lower()
    for words, symbol, name, venue in _ASSETS:
        if any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in words):
            return symbol, name, venue
    # A ticker he says in capitals, if it is not an ordinary word.
    for token in _TICKER.findall(text or ""):
        if token.upper() not in _STOPWORDS:
            return token.upper(), token.upper(), ""
    return None


def parse(payload):
    """{price, currency, symbol, venue, when} from the chart payload, or None."""
    try:
        result = (json.loads(payload).get("chart", {}).get("result") or [None])[0]
    except (ValueError, AttributeError):
        return None
    if not result:
        return None
    meta = result.get("meta") or {}
    price = meta.get("regularMarketPrice")
    if price is None:
        return None
    when = meta.get("regularMarketTime")
    try:
        stamp = datetime.datetime.fromtimestamp(int(when)).strftime("%d %b %H:%M")
    except (TypeError, ValueError, OSError):
        stamp = ""
    return {"price": float(price), "currency": meta.get("currency") or "USD",
            "symbol": meta.get("symbol") or "", "venue": meta.get("fullExchangeName") or "",
            "when": stamp}


def fetch(symbol, timeout=12):
    request = urllib.request.Request(ENDPOINT % urllib.parse.quote(symbol),
                                     headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return parse(response.read().decode("utf-8", "replace"))


def _money(price, currency):
    sign = "$" if currency == "USD" else ""
    return "%s%s" % (sign, format(price, ",.2f"))


def answer(text):
    """A sentence with a figure, or None to let the search try."""
    if not asks_price(text):
        return None
    found = symbol_for(text)
    if not found:
        return None
    symbol, name, venue = found
    try:
        quote = fetch(symbol)
    except Exception:  # noqa: BLE001 - a failed quote is not an answer
        return None
    if not quote:
        return None
    where = venue or quote["venue"] or quote["symbol"]
    when = (" as of " + quote["when"]) if quote["when"] else ""
    return "From the market, not your records. %s is %s on %s%s." % (
        name[:1].upper() + name[1:], _money(quote["price"], quote["currency"]), where, when)
