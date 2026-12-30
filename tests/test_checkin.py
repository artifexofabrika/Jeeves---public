"""The morning check-in: the short greeting, the outstanding list, once a day.

Everything here runs against scratch files, so the gate never touches his real
schedule or his real check-in state.
"""
import datetime
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from core import checkin

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)[:160]) if detail and not ok else ""))


tmp = tempfile.mkdtemp()
sched = os.path.join(tmp, "schedule.json")
with open(sched, "w", encoding="utf-8") as fh:
    json.dump({"items": [
        {"name": "creatine", "dose": "5 grams", "days": "daily", "aliases": ["creatine"]},
        {"name": "ALCAR", "dose": "1,000 mg", "days": "daily",
         "aliases": ["alcar", "acetyl-l-carnitine", "carnitine"]},
        {"name": "vitamin D3", "dose": "5,000 IU", "days": ["mon", "wed", "fri"],
         "aliases": ["d3", "vitamin d"]},
        {"name": "L-theanine", "dose": "once daily", "days": "daily", "aliases": ["theanine"]},
    ]}, fh)

items = checkin.load_schedule(sched)
check("the schedule loads", len(items) == 4, items)

tue = datetime.date(2026, 12, 22)
wed = datetime.date(2026, 12, 23)
tue_names = [i["name"] for i in checkin.due_on(items, tue)]
wed_names = [i["name"] for i in checkin.due_on(items, wed)]
check("D3 is not due on a Tuesday", "vitamin D3" not in tue_names, tue_names)
check("D3 is due on a Wednesday", "vitamin D3" in wed_names, wed_names)

taken = checkin.taken_names(items, ["2026-12-22 08:00: took 5 grams of creatine"])
check("a logged dose counts as taken", "creatine" in taken and "ALCAR" not in taken, taken)
check("creatine does not mark carnitine taken",
      "ALCAR" not in checkin.taken_names(items, ["took creatine"]), None)

m = checkin.missed(items, ["2026-12-22 08:00: creatine 5 grams"], day=tue)
check("missed names what is left",
      "Taken: creatine" in m and "Still to take" in m and "ALCAR" in m, m)
m2 = checkin.missed(items, ["creatine", "alcar", "theanine"], day=tue)
check("all done says so", m2.startswith("You have taken everything"), m2)

state = os.path.join(tmp, "state.json")
nb = os.path.join(tmp, "notebook.jsonl")
with open(nb, "w", encoding="utf-8") as fh:
    fh.write(json.dumps({"t": "2026-12-21 09:00:00", "text": "call the mechanic", "tag": ""}) + "\n")

yn = checkin.yesterday_notes(datetime.date(2026, 12, 22), path=nb)
check("yesterday's notes are still readable by date",
      yn == ["call the mechanic"], yn)

g1 = checkin.greeting_if_first(day=tue, schedule_path=sched, state_path=state)
g2 = checkin.greeting_if_first(day=tue, schedule_path=sched, state_path=state)
check("the greeting fires once a day", bool(g1) and g2 is None, (g1, g2))
check("the greeting is the one short line",
      g1 == "Good morning, sir. Everything is on track. What can I do for you today?", g1)
check("the greeting carries no item names",
      not any(name in g1 for name in
              ("creatine", "ALCAR", "vitamin D3", "L-theanine")), g1)
check("the greeting carries no yesterday's notes", "mechanic" not in g1, g1)
g3 = checkin.greeting_if_first(day=wed, schedule_path=sched, state_path=state)
check("a new day greets again, the same line",
      bool(g3) and g3 == g1, g3)

state2 = os.path.join(tmp, "state2.json")
g4 = checkin.greeting_if_first(day=tue, schedule_path=os.path.join(tmp, "absent.json"),
                               state_path=state2)
check("no schedule means no greeting", g4 is None, g4)
check("no schedule does not consume the day", not os.path.exists(state2), None)

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
