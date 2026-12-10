"""A health statement is a record, not a chat message.

He said on 2026-12-05 that the system should flag this by itself: "if I tell you
my weight and what I'm eating and what exercise I've done, maybe the system could
automatically flag that as health." Before this, only a command phrased as "add
to wellness ..." became a record. Everything else went into the chat log, where it
competed with his own data at retrieval time.

A statement is told, not asked, so a question is never captured. The kind is a
label on the entry, not a route: the text is stored as he said it, with a kind and
a timestamp, and the record answers from it afterwards.
"""
import datetime
import re

# Order matters. A sore knee after a walk is a symptom, not exercise; a weight
# mentioned over breakfast is a weight entry. First match wins.
_KINDS = (
    ("weight", re.compile(
        r"\b(weight|weigh|weighed|weighing)\b|\b\d{2,3}(?:\.\d)?\s*(?:lb|lbs|pounds|kg)\b", re.I)),
    ("heart", re.compile(
        r"\b(?:heart rate|pulse|resting hr|hr)\b|\b\d{2,3}\s*(?:bpm|beats?\s+(?:a|per)\s+minute)\b",
        re.I)),
    ("supplement", re.compile(
        r"\b(supplement|vitamin|b12|omega|fish oil|carnitine|magnesium|creatine|"
        r"dose|dosage|capsule|tablet|mg|mcg|iu)\b", re.I)),
    ("symptom", re.compile(
        r"\b(pain|painful|ache|aching|headache|migraine|knee|shoulder|hip|back|"
        r"nausea|nauseous|dizzy|cramp|sore|swollen)\b", re.I)),
    ("sleep", re.compile(
        r"\b(slept|sleep|sleeping|insomnia|woke|awake|nap|bed at|hours of sleep)\b", re.I)),
    ("mood", re.compile(
        r"\b(mood|anxious|anxiety|depressed|depress|sad|angry|stress|stressed|"
        r"overwhelmed|exhausted|tired|feeling)\b", re.I)),
    ("exercise", re.compile(
        r"\b(walked|walking|walk|ran|running|run|bike|biked|cycling|cycle|swam|"
        r"swim|hiked|hike|lifted|weights|gym|workout|exercise|yoga|rowed|"
        r"elliptical|steps|km|kilometres|kilometers|miles?)\b", re.I)),
    ("food", re.compile(
        r"\b(ate|eating|eaten|breakfast|lunch|dinner|supper|snack|meal|coffee|tea|"
        r"beer|wine|drank|drinking|eggs?|chicken|beef|pork|fish|rice|bread|toast|"
        r"salad|soup|cheese|yogurt|fruit|banana|apple)\b", re.I)),
)

_QUESTION_ANYWHERE = ("do you know", "did i", "which came", "what is", "what are",
                     "what was", "how do", "how does", "why do", "why does", "can you",
                     "could you", "do i ", "have i ")

_QUESTION_START = ("what", "how", "am", "is", "are", "was", "were", "do", "does",
                   "did", "can", "could", "should", "would", "which", "who", "when",
                   "where", "why", "have", "has")

# Dictation drops the "I" constantly ("Walked 4 km this morning"), so the absence
# of a first person is not evidence against him. A third party is.
_THIRD_PERSON = re.compile(r"\b(he|she|they|his|her|their|him|them)\b", re.I)
_MY = re.compile(r"\bmy\b", re.I)


def is_question(text):
    low = (text or "").strip().lower()
    if not low:
        return False
    if low.split()[0].strip(",.!:;") in _QUESTION_START:
        return True
    if any(k in low for k in _QUESTION_ANYWHERE):
        return True
    return "?" in low and not low.startswith(("i", "my", "we"))


def _weight_detail(said):
    m = re.search(r"\b(\d{2,3}(?:\.\d)?)\s*(lb|lbs|pounds|kg)\b", said, re.I)
    if m:
        unit = "kg" if m.group(2).lower() == "kg" else "lb"
        return "%s %s" % (m.group(1), unit)
    m = re.search(r"(?:weight\s+(?:was|is|today)\s*(?:was|is)?\s*|weighed\s+)"
                  r"(\d{2,3}(?:\.\d)?)", said, re.I)
    if m:
        return "%s lb" % m.group(1)
    if re.search(r"\b(weight|weigh|weighed)\b", said, re.I):
        nums = re.findall(r"\b(\d{2,3}(?:\.\d)?)\b", said)
        if nums:
            return "%s lb" % nums[-1]
    return ""


