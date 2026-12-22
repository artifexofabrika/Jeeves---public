"""The dispatcher routes the owner's real utterances to the right action.

Reads ~/.jeeves/eval/dispatcher.jsonl (his words, kept off the repo). Prints
route labels and counts only, never the utterance text, so nothing private
leaks into a pasted gate log.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from core import dispatcher

UTTERANCES = os.path.join(os.path.expanduser("~"), ".jeeves", "eval", "dispatcher.jsonl")

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)) if detail and not ok else ""))


if not os.path.exists(UTTERANCES):
    print("no utterances file at %s, skipped" % UTTERANCES)
    sys.exit(0)

rows = []
with open(UTTERANCES, encoding="utf-8") as fh:
    for line in fh:
        line = line.strip()
        if line:
            rows.append(json.loads(line))

failed = 0
for i, row in enumerate(rows, 1):
    d = dispatcher.dispatch(row["t"])
    got = d["action"]
    want = row["expect"]
    ok = got == want
    check("utterance %d %s" % (i, want), ok,
          "" if ok else "want %s got %s" % (want, got))
    if not ok:
        failed += 1

print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
