"""Dry lines, and the other names of what he asked about."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from core import quips
try:
    from core.chat import _expand_query
except ImportError:  # this tree keeps the chat inside jeeves_web.py
    import importlib.util
    _spec = importlib.util.spec_from_file_location("jw", "jeeves_web.py")
    _jw = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_jw)
    _expand_query = _jw._expand_query

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)) if detail and not ok else ""))


joke = quips.answer("How did the chicken cross the road?")
check("a joke gets a line, not a fact", joke and "punchline" in joke.lower() or "humour" in joke.lower()
      or "joke" in joke.lower(), joke)
check("the same joke gets the same line",
      quips.answer("How did the chicken cross the road?") == joke)
check("a riddle gets the true dry answer",
      quips.answer("which came first the chicken or the egg") ==
      "The egg, sir. The first chicken hatched from one.",
      quips.answer("which came first the chicken or the egg"))
check("no answer is admitted rather than invented",
      "could not say" in (quips.answer("what is the meaning of life") or "") or
      "beyond" in (quips.answer("what is the meaning of life") or ""),
      quips.answer("what is the meaning of life"))
check("a real question is left alone", quips.answer("what is my protein target") is None)

expanded = _expand_query("do you know what my current intake for L-carnitine is")
check("the alias ALCAR is looked for", "ALCAR" in expanded, expanded)
check("b12 finds cobalamin", "cobalamin" in _expand_query("how much b12 do I take"))
check("a question with no alias is unchanged",
      _expand_query("what is the capital of France") == "what is the capital of France")

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
