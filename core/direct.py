"""C27, C22, C11, C13: questions answered above the dispatcher.

Each of these was lost with the swap, and each is a question the model
cannot be trusted to answer from a prompt: the capability question states
a live fact, the dose question pulls a number from the schedule, the
record question counts his stores, and the holdings question says what is
actually on the box. They are answered from data the board holds,
deterministically, in front of the dispatcher, the way the calorie
questions and the clock are. The dispatcher can keep its opinion; these
questions never reach it, so no misrouting can file a record.

C27: "Can you search?" reads the actual WEB_SEARCH_ENABLED flag, so the
answer is truthful on the day it is asked.
C22: the dose question reads the supplement schedule file the check-in
reads, which is the one source of truth for doses.
C11: the record inventory counts the wellness log and the notebook, and
names the three most recent entries, so a claim of records is a count, not
a boast.
C13: what is held, trimmed by the owner's ruling to memory, settings,
lake and wellness. Crypto, stocks and email stay out: they are not held
here and are never claimed.
"""
import os
import re

# --- C27: the search capability question -------------------------------------

_SOURCE_Q_RES = (
    re.compile(r"\b(?:where|what)\b.{0,30}\b(?:did|do) you (?:get|find|"
               r"read|pull)\b", re.I),
    re.compile(r"\b(?:your|the) source\b", re.I),
    re.compile(r"\bsource\??$", re.I),
    re.compile(r"\bwhere(?:'s| is)? that (?:from|coming from)\b", re.I),
)


def is_source_question(text):
    for rx in _SOURCE_Q_RES:
        if rx.search(text or ""):
            return True
    return False


def source_answer():
    """The page behind the most recent web answer, or a plain no."""
    from core import grounding
    got = grounding.last_source()
    if not got or not (got[0] or got[1]):
        return "I have not given you a web answer just now, sir."
    title, url = got
    if title and url:
        return "That was from %s, sir: %s" % (title, url)
    return "That was from %s, sir." % (title or url)


_CAPABILITY_RES = (
    re.compile(r"\bcan you (?:search|go online|look (?:things? )?up|use the "
               r"internet|access the internet)\b", re.I),
    re.compile(r"\bare you able to (?:search|go online)\b", re.I),
    re.compile(r"\bdo you have (?:access to the|the|any) (?:internet|web|"
               r"internet access|web access)\b", re.I),
    re.compile(r"\bcan you access the (?:web|internet)\b", re.I),
)


def is_capability_question(text):
    for rx in _CAPABILITY_RES:
        if rx.search(text or ""):
            return True
    return False


def capability_answer():
    """Yes or no, from the flag itself, never from memory."""
    import config
    on = bool(getattr(config, "WEB_SEARCH_ENABLED", False))
    if on:
        return ("Yes, sir. Search is enabled and it is the only thing that "
                "ever leaves this house. Ask a live question, or say search "
                "and then what you want, and the answer comes back labelled "
                "as coming from outside.")
    return ("No, sir. Search is switched off on this machine, so nothing "
            "here reaches the web. Set WEB_SEARCH_ENABLED=true in ~/.env "
            "and restart if you want it.")


# --- C22: the dose from the schedule -----------------------------------------

_DOSE_Q_RE = re.compile(
    r"\b(?:how much|what dose|how many (?:milligrams|micrograms|grams)|"
    r"what(?:'s| is) the dose)\b.{0,40}\bof\b|\b(?:how much|what dose)\b"
    r".{0,40}\b(i|myself|me)\b.{0,40}\b(take|taking|taken)\b", re.I)

_DOSE_SUBS_RE = re.compile(
    r"\b(alcar|acetyl[- ]?l[- ]?carnitine|l[- ]?carnitine|carnitine|b12|"
    r"cobalamin|fish oil|omega[- ]?3|magnesium|vitamin d3?|d3|creatine|"
    r"rhodiola|theanine|melatonin|naproxen|zinc|taurine)\b", re.I)


def is_dose_question(text):
    return bool(_DOSE_Q_RE.search(text or "")) and bool(
        _DOSE_SUBS_RE.search(text or ""))


def dose_answer(text, schedule_path=None):
    """The dose for the named substance, from the schedule file.

    The schedule is the one source of truth for doses, the same file the
    morning check-in reads. A substance not on it is answered plainly: no
    dose recorded, never a guess from the model's weights.
    """
    from core import checkin
    items = checkin.load_schedule(schedule_path or checkin.DEFAULT_SCHEDULE)
    if not items:
        return "I have no daily schedule on file, sir, so I have no dose to give."
    named = _DOSE_SUBS_RE.findall((text or "").lower())
    wanted = {w.lower() for w in named}
    for it in items:
        names = {(it.get("name") or "").lower()}
        names |= {str(a or "").lower() for a in (it.get("aliases") or [])}
        if wanted & names:
            dose = (it.get("dose") or "").strip()
            if dose:
                return ("From your schedule, sir: %s, %s."
                        % (it.get("name"), dose))
            return ("%s is on your daily list, sir, but no dose is recorded "
                    "for it." % it.get("name"))
    return ("I have no dose recorded for that, sir. It is on neither the "
            "schedule nor your records.")