def classify(text):
    """Return (kind, detail) for a health statement, or None.

    Detail is the figure when there is one, so a confirmation can quote it.
    """
    said = (text or "").strip()
    if not said or is_question(said):
        return None
    if re.match(r"^(for|about|from)\s+wellness\b", said, re.I):
        # "for wellness weight" is a question about the record, not an entry.
        return None
    if _THIRD_PERSON.search(said) and not _MY.search(said):
        return None
    # "record today's wait as 239.2": a recording word, a figure, a body word.
    m = re.search(r"\b(record|log|note)\b[^.?!]*?\b(\d{2,3}(?:\.\d)?)\b", said, re.I)
    if m and re.search(r"\b(weight|weigh|wait|weighed)\b", said, re.I):
        return "weight", "%s lb" % m.group(2)

    for kind, pattern in _KINDS:
        if not pattern.search(said):
            continue
        detail = _weight_detail(said) if kind == "weight" else ""
        if kind == "heart":
            found = re.search(
                r"\b(\d{2,3})\s*(?:bpm|beats?\s+(?:a|per)\s+minute)\b", said, re.I)
            if not found:
                found = re.search(
                    r"\b(?:heart rate|pulse|resting hr|hr)\b\D{0,30}?(\d{2,3})\b",
                    said, re.I)
            detail = ("heart rate %s bpm" % found.group(1)) if found else ""
        return kind, detail
    return None


def entry_text(text, kind=None, detail=None):
    """The line as it is stored: dated first, because the figure is quoted.

    A command is converted to the record it creates, so a later question quotes
    "weight 239.2 lb" rather than "record today's weight as 239.2".
    """
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    body = " ".join((text or "").split())
    if kind == "weight" and detail:
        body = "weight %s" % detail
    return "%s: %s" % (stamp, body)


def confirmation(kind, detail, text):
    """One short line, saying what was stored and under what heading."""
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    if detail:
        return "Logged under health (%s): %s, %s." % (kind, detail, stamp[:10])
    snippet = " ".join((text or "").split())[:90]
    return "Logged under health (%s): %s" % (kind, snippet)

# --- a paragraph is several records ----------------------------------------
import re

_SUBSTANCES = ("b12", "carnitine", "alcar", "magnesium", "vitamin d", "d3", "omega",
               "fish oil", "creatine", "zinc", "iron", "calcium", "taurine", "biotin",
               "folate", "melatonin")
_FOODS = ("soup", "chicken", "thigh", "thighs", "bread", "sourdough", "butter", "egg",
          "eggs", "cheese", "smoothie", "coffee", "tea", "beer", "wine", "rice", "salad",
          "banana", "apple", "yogurt", "cereal", "toast", "sandwich", "steak", "fish",
          "pork", "beans", "bean", "milk", "water", "shake", "potato", "broccoli",
          "tofu", "chickpeas", "peas", "corn", "avocado", "nuts", "almonds")
_MOVES = ("walked", "walk", "ran", "run", "bike", "cycled", "swam", "swim", "hiked",
          "lifted", "gym", "workout", "yoga", "steps", "km", "miles")
_SLEEPS = ("slept", "sleep", "woke", "nap", "insomnia")
_MOODS = ("mood", "anxious", "sad", "stressed", "exhausted", "tired", "angry")

_QUANTITY = (r"(?:\d|a\b|an\b|one\b|two\b|three\b|four\b|five\b|six\b|seven\b|"
             r"eight\b|nine\b|ten\b|half\b|couple\b)")
_NOUN = "|".join(_SUBSTANCES + _FOODS + _MOVES + _SLEEPS + _MOODS)

# "and a half of cheese" is part of the quantity, not a new item.
_SPLIT_AT = re.compile(
    r"(?:\s+and\s+(?!a\s+(?:half|quarter|third)\b)"
    r"|,\s*(?:and\s+)?"
    r"|\s+then\s+(?:for\s+)?(?:breakfast|lunch|dinner|supper|snack)?\s*"
    r"|\s+(?:for\s+)(?:breakfast|lunch|dinner|supper|snack)\b)"
    r"(?=(?:" + _QUANTITY + r")|(?:" + _NOUN + r")\b|i\s+(?:had|ate|drank)\b)", re.I)

