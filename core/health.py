"""The month and the trends, in arithmetic. No model, no adjectives.

SCOPE asks for "How am I doing this month?" answered from the record, with the
figures he actually logged, and the Health tab is where the same numbers are
drawn. Figures come from the record, so all of this is parsing and adding, and it
refuses rather than guesses when there is nothing there.

A weight is a number with a date, not a sentence: readings are read out of the
dated lines he spoke, so a trend and a chat answer come from the same entries.
"""
import datetime
import re

_LINE = re.compile(r"^(\d{4}-\d{2}-\d{2})(?: \d{2}:\d{2})?:\s*(.+)$")
_WEIGHT = re.compile(r"(?:weight\s+(?:was|is|today)\s*(?:was|is)?\s*|weighed\s+)"
                     r"(\d{2,3}(?:\.\d)?)", re.I)
_WEIGHT_UNIT = re.compile(r"(\d{2,3}(?:\.\d)?)\s*(?:lb|lbs|pounds)\b", re.I)
_HEART = re.compile(r"(?:heart rate|hr|resting|waking|pulse)\D{0,12}(\d{2,3})", re.I)
_CALORIES = re.compile(r"(\d{3,4})\s*(?:calories|calorie|kcal)", re.I)

KIND_WORDS = {
    "food": ("ate", "eating", "breakfast", "lunch", "dinner", "snack", "meal", "coffee",
             "eggs", "chicken", "beef", "pork", "bread", "toast", "salad", "soup", "cheese"),
    "exercise": ("walked", "ran", "bike", "cycled", "swam", "hiked", "lifted", "gym",
                 "workout", "yoga", "km", "miles", "steps"),
    "sleep": ("slept", "sleep", "woke", "nap", "insomnia"),
    "mood": ("mood", "anxious", "sad", "stress", "exhausted", "tired", "angry"),
    "symptom": ("pain", "ache", "headache", "knee", "shoulder", "hip", "sore", "dizzy"),
    "supplement": ("supplement", "vitamin", "b12", "carnitine", "fish oil", "mg", "mcg"),
}

_ALCOHOL = re.compile(r"\b(wine|beer|alcohol|whisk(e)?y|vodka|drinks?)\b", re.I)


def parse_entry(text):
    """(date, body, kind, weight_lb or None) for one stored line."""
    m = _LINE.match((text or "").strip())
    if not m:
        return None
    date, body = m.group(1), m.group(2)
    kind = None
    low = body.lower()
    for name, words in KIND_WORDS.items():
        if any(w in low for w in words):
            kind = name
            break
    lb = None
    w = _WEIGHT.search(body) or _WEIGHT_UNIT.search(body)
    if w:
        try:
            lb = float(w.group(1))
        except ValueError:
            lb = None
    return date, body, kind, lb


def _label(iso):
    try:
        return datetime.date.fromisoformat(iso).strftime("%d %b").lstrip("0")
    except ValueError:
        return iso


def _points(entries, extractor):
    """(iso, value) pairs in date order, empty values dropped."""
    out = []
    for line in entries or []:
        parsed = parse_entry(line)
        if not parsed:
            continue
        date, body = parsed[0], parsed[1]
        value = extractor(body, parsed)
        if value is not None:
            out.append((date, value))
    out.sort(key=lambda p: p[0])
    # One reading per day: the same weigh-in said twice is one weigh-in.
    deduped = {}
    for iso, value in out:
        deduped[iso] = value
    return sorted(deduped.items())


def _weight_of(body, parsed):
    kind, lb = parsed[2], parsed[3]
    if lb is None:
        return None
    if kind is None or "weight" in body.lower():
        return lb
    return None


def _heart_of(body, parsed):
    # "72 bpm" is unambiguous; the loose pattern can catch the hour in "at 7".
    m = re.search(r"\b(\d{2,3})\s*(?:bpm|beats?\s+(?:a|per)\s+minute)\b", body or "", re.I)
    if not m:
        m = _HEART.search(body)
    if not m:
        return None
    bpm = int(m.group(1))
    return bpm if 30 <= bpm <= 220 else None


def _calories_of(body, parsed):
    m = _CALORIES.search(body)
    if not m:
        return None
    kcal = int(m.group(1))
    return kcal if 50 <= kcal <= 5000 else None


def weight_points(entries):
    return _points(entries, _weight_of)


def heart_points(entries):
    return _points(entries, _heart_of)


def calorie_points(entries):
    return _points(entries, _calories_of)


