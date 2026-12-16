"""The model's two moves: a lookup, or a question back. Tested with stubs."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from core import tools

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)) if detail and not ok else ""))


def stub_ask(question):
    # The answer written from the records quotes what it was given.
    return "From your records: the invoice in March said balance 18."


def stub_lookup(query):
    if "invoice" in query or "balance" in query:
        return ["2026-03-14: invoice, balance 18 USD", "2026-03-14: meter reading 32"]
    return []


# 1. The model asks for the records, and gets an answer written from them.
text, escalated = tools.escalate("LOOKUP: invoice balance", "what did the invoice say in March",
                                 ask=stub_ask, lookup=stub_lookup)
check("a lookup is executed", escalated and "balance 18" in text, text)

# 2. Asked for records that are not there, it says so rather than inventing.
text, escalated = tools.escalate("LOOKUP: survey 2025", "what did the survey say",
                                 ask=stub_ask, lookup=stub_lookup)
check("an empty lookup is admitted", escalated and "found nothing" in text, text)

# 3. An ambiguous question is put back to him as a question.
text, escalated = tools.escalate("ASK: which invoice, the March or the April one",
                                 "which invoice was that", ask=stub_ask, lookup=stub_lookup)
check("a question back is passed on", escalated and text.endswith("?"), text)
check("the question is short", len(text.split()) <= 10, text)

# 4. A plain answer passes through untouched.
text, escalated = tools.escalate("The capital of France is Paris.", "capital of France",
                                 ask=stub_ask, lookup=stub_lookup)
check("an ordinary answer is not altered",
      text == "The capital of France is Paris." and escalated is False, text)

# 5. A malformed request is not acted on.
text, escalated = tools.escalate("LOOKUP:", "what did the invoice say",
                                 ask=stub_ask, lookup=stub_lookup)
check("an empty lookup is ignored", escalated is False, text)

# 6. The contract is in the prompt, so the model knows the moves exist.
prompt = tools.prompt_with_contract("how is the invoice", rules="Be brief.")
check("the prompt offers both moves",
      "LOOKUP:" in prompt and "ASK:" in prompt and "how is the invoice" in prompt, prompt[:120])
check("the rules are kept in front", prompt.startswith("Be brief."), prompt[:40])

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
