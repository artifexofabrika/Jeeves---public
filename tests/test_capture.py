"""A statement about his body is filed as health, without being asked to."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from core import capture

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)) if detail and not ok else ""))


# Statements, in his words, each with the kind it belongs under.
for said, kind in (
    ("My weight today was 242.", "weight"),
    ("I weighed 243 this morning.", "weight"),
    ("I had two eggs and toast for breakfast.", "food"),
    ("Drank a coffee and a beer last night.", "food"),
    ("Walked 4 km this morning.", "exercise"),
    ("I did 30 minutes on the bike.", "exercise"),
    ("I slept badly, woke at three.", "sleep"),
    ("I feel exhausted and a bit sad today.", "mood"),
    ("My knee is sore after the walk.", "symptom"),
    ("I took my B12 this morning.", "supplement"),
):
    got = capture.classify(said)
    check("statement filed as %s: %r" % (kind, said[:36]),
          got is not None and got[0] == kind, got)

# The figure is kept, so the confirmation can quote it.
got = capture.classify("My weight today was 242.")
check("the weight figure is kept", got and got[1] == "242 lb", got)

# Questions are never captured, and other people are not his record.
for said in ("What is the capital of France?",
             "How much do I weigh?",
             "Am I taking L-carnitine?",
             "She had eggs for breakfast.",
             "The gold price is high."):
    check("not captured: %r" % said[:36], capture.classify(said) is None, capture.classify(said))

# The stored line is dated first, because the extractive answer quotes it.
line = capture.entry_text("My weight today was 242.")
check("the entry line carries an ISO date", bool(__import__("re").match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}: ", line)), line)

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