def labelled(points):
    """(label, value) pairs, for the sparkline, which shows the date."""
    return [(_label(iso), value) for iso, value in points]


def average(points):
    return sum(v for _, v in points) / len(points) if points else None


def summarise(entries, month=None):
    """Everything this month, as numbers. month is YYYY-MM, default this month."""
    if month is None:
        month = datetime.date.today().strftime("%Y-%m")
    weights, counts, days = [], {}, set()
    for line in entries or []:
        parsed = parse_entry(line)
        if not parsed:
            continue
        date, body, kind, lb = parsed
        if not date.startswith(month):
            continue
        days.add(date)
        if kind:
            counts[kind] = counts.get(kind, 0) + 1
        if lb is not None and (kind is None or "weight" in body.lower()):
            weights.append((date, lb))
    weights.sort()
    return {"month": month, "days": sorted(days), "counts": counts, "weights": weights}


def observations(entries, days=14, today=None):
    """Short, checkable remarks. Each one is arithmetic over the entries."""
    notes = []
    today = today or datetime.date.today()
    cutoff = (today - datetime.timedelta(days=days)).isoformat()

    alcohol_days = set()
    for line in entries or []:
        parsed = parse_entry(line)
        if parsed and parsed[0] >= cutoff and _ALCOHOL.search(parsed[1]):
            alcohol_days.add(parsed[0])
    if len(alcohol_days) >= 3:
        notes.append("Wine or beer on %d of the last %d days." % (len(alcohol_days), days))

    weights = weight_points(entries)
    if len(weights) >= 2:
        change = weights[-1][1] - weights[0][1]
        if abs(change) >= 2.0:
            notes.append("Weight %s %.1f lb since %s." % (
                "down" if change < 0 else "up", abs(change), _label(weights[0][0])))

    hearts = heart_points(entries)
    if len(hearts) >= 2:
        change = hearts[-1][1] - hearts[0][1]
        if change >= 5:
            notes.append("Resting heart rate up %d bpm since %s." % (
                change, _label(hearts[0][0])))

    if entries:
        latest = max((parse_entry(e) or ("",))[0] for e in entries if parse_entry(e))
        if latest and latest < (today - datetime.timedelta(days=3)).isoformat():
            notes.append("Nothing logged since %s." % _label(latest))
    return notes


def summary_for(entries, today=None):
    """Everything the Health tab draws, and everything chat can answer."""
    w = weight_points(entries)
    h = heart_points(entries)
    c = calorie_points(entries)
    return {
        "weights": w,
        "hearts": h,
        "calories": c,
        "weight_average": average(w),
        "heart_average": average(h),
        "calorie_average": average(c),
        "weight_change": (w[-1][1] - w[0][1]) if len(w) > 1 else 0.0,
        "notes": observations(entries, today=today),
    }


_BARE_WEIGHT = re.compile(r"^\d{2,3}(?:\.\d)?\s*(?:lb|lbs|pounds|kg)$", re.I)
_SPELLED_WEIGHT = re.compile(r"\bw[\s-]?e[\s-]?i[\s-]?g[\s-]?h[\s-]?t\b", re.I)


def normalise_question(text):
    """Dictation writes "wait" for weight, and spells it out when it is losing it.

    Used by both the reader here and the route's decision about whether this is a
    question about a measurement at all, so the two cannot disagree.
    """
    asked = (text or "").lower()
    asked = _SPELLED_WEIGHT.sub("weight", asked)
    if re.search(r"\bwait\b", asked) and re.search(r"\bmy\b|\brecord\b|\bweigh", asked):
        asked = re.sub(r"\bwait\b", "weight", asked)
    return asked


