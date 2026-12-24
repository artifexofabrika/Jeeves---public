"""C21, C22, C23, C24: honesty checks on the model's replies.

The owner's rulings behind these rows: a promise is not an action; a dose
must belong to the substance asked about; a figure the records do not
contain is an invented fact; and coaching phrases stay out of the valet's
voice. The 3B model will not obey an instruction given in the prompt, so
each rule is enforced after generation, on the reply itself. A rule the
model can ignore is not a rule.

The deterministic answers above the dispatcher (the search capability
question, the dose from the schedule, the metric answers) never pass
through here; they are checked by construction. These functions guard the
paths where the model writes words.
"""
import re

# --- C24: the voice check ----------------------------------------------------

COACH_PHRASES = ("let's break it down", "let us break it down", "break it down",
                 "what would you like to do", "how you'd like to proceed",
                 "how would you like to proceed", "feel free to", "seek clarity",
                 "what that means for you", "let's discuss", "let us discuss",
                 "would you like me to", "let's prioritize", "let us prioritize")

_PROMISE_RE = re.compile(r"\bi (will|'ll)\b.{0,30}\b(flag|note|log|record)\b", re.I)

PROMISE_FIX = ("I cannot write that on my own, sir. Say note that, and then "
               "what you want kept, and it goes in the notes.")

# --- C22: the misattributed dose ---------------------------------------------

SUBSTANCES = ("alcar", "carnitine", "b12", "fish oil", "omega-3", "magnesium",
              "vitamin d", "d3", "taurine", "creatine", "zinc", "iron",
              "calcium", "biotin", "folate", "rhodiola", "theanine",
              "melatonin")
SUBSTANCE_ALIASES = {"carnitine": ("alcar", "acetyl"), "alcar": ("carnitine", "acetyl"),
                     "b12": ("cobalamin",), "omega-3": ("fish oil",), "fish oil": ("omega-3",)}

_DOSE_RE = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(mg|mcg|\u00b5g|iu|g)\b", re.I)


def misattributed_dose(reply, context, question):
    """A dose in the reply must belong to the substance asked about.

    The owner is the nearest substance name before the figure, because a
    schedule row puts several substances and several doses in one line.
    Returns the offending number, or "" when the dose is fine or none was
    given.
    """
    low_q = (question or "").lower()
    asked = [s for s in SUBSTANCES if s in low_q]
    if not asked:
        return ""
    match = _DOSE_RE.search(reply or "")
    if not match:
        return ""
    # Commas are formatting, not digits: "1,000" and "1000" are the same
    # dose, so both sides are compared with them stripped.
    number = match.group(1).replace(",", "")
    wanted = set(asked)
    for word in asked:
        wanted.update(SUBSTANCE_ALIASES.get(word, ()))
    names = set(SUBSTANCES) | {a for v in SUBSTANCE_ALIASES.values() for a in v}
    seen_owner = ""
    for line in (context or "").splitlines():
        flat = line.replace(",", "")
        for at in [i for i in range(len(flat)) if flat.startswith(number, i)]:
            before = flat[:at].lower()
            owner, owner_at = "", -1
            for name in names:
                pos = before.rfind(name)
                if pos > owner_at:
                    owner, owner_at = name, pos
            if owner and (owner in wanted or any(w in owner for w in wanted)):
                return ""
            seen_owner = seen_owner or owner
    if number in (context or "").replace(",", "") and seen_owner:
        return number
    return ""


# --- C23: unsupported figures -------------------------------------------------

def _canon(figure):
    """One spelling per number: commas out, leading zeros off.

    "1,000" and "1000" are the same dose, and "06:50" and "6:50" are the
    same time; without this the check false-fires on formatting alone.
    """
    s = (figure or "").rstrip(".,").replace(",", ".")
    if s.isdigit():
        s = s.lstrip("0") or "0"
    return s


def figures(text):
    """Numbers a reader would treat as claims: 243, 243.5, 2,648.10."""
    return {_canon(m) for m in re.findall(r"\b\d+(?:[.,]\d+)?\b", text or "")}


def unsupported_figures(reply, context, question=""):
    """Figures in the reply that appear nowhere in what was supplied."""
    allowed = figures(context) | figures(question)
    return sorted(figures(reply) - allowed)


def voice_check(reply, asked):
    """Replace coaching with plain speech (C24)."""
    low = (reply or "").lower()
    for phrase in COACH_PHRASES:
        if phrase in low:
            return ("I do not have a useful answer to that, sir." if asked
                    else "Noted, sir.")
    return reply


def promise_check(reply):
    """A promise to note something, with nothing written, says so (C21)."""
    if _PROMISE_RE.search(reply or ""):
        return PROMISE_FIX
    return reply


def check_reply(reply, question, context="", asked=False):
    """The full honesty pass for one model reply: voice, then promise."""
    out = voice_check(reply, asked)
    out = promise_check(out)
    return out


DOSE_REFUSAL = ("%s is on your list, sir, but no dose for it is recorded "
                "in what I was shown.")

FIGURE_REFUSAL = ("I can only go by what is in your records, sir, and I "
                  "cannot find that figure in them.")


def check_recall_reply(reply, question, context="", asked=False):
    """The recall pass: voice, promise, dose and figures, no repairs.

    The reply is checked, not mended. A dose belonging to the neighbouring
    substance is refused, and a figure the records do not contain is
    refused, because a repair the model writes can carry a new invention
    with it. A figure with no records supplied at all is unsupported, the
    rule the old route held. The refusal never carries a figure.
    """
    out = check_reply(reply, question, context, asked)
    wrong_dose = misattributed_dose(out, context, question)
    if wrong_dose:
        named = [s for s in SUBSTANCES if s in (question or "").lower()]
        label = named[0].upper() if named else "That"
        return DOSE_REFUSAL % label
    if unsupported_figures(out, context, question):
        return FIGURE_REFUSAL
    return out
