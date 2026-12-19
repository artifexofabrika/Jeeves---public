"""His own utterances, replayed against the routing.

The gate tests functions with clean inputs. This replays what he actually said
to the valet, kept outside the repo at ~/.jeeves/eval/utterances.jsonl because
the words are his. Each line is {"t": the utterance, "expect": one of
"record", "lookup", "advice", "none"}.

If the file is not there the test says so and passes: the gate must not depend
on his data being present on the machine.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from core import capture
from jeeves_web import _wants_advice

UTTERANCES = os.path.join(os.path.expanduser("~"), ".jeeves", "eval", "utterances.jsonl")

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)) if detail and not ok else ""))


def routed(text):
    if capture.is_lookup_request(text):
        return "lookup"
    if capture.items_for(text):
        return "record"
    if _wants_advice(text.lower()):
        return "advice"
    return "none"


if not os.path.exists(UTTERANCES):
    print("no utterances file at %s, skipped" % UTTERANCES)
    sys.exit(0)

rows = []
with open(UTTERANCES, encoding="utf-8") as fh:
    for line in fh:
        line = line.strip()
        if line:
            rows.append(json.loads(line))

for i, row in enumerate(rows, 1):
    got = routed(row["t"])
    check("utterance %d routes to %s" % (i, row["expect"]),
          got == row["expect"], "got %s from %r" % (got, row["t"][:60]))

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
