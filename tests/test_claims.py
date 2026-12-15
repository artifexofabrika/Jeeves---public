"""Claims about him, checked against what the model was given."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from jeeves_web import _unsupported_claims

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)) if detail and not ok else ""))


CONTEXT = ("2026-03-14: bloodwork, ferritin 18 ng/mL. "
           "## 3. WEIGHT LOG | 5 Nov | 250 |")

# The fabrication that started this.
check("a result claim with no records is refused",
      _unsupported_claims("The bloodwork in March showed everything was within normal ranges.", "") != [],
      _unsupported_claims("The bloodwork in March showed everything was within normal ranges.", ""))
check("a figure with no records is refused",
      _unsupported_claims("Your ferritin is 18.", "") != [])

# Supported specifics pass.
check("a figure that is in the records passes",
      _unsupported_claims("Your ferritin was 18 ng/mL on 2026-03-14.", CONTEXT) == [],
      _unsupported_claims("Your ferritin was 18 ng/mL on 2026-03-14.", CONTEXT))
check("a date that is absent is caught",
      _unsupported_claims("Your ferritin was 18 in June.", CONTEXT) == ["june"],
      _unsupported_claims("Your ferritin was 18 in June.", CONTEXT))
check("an invented figure is caught",
      _unsupported_claims("Your ferritin was 42.", CONTEXT) == ["42"],
      _unsupported_claims("Your ferritin was 42.", CONTEXT))

# General knowledge is not a claim about him.
check("plain prose with no specifics passes", _unsupported_claims("Paris is the capital of France.", "") == [])
check("a result word with records supplied is not a claim",
      _unsupported_claims("Within range for the vitamin D reading of 32.", "2026-03-14: vitamin D 32") == [],
      _unsupported_claims("Within range for the vitamin D reading of 32.", "2026-03-14: vitamin D 32"))

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
