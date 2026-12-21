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

# ---- the model reads, Python checks ---------------------------------------
# A realistic reply from the 3B at 500 tokens, plus two items it made up and a
# dose it moved. Only what the sentence supports survives.
said = ("two cups of 16 bean soup, one chicken thigh, two pieces of Trader Joe "
        "sourdough bread with half a tablespoon of butter, and B12 1000 mcg")
reply = ('{"items":['
         '{"kind":"food","text":"two cups of 16 bean soup","dose":""},'
         '{"kind":"food","text":"one chicken thigh","dose":""},'
         '{"kind":"food","text":"two pieces of Trader Joe sourdough bread","dose":""},'
         '{"kind":"food","text":"half a tablespoon of butter","dose":""},'
         '{"kind":"supplement","text":"B12","dose":"1000 mcg"},'
         '{"kind":"food","text":"a side of fries","dose":""},'
         '{"kind":"supplement","text":"magnesium","dose":"400 mg"}]}')
kept = capture.parse_items(reply, said)
check("the model files the foods it was given", len(kept) == 5, kept)
check("an invented food is dropped", not any("fries" in b for _, b in kept), kept)
check("an invented supplement is dropped", not any("magnesium" in b for _, b in kept), kept)
check("a dose is attached to its own item",
      ("supplement", "B12 1000 mcg") in kept, kept)

for broken in ("", "I filed eight foods.", '{"items":[{"kind":"food","text":"two eg'):
    check("a malformed reply yields nothing: %r" % broken[:24],
          capture.parse_items(broken, said) == [], capture.parse_items(broken, said))

check("a dose absent from the sentence is dropped, not invented",
      capture.parse_items('{"items":[{"kind":"supplement","text":"B12","dose":"5000 mcg"}]}',
                          said) == [("supplement", "B12")])

# The gate decides whether the model is worth calling, and stays generous.
for said, want in (("I had kefir and a bowl of lentils.", True),
                   ("Walked to the corner.", True),
                   ("What is the capital of France?", False),
                   ("The tunnel is down again.", False),
                   ("She had eggs for breakfast.", False)):
    check("gate %s: %r" % ("opens" if want else "stays shut", said[:34]),
          capture.might_be_record(said) is want, capture.might_be_record(said))

# ---- the morning of 2026-12-11, which the model filed two ways wrong -------
morning = ("Good morning, Crichton. Today is a fasting day, but I woke up with a "
           "heart rate of 62 beats per minute, and weight was 239 pounds even.")
filed = capture.parse_items(
    '{"items":[{"kind":"symptom","text":"heart rate of 62 beats per minute","dose":""},'
    '{"kind":"weight","text":"239 pounds","dose":""}]}', morning)
check("a heart rate is filed as heart, not as a symptom",
      ("heart", "heart rate of 62 beats per minute") in filed, filed)
check("a weight keeps the word weight, or it cannot be asked for later",
      ("weight", "weight 239 pounds") in filed, filed)
check("a bare pulse keeps its noun",
      capture.parse_items('{"items":[{"kind":"heart","text":"62 bpm","dose":""}]}',
                          "my heart rate was 62 bpm") == [("heart", "heart rate 62 bpm")])

# 19 December: a request to search the internet was stored as a supplement.
check("an explicit look-up is not something to record",
      capture.is_lookup_request("Please search the internet for supplement stacks") is True)
check("a supplement statement is not a look-up",
      capture.is_lookup_request("I took 5 g of creatine this morning") is False)
check("a statement that carries the word search is still a record",
      capture.is_lookup_request("I searched the fridge and had four eggs for breakfast") is False
      and bool(capture.items_for("I searched the fridge and had four eggs for breakfast")))
check("a records query that opens with search is a lookup",
      capture.is_lookup_request("Search my records for the March reading") is True)

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)

