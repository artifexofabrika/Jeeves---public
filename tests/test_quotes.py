"""Market quotes: symbol mapping, parsing, and one sentence with a figure."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from core import quotes

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)) if detail and not ok else ""))


check("gold maps to the COMEX contract",
      quotes.symbol_for("what is the spot price of gold")[0] == "GC=F",
      quotes.symbol_for("what is the spot price of gold"))
check("amazon maps to AMZN", quotes.symbol_for("what is amazon trading at")[0] == "AMZN")
check("bitcoin maps to BTC-USD", quotes.symbol_for("how much is bitcoin")[0] == "BTC-USD")
check("a capitalised ticker is used as one",
      quotes.symbol_for("what is NVDA doing")[0] == "NVDA")
check("an ordinary capital is not a ticker",
      quotes.symbol_for("what is the price of gold")[0] == "GC=F")
check("no asset, no quote", quotes.symbol_for("what is the weather in Columbus") is None)
check("a statement is not a price question", not quotes.asks_price("my weight today was 242"))

SAMPLE = json.dumps({"chart": {"result": [{"meta": {
    "currency": "USD", "symbol": "AMZN", "fullExchangeName": "NasdaqGS",
    "regularMarketPrice": 255.26, "regularMarketTime": 1765298940}}]}})
parsed = quotes.parse(SAMPLE)
check("the price is a number", parsed and parsed["price"] == 255.26, parsed)
check("the venue is kept", parsed and parsed["venue"] == "NasdaqGS", parsed)
check("the currency is kept", parsed and parsed["currency"] == "USD", parsed)
check("a broken payload is None", quotes.parse("not json") is None)
check("an empty result is None", quotes.parse(json.dumps({"chart": {"result": None}})) is None)

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
