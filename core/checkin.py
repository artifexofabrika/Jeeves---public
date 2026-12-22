"""The morning check-in: the day's supplements, and what is still outstanding.

Two jobs. On the first exchange of the day the valet reads the schedule and
greets him with the list plus yesterday's notes. On "have I missed anything?"
it compares what he has logged today against the schedule and names what is
left.

The schedule is his own health data, so it lives off the repo at
~/.jeeves/schedule.json. The greeting fires once a day, tracked in
~/.jeeves/checkin-state.json. Nothing is reported as taken unless the wellness
log holds a supplement entry for today that names the item.
"""
import datetime
import json
import os
import re

DEFAULT_SCHEDULE = os.path.join(os.path.expanduser("~"), ".jeeves", "schedule.json")
DEFAULT_STATE = os.path.join(os.path.expanduser("~"), ".jeeves", "checkin-state.json")
DEFAULT_NOTEBOOK = os.path.join(os.path.expanduser("~"), ".jeeves", "notebook.jsonl")

WEEKDAY_KEYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def load_schedule(path=DEFAULT_SCHEDULE):
    """The schedule items, or [] when there is no readable schedule file."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return []
    items = data.get("items") if isinstance(data, dict) else data
    return [i for i in (items or []) if isinstance(i, dict) and i.get("name")]


def due_on(items, day):
    """The items that fall on this date. "days" is "daily" or a list of weekdays."""
    key = WEEKDAY_KEYS[day.weekday()]
    out = []
    for it in items:
        days = it.get("days", "daily")
        if days == "daily":
            out.append(it)
            continue
        if isinstance(days, list):
            if key in [str(d).strip().lower()[:3] for d in days]:
                out.append(it)
    return out


def _spoken(item):
    """One item as the voice should say it: name then dose."""
    dose = (item.get("dose") or "").strip()
    return ("%s %s" % (item["name"], dose)).strip()


def _names(item):
    return [item.get("name", "")] + list(item.get("aliases") or [])


def taken_names(items, texts):
    """The items named in today's supplement entries. Whole word, case blind."""
    joined = " ".join(texts or []).lower()
    taken = set()
    for it in items:
        for n in _names(it):
            n = (n or "").strip().lower()
            if n and re.search(r"\b" + re.escape(n) + r"\b", joined):
                taken.add(it["name"])
                break
    return taken


def missed(items, texts, day=None):
    """The answer to "have I missed anything?"."""
    day = day or datetime.date.today()
    due = due_on(items, day)
    if not due:
        return "Nothing is on today's list, sir."
    taken = taken_names(due, texts)
    left = [it for it in due if it["name"] not in taken]
    done = [it for it in due if it["name"] in taken]
    if not left:
        return "You have taken everything on today's list, sir."
    parts = []
    if done:
        parts.append("Taken: %s." % ", ".join(it["name"] for it in done))
    parts.append("Still to take: %s." % "; ".join(_spoken(it) for it in left))
    return " ".join(parts)


def yesterday_notes(day, path=DEFAULT_NOTEBOOK, limit=3):
    """Notes written the day before, oldest first, capped."""
    prev = (day - datetime.timedelta(days=1)).isoformat()
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if str(e.get("t", "")).startswith(prev) and e.get("text"):
                    out.append(e["text"])
    except OSError:
        return []
    return out[-limit:]


def greeting(items, day=None, notes=None):
    """The first words of the day: the list, then yesterday's notes."""
    day = day or datetime.date.today()
    due = due_on(items, day)
    if not due:
        head = "Good morning. Nothing is on today's list, sir."
    else:
        head = "Good morning. Today: %s." % "; ".join(_spoken(it) for it in due)
    if notes:
        head += " Notes from yesterday: %s." % "; ".join(notes)
    return head


def _state(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh) or {}
    except (OSError, ValueError):
        return {}


def greeting_if_first(day=None, schedule_path=DEFAULT_SCHEDULE,
                      state_path=DEFAULT_STATE, notebook_path=DEFAULT_NOTEBOOK):
    """The greeting once per day, or None.

    The state is written only on a real greeting, so a missing schedule does
    not consume the day.
    """
    day = day or datetime.date.today()
    today = day.isoformat()
    if _state(state_path).get("last_greeted") == today:
        return None
    items = load_schedule(schedule_path)
    if not items:
        return None
    text = greeting(items, day=day, notes=yesterday_notes(day, path=notebook_path))
    try:
        d = os.path.dirname(state_path)
        if d:
            os.makedirs(d, exist_ok=True)
        with open(state_path, "w", encoding="utf-8") as fh:
            json.dump({"last_greeted": today}, fh)
    except OSError:
        return None
    return text
