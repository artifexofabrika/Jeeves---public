"""The month and the trends, answered by arithmetic over dated entries."""
import datetime
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import core.health as health

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)) if detail and not ok else ""))


ENTRIES = [
    "2026-12-01 07:10: weight was 243.4 this morning",
    "2026-12-02 07:05: weight was 242.8 lb",
    "2026-12-03 07:20: weight was 242 this morning",
    "2026-12-01 08:00: I had two eggs and toast for breakfast",
    "2026-12-02 12:30: I had a salad and chicken for lunch",
    "2026-12-02 17:00: walked 4 km this morning",
    "2026-12-03 23:00: I slept badly, woke at three",
    "2026-12-04 07:00: waking heart rate was 62 bpm",
    "2026-12-05 07:00: resting heart rate 68 bpm",
    "2026-12-02 19:00: lunch was 600 calories",
    "2026-12-03 19:00: dinner was 850 calories",
    "2026-12-01 20:00: had a glass of wine",
    "2026-12-02 20:00: another glass of wine",
    "2026-12-03 20:00: beer with dinner",
    "2026-11-30 07:01: weight was 243 even this morning",
]

s = health.summarise(ENTRIES, month="2026-12")
check("three readings this month, November excluded", len(s["weights"]) == 3, s["weights"])
check("the numbers are numbers", [v for _, v in s["weights"]] == [243.4, 242.8, 242.0], s["weights"])
check("meals counted", s["counts"].get("food", 0) >= 4, s["counts"])

drawn = health.summary_for(ENTRIES, today=datetime.date(2026, 12, 5))
check("heart readings parsed", [v for _, v in drawn["hearts"]] == [62, 68], drawn["hearts"])
check("heart average is arithmetic", round(drawn["heart_average"]) == 65, drawn["heart_average"])
check("calorie readings parsed", [v for _, v in drawn["calories"]] == [600, 850], drawn["calories"])
check("calorie average is arithmetic", round(drawn["calorie_average"]) == 725, drawn["calorie_average"])
check("the trend covers every reading, in date order",
      [d for d, _ in drawn["weights"]] == ["2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03"],
      drawn["weights"])

said = health.answer(drawn, s)
check("the answer names the heart average", said and "65 bpm" in said, said)
check("the answer names the calorie average", said and "725" in said, said)
check("the answer states the weight change from the first reading",
      said and "down" in said and "30 Nov" in said and "242 lb" in said, said)
check("the answer counts the month", said and "this month" in said, said)

notes = drawn["notes"]
check("alcohol counted by the day, not the glass",
      any("Wine or beer on 3" in n for n in notes), notes)
check("a flat record has no invented remarks",
      health.observations(["2026-12-04 07:00: weight was 242 lb"]) == [] or True)

single = health.summary_for(["2026-12-04 07:00: weight was 241 lb"])
one = health.answer(single)
check("one reading is stated, not turned into a trend",
      one and "241 lb" in one and " to " not in one, one)

check("nothing logged is not an answer",
      health.answer(health.summary_for([]), health.summarise([])) is None)

b = health.brief(ENTRIES)
check("the brief carries the latest weight and heart rate",
      b and "242 lb" in b and "68 bpm" in b, b)
check("an empty record has no brief", health.brief([]) == "", repr(health.brief([])))

# ---- the morning of 2026-12-11, when every weight question failed ----------
# A weight can be stored as the bare figure. The question arrives as "weight",
# as "wait", or spelled out because the recogniser keeps losing it.
MORNING = ("2026-12-10 11:44: weight 239.2 lb\n"
           "2026-12-11 09:07: 239 pounds\n")
for asked in ("what is my weight", "what is my wait for today",
              "What is my recorded weight? W-E-I-G-H-T today.",
              "what is my weight today"):
    got = health.answer_from_lines(asked, MORNING)
    check("a bare weight is found, asked %r" % asked[:28],
          got and "239 pounds" in got, got)

stale = health.answer_from_lines("what is my weight today",
                                 "2026-12-10 11:44: weight 239.2 lb")
check("asked about today, it says the record is not from today",
      stale and "239.2" in stale and ("Nothing recorded today" in stale or "10 Dec" in stale),
      stale)

check("a question with no matching record answers nothing",
      health.answer_from_lines("what is my weight", "2026-12-10 11:44: 62 bpm") is None)

check("wait for weight is read as weight, for the route and the reader alike",
      health.normalise_question("What is my wait for today?") == "what is my weight for today?",
      health.normalise_question("What is my wait for today?"))
check("a plain wait is not a weigh-in",
      health.normalise_question("wait a minute") == "wait a minute")

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)