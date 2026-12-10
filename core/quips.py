"""Questions with no fact behind them, answered dryly and once.

The 3B, asked how the chicken crossed the road, said "at 10:31 on Thursday,
December 10th, 2026". Asked which came first, it gave a biology lecture. Neither is
wrong so much as humourless, and a valet without humour reads as broken.

These are authored lines, not model output: short, deadpan, either true or openly
refusing to invent. A rotating choice keeps it from sounding like a recording, and
nothing here pretends to knowledge.
"""
import re

_JOKES = (
    re.compile(r"\bwhy did the .{0,30}\b(cross|walk into|order)\b", re.I),
    re.compile(r"\bhow did the .{0,30}\bcross\b", re.I),
    re.compile(r"\bwalks? into a bar\b", re.I),
    re.compile(r"\bknock knock\b", re.I),
)

_NO_ANSWER = (
    re.compile(r"\bwhich came first\b.{0,40}\b(chicken|egg)\b", re.I),
    re.compile(r"\bmeaning of life\b", re.I),
    re.compile(r"\bwhy are we here\b", re.I),
    re.compile(r"\bis a hot ?dog a sandwich\b", re.I),
)

# The deadpan register he asked for. One line each, chosen to be true or plainly
# a refusal, never a guess dressed as fact.
_LINES = {
    "joke": (
        "I am afraid humour is above my station, sir. I can offer you the weather.",
        "I could invent a punchline, sir, but you would know.",
        "That one is a joke, sir, and I am not qualified to spoil it.",
    ),
    "chicken_egg": (
        "The egg, sir. The first chicken hatched from one.",
        "The egg came first, sir, laid by something that was not quite a chicken.",
    ),
    "no_answer": (
        "I am afraid I could not say, sir, and I would rather not invent an answer.",
        "That is beyond what I keep on this machine, sir. I can look it up if you like.",
    ),
}


def _pick(options, text):
    """A stable choice, so the same question gets the same answer."""
    return options[sum(ord(c) for c in (text or "")) % len(options)]


def answer(text):
    """A dry line for a joke or a question with no fact behind it, or None."""
    said = (text or "").strip()
    if not said:
        return None
    if any(p.search(said) for p in _NO_ANSWER):
        if re.search(r"\bchicken\b", said, re.I) and re.search(r"\begg\b", said, re.I):
            return _pick(_LINES["chicken_egg"], said)
        return _pick(_LINES["no_answer"], said)
    if any(p.search(said) for p in _JOKES):
        return _pick(_LINES["joke"], said)
    return None
