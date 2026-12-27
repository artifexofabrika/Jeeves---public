"""C13: what the box holds is answered from the stores, never advertised.

The owner's ruling trims C13 to memory, settings, lake and wellness.
Crypto, stocks and email are not held here, so the answer must not claim
them; a courteous sentence advertising a module that no longer exists is
the same lie as an invented figure. Counts are injected so nothing in
this test touches his lake.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from core import direct

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)[:200]) if detail and not ok else ""))


# --- the question is recognised ----------------------------------------------

check("do you hold is a holdings question",
      direct.is_holdings_question("Do you hold wellness records and settings on this box?"))
check("what is stored on the box is a holdings question",
      direct.is_holdings_question("What is stored on your box?"))
check("an unrelated sentence is not a holdings question",
      not direct.is_holdings_question("What is the weather in Columbus tomorrow?"))


# --- the answer: ruled stores named, ruled-out stores refused -----------------

ANS = direct.holdings_answer(counts={"wellness": 412, "notes": 3,
                                     "conversations": 17, "lake": 433})
check("the answer names the ruled stores",
      all(w in ANS.lower() for w in ("settings", "wellness", "notebook",
                                     "conversation", "lake")), ANS)
check("crypto, stocks and email are named as absent",
      "crypto, stocks and email are not held here" in ANS.lower(), ANS)
check("the answer never claims the ruled-out stores",
      not any(w in ANS.lower() for w in
              ("holds crypto", "keeps stocks", "your email", "email held",
               "stock portfolio", "crypto records", "email records")), ANS)
check("the counts are the injected ones",
      "412 wellness entries" in ANS and "3 notes" in ANS
      and "433 records in the private lake" in ANS, ANS)
check("nothing recorded leaves this house", "leaves this house" in ANS, ANS)


# --- singular forms -----------------------------------------------------------

ONE = direct.holdings_answer(counts={"wellness": 1, "notes": 1,
                                     "conversations": 1, "lake": 1})
check("one entry, one note, one memory, one record",
      "1 wellness entry" in ONE and "1 note" in ONE
      and "1 saved conversation memory" in ONE
      and "1 records in the private lake" in ONE, ONE)


# --- the live counter reports zeros, not errors, without a lake ---------------

live = direct._holdings_counts()
check("the live counter returns all four keys",
      set(live.keys()) == {"wellness", "notes", "conversations", "lake"}, live)


# --- C11 regression: the record question still answers -----------------------

check("the record question is still recognised",
      direct.is_record_question("What do you record about me?"))
REC = direct.record_answer(counts={"wellness": 2, "notes": 0}, recent=[])
check("the record answer still counts and refuses to boast",
      "2 wellness entries" in REC and "0 notes" in REC, REC)

failed = results.count(False)
print()
print("%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