def answer_from_lines(question, context):
    """A dated line from the records that answers the question, or None.

    Quoted, not paraphrased, so the figure and its date cannot drift.
    """
    asked = normalise_question(question)
    tokens = [w for w in re.findall(r"[a-z]+", asked) if len(w) > 3]
    if not tokens:
        return None
    best = None
    for raw in (context or "").splitlines():
        line = raw.strip(" -*|\t")
        date = re.search(r"\d{4}-\d{2}-\d{2}", line)
        if not date or not re.search(r"\d", line):
            continue
        words = re.findall(r"[a-z]+", line.lower())
        matched = any(t2.startswith(w) or w.startswith(t2) for t2 in tokens for w in words)
        rested = re.sub(r"^\d{4}-\d{2}-\d{2}( \d{2}:\d{2})?:?\s*", "", line).strip()
        if not rested:
            continue
        # A stored weight can be nothing but the figure ("239 pounds"), because
        # the words around it were recorded as the kind instead of in the body.
        if not matched and "weight" in tokens and _BARE_WEIGHT.match(rested):
            matched = True
        if not matched:
            continue
        # Same-day entries need the clock, not just the date.
        key = line[:16] if re.match(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", line) else date.group(0)
        if best is None or key > best[0]:
            best = (key, rested)
    if not best:
        return None
    stamp, rested = best
    today = datetime.date.today().isoformat()
    if "today" in tokens and stamp[:10] != today:
        # Asked about today, and the newest line is not today. Say so rather
        # than quoting yesterday as if it were this morning.
        return ("Nothing recorded today, sir. Your last record, on %s, says: %s"
                % (_label(stamp[:10]), rested))
    return "Your record for %s says: %s" % (stamp, rested)


def brief(entries):
    """One short clause for the greeting: the latest figures, or nothing."""
    parts = []
    w = weight_points(entries)
    if w:
        parts.append("weight %s lb" % _num(w[-1][1]))
    h = heart_points(entries)
    if h:
        parts.append("resting heart rate %d bpm" % int(h[-1][1]))
    c = calorie_points(entries)
    if c:
        parts.append("%d calories on %s" % (int(c[-1][1]), _label(c[-1][0])))
    if not parts:
        return ""
    return "Latest: " + ", ".join(parts) + "."

def answer(summary, month_summary=None, focus=None):
    """One short paragraph of arithmetic, or None when there is nothing.

    focus is "heart", "weight", "calories" or None for all of them. A question
    about the heart rate should not recite the meal count.
    """
    want = (focus,) if focus else ("heart", "weight", "calories", "month")
    parts = []

    if summary:
        hearts = summary.get("hearts") or []
        if "heart" in want and hearts:
            first, last = hearts[0], hearts[-1]
            avg = round(summary["heart_average"])
            if len(hearts) == 1:
                parts.append("resting heart rate %d bpm on %s" % (
                    int(last[1]), _label(last[0])))
            else:
                change = last[1] - first[1]
                if abs(change) < 1:
                    parts.append("resting heart rate steady at about %d bpm across %d readings "
                                 "since %s" % (avg, len(hearts), _label(first[0])))
                else:
                    parts.append("resting heart rate %s %d bpm to %d since %s, average %d bpm over "
                                 "%d readings" % ("down" if change < 0 else "up", int(first[1]),
                                                  int(last[1]), _label(first[0]), avg,
                                                  len(hearts)))

        w = summary.get("weights") or []
        if "weight" in want and w:
            latest = w[-1]
            if len(w) > 1:
                change = latest[1] - w[0][1]
                if abs(change) < 0.05:
                    parts.append("weight unchanged at %s lb since %s, average %s" % (
                        _num(latest[1]), _label(w[0][0]),
                        _num(sum(v for _, v in w) / len(w))))
                else:
                    parts.append("weight %s lb to %s lb, %s %s since %s, average %s" % (
                        _num(w[0][1]), _num(latest[1]),
                        "down" if change < 0 else "up", _num(abs(change)),
                        _label(w[0][0]), _num(sum(v for _, v in w) / len(w))))
            else:
                parts.append("weight %s lb on %s" % (_num(latest[1]), _label(latest[0])))

        cals = summary.get("calories") or []
        if "calories" in want and cals:
            avg = round(summary["calorie_average"])
            latest = cals[-1]
            if len(cals) == 1:
                parts.append("calories %d on %s" % (int(latest[1]), _label(latest[0])))
            else:
                parts.append("calories average %d over %d logged days, latest %d on %s" % (
                    avg, len(cals), int(latest[1]), _label(latest[0])))

    if month_summary and "month" in want and month_summary.get("counts"):
        counts = month_summary["counts"]
        counted = []
        for kind in ("food", "exercise", "sleep", "mood", "symptom", "supplement"):
            n = counts.get(kind, 0)
            if n:
                counted.append("%d %s" % (n, _plural(kind, n)))
        if counted:
            parts.append("this month " + ", ".join(counted))

    if not parts:
        return None
    return "From your own entries: " + "; ".join(parts) + "."


def _num(value):
    if value == int(value):
        return str(int(value))
    return "%.1f" % value


def _plural(kind, n):
    labels = {"food": "meal", "exercise": "session", "sleep": "sleep note",
              "mood": "mood note", "symptom": "symptom note", "supplement": "supplement note"}
    word = labels.get(kind, kind)
    return word if n == 1 else word + "s"
