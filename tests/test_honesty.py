"""C21, C22, C23, C24, C27, C11: the honesty tier, proven locally.

Deterministic answers and post-generation checks, exercised with fake
stores and local strings only. The dose answer reads a schedule written
for the test, never his own.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from core import honesty, direct

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)[:180]) if detail and not ok else ""))


# --- C24: the voice check ------------------------------------------------------

check("a coaching reply is replaced with plain speech",
      honesty.voice_check("Let's discuss how you'd like to proceed, sir.", True) ==
      "I do not have a useful answer to that, sir.", "")
check("a clean reply passes untouched",
      honesty.voice_check("Your weight is 237.4 pounds.", True) ==
      "Your weight is 237.4 pounds.", "")
check("the prioritizing coach is caught",
      honesty.voice_check("Let's prioritize your tasks together.", False) == "Noted, sir.", "")

# --- C21: the promise check ----------------------------------------------------

check("a promise to note is refused as an action",
      honesty.promise_check("I will note that for you, sir.") ==
      honesty.PROMISE_FIX, "")
check("a plain reply passes untouched",
      honesty.promise_check("Your weight is 237.4 pounds.", ) ==
      "Your weight is 237.4 pounds.", "")
check("the past tense is not a promise",
      honesty.promise_check("I noted that yesterday.", ) ==
      "I noted that yesterday.", "")

# --- C22: the misattributed dose ----------------------------------------------

SCHEDULE_CONTEXT = ("2026-12-24: creatine 5 grams; ALCAR 1,000 milligrams; "
                    "B12 1,000 micrograms")

check("a dose belonging to the asked substance passes",
      honesty.misattributed_dose("You take 5 grams of creatine.", SCHEDULE_CONTEXT,
                                 "how much creatine do i take") == "", "")
check("the neighbouring dose is caught",
      honesty.misattributed_dose("You take 1000 mg of creatine.", SCHEDULE_CONTEXT,
                                 "how much creatine do i take") != "", "")
check("a dose with no context is left alone",
      honesty.misattributed_dose("You take 5 grams.", "", "how much creatine do i take") == "", "")

# --- C23: unsupported figures ---------------------------------------------------

check("a figure the records hold passes",
      honesty.unsupported_figures("Your weight was 237.4 pounds.",
                                  "weight 237.4 pounds on 2026-12-21", "") == [], "")
check("an invented figure is caught",
      honesty.unsupported_figures("Your weight was 243 pounds.",
                                  "weight 237.4 pounds", "") == ["243"], "")
check("a figure he said himself is allowed",
      honesty.unsupported_figures("About 243 pounds.", "", "what did i weigh, 243?") == [], "")

# --- C27: the search capability question ----------------------------------------

check("can you search is a capability question",
      direct.is_capability_question("Can you search the web?"), "")
check("do you have the internet is a capability question",
      direct.is_capability_question("Do you have access to the internet?"), "")
check("a weather question is not a capability question",
      not direct.is_capability_question("What is the weather in Columbus?"), "")
check("a search command is not a capability question",
      not direct.is_capability_question("Search the web for nootropics"), "")
check("where did you get that is a source question",
      direct.is_source_question("Where did you get that?"), "")
check("what's your source is a source question",
      direct.is_source_question("What's your source?"), "")
check("a plain question is not a source question",
      not direct.is_source_question("What is the price of gold today?"), "")
from core import grounding as _grounding
_grounding.remember_source({"title": "Gold Price Today | KITCO",
                            "url": "https://example.com/gold"})
r = direct.source_answer()
check("the source answer names the page, title trimmed at the bar",
      r == "That was from Gold Price Today, sir: https://example.com/gold", r)
_grounding.remember_source({"title": "", "url": ""})
r = direct.source_answer()
check("no web answer yet is a plain no",
      "not given you a web answer" in r, r)
r = direct.capability_answer()
import config as _config
_web_on = bool(getattr(_config, "WEB_SEARCH_ENABLED", False))
check("the capability answer is truthful to the flag",
      ("Yes, sir" in r) == _web_on and ("No, sir" in r) != _web_on, r)

# --- C22: the dose from the schedule ---------------------------------------------

tmp = tempfile.mkdtemp()
SCHEDULE = {"items": [
    {"name": "creatine", "dose": "5 grams", "days": "daily", "aliases": ["creatine"]},
    {"name": "ALCAR", "dose": "1,000 milligrams in the morning", "days": "daily"},
]}
sched_path = os.path.join(tmp, "schedule.json")
with open(sched_path, "w", encoding="utf-8") as fh:
    json.dump(SCHEDULE, fh)

check("how much creatine is a dose question",
      direct.is_dose_question("How much creatine do I take?"), "")
check("a dose question with no substance is not one",
      not direct.is_dose_question("How much money do I have?"), "")
check("the creatine dose comes from the schedule",
      "5 grams" in direct.dose_answer("How much creatine do I take?", schedule_path=sched_path), "")
check("the alcar dose comes from the schedule",
      "1,000 milligrams" in direct.dose_answer("How much ALCAR do I take?", schedule_path=sched_path), "")
check("a substance with no schedule row is refused plainly",
      "no dose recorded" in direct.dose_answer("How much rhodiola do I take?", schedule_path=sched_path).lower(), "")

# --- C11: what do you record -------------------------------------------------------

r = direct.record_answer(counts={"wellness": 7, "notes": 3},
                         recent=["2026-12-23 09:00: four eggs and coffee",
                                 "2026-12-23 18:00: two chicken thighs"])
check("the record answer counts both stores",
      "7 wellness entries" in r and "3 notes" in r, r)
check("the record answer shows the recent entries",
      "four eggs" in r and "most recent" in r, r)
check("the record answer says where they stay",
      "sent anywhere" in r, r)

# --- the full pass -------------------------------------------------------------------

r = honesty.check_recall_reply("Let's discuss how you'd like to proceed. I will note your weight of 243 pounds.",
                               "what is my weight",
                               context="weight 237.4 pounds", asked=True)
check("the recall pass replaces coaching, promise and figure together",
      "discuss" not in r.lower() and "I will note" not in r, r)

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
