"""Claims about him, checked against what the model was given."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from jeeves_web import _unsupported_claims, _wants_advice

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)) if detail and not ok else ""))


CONTEXT = ("2026-03-14: invoice, balance 18 USD. "
           "## 3. LEDGER | 5 Jan | 210 |")

# The fabrication that started this.
check("a result claim with no records is refused",
      _unsupported_claims("The invoice in March showed everything was within normal ranges.", "") != [],
      _unsupported_claims("The invoice in March showed everything was within normal ranges.", ""))
check("a figure with no records is refused",
      _unsupported_claims("Your balance is 18.", "") != [])

# Supported specifics pass.
check("a figure that is in the records passes",
      _unsupported_claims("Your balance was 18 USD on 2026-03-14.", CONTEXT) == [],
      _unsupported_claims("Your balance was 18 USD on 2026-03-14.", CONTEXT))
check("a date that is absent is caught",
      _unsupported_claims("Your balance was 18 in June.", CONTEXT) == ["june"],
      _unsupported_claims("Your balance was 18 in June.", CONTEXT))
check("an invented figure is caught",
      _unsupported_claims("Your balance was 42.", CONTEXT) == ["42"],
      _unsupported_claims("Your balance was 42.", CONTEXT))

# General knowledge is not a claim about him.
check("plain prose with no specifics passes", _unsupported_claims("Paris is the capital of France.", "") == [])
check("a result word with records supplied is not a claim",
      _unsupported_claims("Within range for the meter reading of 32.", "2026-03-14: meter reading 32") == [],
      _unsupported_claims("Within range for the meter reading of 32.", "2026-03-14: meter reading 32"))

# 19 December: a recommendation question is about the world, not his records.
check("a recommendation question is not a records question",
      _wants_advice("i need to find a good nootropic stack for my age of 56 years") is True)
check("a records question is not a recommendation",
      _wants_advice("what is my weight today") is False)
check("a health statement is not a recommendation",
      _wants_advice("my bloodwork was good in march, should i worry?") is False)
check("a greeting is not a recommendation",
      _wants_advice("good morning, how are we doing today?") is False)

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
