"""Recall across the three places he said it, with dates."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import modules.memory.module as memory

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)) if detail and not ok else ""))


ENTRIES = [
    "2026-11-30 07:25: walked about 4 km this morning and my knee was fine",
    "2026-11-30 06:50: slept until 2, up for 90 minutes then back to sleep",
    "2026-12-02 09:00: had two eggs and coffee for breakfast",
]
found = memory._search_wellness(["knee"], ENTRIES)
check("the wellness log answers a knee question", len(found) == 1, found)
check("the date is kept", found and found[0][2] == "2026-11-30", found)
check("the timestamp is not repeated in the body",
      found and not found[0][1].startswith("2026"), found)

text = memory.compose(found)
check("the answer quotes him and dates it",
      text.startswith("You told me on 2026-11-30") and "knee was fine" in text, text)

both = memory._search_wellness(["walked", "sleep", "eggs"], ENTRIES)
reply = memory.compose(both)
check("at most two quotes", reply.count("\u201c") == 2, reply)
check("duplicates are not repeated", reply.count("walked about 4 km") == 1, reply)

# The transcript path, with a file written for the test.
import json
import tempfile
path = tempfile.mktemp(suffix=".jsonl")
with open(path, "w") as f:
    f.write(json.dumps({"t": "2026-11-29T18:15:00", "r": "user", "x": "my knee hurt after the walk"}) + "\n")
    f.write(json.dumps({"t": "2026-11-29T18:15:01", "r": "jeeves", "x": "not his words"}) + "\n")
tr = memory._search_transcript(["knee"], path=path)
check("the transcript is searched, not the replies", len(tr) == 1, tr)
check("the transcript date is kept", tr and tr[0][2] == "2026-11-29", tr)

check("no hits composes to nothing", memory.compose([]) == "")

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