_LEAD_IN = re.compile(
    r"^(?:okay|so|and|also|well|now|today|this morning|tonight)\b[,\s]*"
    r"|^(?:i am|i'm|im|i've|ive|i)\s+(?:recording|taking|had|have had|ate|drank|took|"
    r"started)\b[,\s]*"
    r"|^(?:then\s+)?(?:for\s+)?(?:breakfast|lunch|dinner|supper|snack)\b[,\s]*"
    r"|^(?:i\s+)?had\b[,\s]*", re.I)
_NOT_ITEM = re.compile(r"^(?:some health entries|is all|too|my health)\b", re.I)


def _kind_of(text):
    low = text.lower()
    if any(w in low for w in _SUBSTANCES):
        return "supplement"
    if any(w in low for w in _FOODS):
        return "food"
    if any(w in low for w in _MOVES):
        return "exercise"
    if any(w in low for w in _SLEEPS):
        return "sleep"
    if any(w in low for w in _MOODS):
        return "mood"
    if re.search(r"\b(\d{2,3})\s*(?:bpm|beats?\s+(?:a|per)\s+minute)\b", low) \
            or re.search(r"\b(?:heart rate|pulse|resting hr)\b", low):
        return "heart"
    if re.search(r"\b(weight|weigh|weighed)\b", low):
        return "weight"
    return ""


def _strip_lead(text):
    out = text.strip(" ,;:!?")
    out = re.sub(r"\s+(?:for\s+)?(?:breakfast|lunch|dinner|supper|snack)\b[.,;]?\s*$", "", out, flags=re.I)
    out = re.sub(r"\s+(?:and|then|with)\s*$", "", out, flags=re.I)
    previous = None
    while previous != out:
        previous = out
        out = _LEAD_IN.sub("", out).strip(" ,;:!?")
    return out


def split_items(text):
    said = " ".join((text or "").split())
    # The name and any greeting come off before anything else.
    said = re.sub(r"^\s*(?:okay|so|well|hi|hello|hey)?[,\s]*"
                  r"(?:crichton|beeker|beaker|jeeves|amanuensis)\b[,\s.]*", "", said, flags=re.I)
    if not said:
        return []
    fragments = []
    for chunk in re.split(r"(?<=[.!?;])\s+", said):
        for piece in _SPLIT_AT.split(chunk):
            body = _strip_lead(piece)
            if body and len(body) > 2 and not _NOT_ITEM.match(body):
                fragments.append(body)
    items = []
    for body in fragments:
        kind = _kind_of(body)
        if not kind:
            if items:
                items[-1][1] = (items[-1][1] + ", " + body).strip(", ")
            continue
        items.append([kind, body])
    return [(k, b) for k, b in items]


def items_for(text):
    """What to record from one utterance: several items, or none."""
    said = (text or "").strip()
    if not said or is_question(said):
        return []
    if _THIRD_PERSON.search(said) and not _MY.search(said):
        return []
    command = re.search(r"\b(record|log|note)\b[^.?!]*?\b(\d{2,3}(?:\.\d)?)\b", said, re.I)
    if command and re.search(r"\b(weight|weigh|wait)\b", said, re.I):
        return [("weight", "weight %s lb" % command.group(2))]
    split = split_items(said)
    if len(split) > 1:
        return split
    single = classify(said)
    if not single:
        return []
    kind, detail = single
    # Store the figure, not the sentence, for anything measured.
    body = detail if (kind in ("weight", "heart") and detail) else said
    return [(kind, body)]


def confirmation_items(items):
    """What was stored, as a list. Not a quote of what he said."""
    labels = []
    for kind, body in items:
        short = " ".join(body.split())[:70].strip(" ,.")
        labels.append(short if kind in ("supplement", "food", "weight") else kind + ": " + short)
    if not labels:
        return "Nothing to record, sir."
    if len(labels) > 4:
        return "Logged: " + "; ".join(labels[:3]) + "; and %d more." % (len(labels) - 3)
    return "Logged: " + "; ".join(labels) + "."