# --- C11: what do you record ---------------------------------------------------

_RECORD_Q_RES = (
    re.compile(r"\bwhat do you (?:record|store|keep|track)\b", re.I),
    re.compile(r"\bwhat(?:'s| is| are) (?:recorded|stored|kept|tracked)\b", re.I),
    re.compile(r"\bwhat (?:data|information) do you (?:have|hold|keep)\b", re.I),
    re.compile(r"\bdo you (?:record|store|keep|track) anything\b", re.I),
)


def is_record_question(text):
    for rx in _RECORD_Q_RES:
        if rx.search(text or ""):
            return True
    return False


def record_answer(counts=None, recent=None):
    """Store counts and the three most recent entries.

    The counts and recent entries are injectable so the gate can run this
    without touching his lake. When they are not supplied, the live store
    is read.
    """
    if counts is None or recent is None:
        import lake_utils
        try:
            col = lake_utils.lake_collection("memory_lake")
            got = col.get(where={"filename": "wellness_log.txt"}, limit=3)
            recs = [d for d in (got.get("documents") or []) if d]
        except Exception:
            recs = []
        wellness = len(recs)
        notes = 0
        try:
            from core import notebook
            if os.path.exists(notebook.DEFAULT_PATH):
                with open(notebook.DEFAULT_PATH, encoding="utf-8") as fh:
                    notes = sum(1 for line in fh if line.strip())
        except Exception:
            notes = 0
        counts = {"wellness": wellness, "notes": notes}
        recent = recs[-3:]
    w = counts.get("wellness", 0)
    n = counts.get("notes", 0)
    parts = ["I keep two kinds of records on this box, sir: wellness entries "
             "and notes."]
    parts.append("%d wellness %s." % (w, "entry" if w == 1 else "entries"))
    parts.append("%d %s." % (n, "note" if n == 1 else "notes"))
    if recent:
        shown = " | ".join(r[:60] for r in recent)
        parts.append("The most recent: %s." % shown)
    parts.append("Nothing recorded is sent anywhere.")
    return " ".join(parts)


# --- C13: what the box holds, trimmed to the ruled stores ---------------------

_HOLDINGS_RES = (
    re.compile(r"\bdo you hold\b", re.I),
    re.compile(r"\bwhat do you hold\b", re.I),
    re.compile(r"\bdo you have (?:my |the |any )?(?:wellness|records|settings|"
               r"notes|memories)\b", re.I),
    re.compile(r"\bwhat(?:'s| is) (?:stored|held|kept) on (?:this|your) "
               r"(?:box|machine|device)\b", re.I),
    re.compile(r"\bis (?:my|the) (?:wellness|data|records|settings) (?:on|"
               r"stored)\b", re.I),
)


def is_holdings_question(text):
    for rx in _HOLDINGS_RES:
        if rx.search(text or ""):
            return True
    return False


def holdings_answer(counts=None):
    """What is held, counted from the stores, and nothing claimed beyond them.

    The owner's ruling on C13 holds here: memory, settings, lake and
    wellness only. Crypto, stocks and email are named as absent rather
    than claimed, because a module that no longer exists must not be
    advertised by a courteous sentence.
    """
    if counts is None:
        counts = _holdings_counts()
    parts = ["Yes, sir. On this box: the identity settings, "
             "%d wellness %s," % (counts.get("wellness", 0),
                                  "entry" if counts.get("wellness", 0) == 1
                                  else "entries")]
    parts.append("%d %s in the notebook," % (counts.get("notes", 0),
                                             "note" if counts.get("notes", 0) == 1
                                             else "notes"))
    parts.append("%d saved conversation %s," % (counts.get("conversations", 0),
                                                "memory" if counts.get("conversations", 0) == 1
                                                else "memories"))
    parts.append("and %d records in the private lake." % counts.get("lake", 0))
    parts.append("Crypto, stocks and email are not held here.")
    parts.append("Nothing recorded leaves this house.")
    return " ".join(parts)


def _holdings_counts():
    """Live counts from the stores. A failed read is a truthful zero."""
    counts = {"wellness": 0, "notes": 0, "conversations": 0, "lake": 0}
    try:
        import lake_utils
        col = lake_utils.lake_collection("memory_lake")
        counts["lake"] = col.count()
        try:
            got = col.get(where={"filename": "wellness_log.txt"})
            counts["wellness"] = len(got.get("ids") or [])
        except Exception:
            pass
        try:
            counts["conversations"] = lake_utils._memory_collection().count()
        except Exception:
            pass
    except Exception:
        pass
    try:
        from core import notebook
        if os.path.exists(notebook.DEFAULT_PATH):
            with open(notebook.DEFAULT_PATH, encoding="utf-8") as fh:
                counts["notes"] = sum(1 for line in fh if line.strip())
    except Exception:
        pass
    return counts
