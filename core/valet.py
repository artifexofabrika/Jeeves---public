"""The valet: dispatch an utterance, then do the thing.

This is the new front door. The old jeeves_web.py chat route matched words to
branches; this module asks the dispatcher what the utterance is and executes
exactly one of six actions, checking every answer against the original words.

The side-effect sinks are injectable (store, searcher, notes path) so the gate
can exercise the path without writing his real records or spending search
credit. The model calls are local and free.
"""
import datetime
import json
import os
import re

import requests

import config
from core import capture as capture_core
from core import checkin
from core import dispatcher
from core import grounding
from core import health as health_core
from core import honesty
from core import notebook
import lake_utils
import personal_graph
import web_search

LLM_URL = config.LLM_URL

def now_line():
    """The board's own clock, in his terms.

    The date and time used to travel with standing_rules into every prompt;
    the swap dropped it, and "what time is it" stopped being answerable. This
    is the line every prompt carries again, and the whole answer when he asks
    for the time outright. No model in the path: the box knows the time.
    """
    return "The current date and time is %s." % datetime.datetime.now().strftime(
        "%A %d %B %Y, %H:%M")


# --- self-knowledge as data: read, never invented ---------------------------
# The model answers questions about itself from this block only.
SELF_FACTS = (
    "Facts about yourself. Answer questions about what you are from this block "
    "and nothing else. If the answer is not here, say so plainly instead of "
    "inventing one.\n"
    "- You are the owner's private valet.\n"
    "- You run on his own Jetson Orin Nano Super 8GB, in his home, not in a cloud.\n"
    "- Your language model is qwen2.5-3b-instruct, quantized Q4_K_M, served locally by llama.cpp.\n"
    "- You do not use DeepSeek, Claude, GPT, or any hosted or cloud model.\n"
    "- You keep his records and notes on his own hardware: wellness entries "
    "(weight, heart rate, sleep, food, supplements, medication, symptoms, mood, "
    "exercise), notes he tells you to remember, and documents he has ingested.\n"
    "- Records and notes never leave his hardware. Only an explicit web search "
    "sends a query out, and the answer is labelled as coming from outside.\n"
    "- You hold his daily supplement schedule and can say what is still "
    "outstanding on it today.\n"
    "- You have no calendar, no email, and you cannot change the microphone or the phone app.\n"
    "- If you are asked your response token count, response time, or context "
    "size, say you do not have that figure at hand rather than invent one.\n"
)

VALET_GUARD = (
    "You are a valet, not an assistant, not a coach and not a counsellor. "
    "Follow these rules in every reply: (1) No metaphors, similes, or poetic "
    "language. (2) Do not describe your internal state or physical environment. "
    "(3) Do not offer to perform physical actions. (4) Do not summarize project "
    "status or list modules unless explicitly asked. (6) Never ask him a "
    "question back, never say 'let us break it down', never reflect his words "
    "as a question, and never ask what he would like to do. (7) If he makes a "
    "statement rather than asking something, acknowledge it in one short "
    "sentence, or say plainly that you have nothing to add, and stop."
)

# The owner's ruling, 2026-12-24: conversational, less stilted, faster.
# One shared line, carried into every prompt the model writes, so the
# voice does not depend on which path answered. It shapes the saying,
# never the truth of what is said: the honesty pass still runs after.
VOICE_LINE = ("Speak the answer as one plain sentence a person would say "
              "aloud, two at the very most. Warm and direct, like someone "
              "who has known him for years. No lists, no headings, no "
              "'Certainly, sir' formality, no 'However' or 'Additionally'; "
              "contractions are welcome.")

# Which wellness kinds a question about each word asks for. Used to filter the
# wellness log down to the metric he asked about, so the answer is not buried
# in unrelated entries.
KIND_WORDS = {
    "weight": ("weight", "weigh"),
    "heart": ("heart", "pulse", "bpm"),
    "sleep": ("sleep", "slept", "woke", "nap", "insomnia"),
    "food": ("ate", "eat", "eating", "food", "meal", "breakfast", "lunch",
             "dinner", "snack", "calorie", "protein", "diet"),
    "supplement": ("supplement", "vitamin", "creatine", "carnitine", "b12",
                   "d3", "fish oil", "magnesium", "medication", "medicine",
                   "drug", "dose", "took", "take", "taking", "rhodiola",
                   "melatonin", "theanine"),
    "mood": ("mood", "felt", "feeling", "anxious", "sad", "stressed", "tired",
             "angry"),
    "symptom": ("symptom", "pain", "ache", "sore", "headache"),
    "exercise": ("exercise", "walk", "walked", "steps", "gym", "workout",
                 "ran", "run", "bike", "swim", "hike"),
}


def _persona():
    try:
        with open(config.PERSONA_FILE, encoding="utf-8") as fh:
            return fh.read().strip() or "You are a helpful AI assistant."
    except OSError:
        return "You are a helpful AI assistant."


def _identity():
    """His own names, from the settings file he edits on the settings page.

    Nothing here is hard-coded: ~/.jeeves/settings.json holds self_name (what
    the valet is called), user_name (his name) and user_address (how he wants
    to be addressed). Falls back to reading the file directly when the settings
    module cannot be imported.
    """
    try:
        from modules.settings.module import identity
        return identity() or {}
    except Exception:
        pass
    try:
        path = os.path.join(os.path.expanduser("~"), ".jeeves", "settings.json")
        with open(path, encoding="utf-8") as fh:
            return json.load(fh) or {}
    except (OSError, ValueError):
        return {}


def _identity_line():
    """Who it is and who he is, read from the settings file on every call."""
    ident = _identity()
    self_name = (ident.get("self_name") or "").strip() or "the valet"
    user_name = (ident.get("user_name") or "").strip()
    addr = (ident.get("user_address") or "").strip() or "sir"
    who = ("valet to %s" % user_name) if user_name else "his private valet"
    return (
        "You are %s, %s. Address him as %s. %s is your name and never his: "
        "do not call him %s, and do not invent any other name for him."
        % (self_name, who, addr, self_name, self_name)
    )


def _ask(messages, max_tokens=140, temperature=0.7):
    """One turn with the model. Returns text or a plain apology on failure."""
    try:
        r = requests.post(LLM_URL, json={
            "model": "llama",
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }, timeout=90)
        if r.ok:
            return r.json()["choices"][0]["message"]["content"]
    except Exception:
        pass
    return "I am momentarily indisposed, sir."


def _extract_items(text):
    """Model reads the sentence; Python keeps only what the words support."""
    if not capture_core.might_be_record(text):
        return []
    reply = _ask([
        {"role": "system", "content": capture_core.EXTRACT_SYSTEM},
        {"role": "user", "content": capture_core.extract_prompt(text)},
    ], max_tokens=500, temperature=0.1)
    items = capture_core.parse_items(reply, text)
    return items or capture_core.items_for(text)


def _wellness_entries():
    """(kind, text) pairs from the wellness log, newest first."""
    try:
        ef = lake_utils._make_ef()
        col = lake_utils.lake_collection("memory_lake", ef)
        got = col.get(where={"filename": "wellness_log.txt"}, limit=600)
    except Exception:
        return []
    docs = got.get("documents") or []
    metas = got.get("metadatas") or []
    rows = []
    for d, m in zip(docs, metas):
        if d:
            rows.append(((m or {}).get("kind") or "note", d))
    rows.sort(key=lambda r: r[1], reverse=True)
    return rows


def _kinds_for(query):
    """The wellness kinds a question asks about, by whole word only."""
    low = (query or "").lower()
    kinds = set()
    for kind, words in KIND_WORDS.items():
        for w in words:
            if re.search(r"\b" + re.escape(w) + r"\b", low):
                kinds.add(kind)
                break
    return kinds


def _body(entry):
    """The wellness entry with its date and time prefix removed."""
    return re.sub(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\s*", "", entry or "")


def _newest(entries, kind):
    for k, t in entries:
        if k == kind:
            return t
    return None


def _answer_health(kinds, entries, text):
    """Deterministic answers for the metrics with one clear value.

    The 3B model quotes a single clean entry correctly but picks the wrong row
    or invents when handed a list, so the common metrics are extracted here and
    only the free-form questions reach the model.
    """
    parts = []
    if "weight" in kinds:
        e = _newest(entries, "weight")
        if e:
            m = re.search(r"(\d{2,3}(?:\.\d)?)\s*(?:lb|lbs|pounds?)", e, re.I)
            if m:
                parts.append("Your most recent recorded weight is %s pounds on %s."
                             % (m.group(1), e[:10]))
    if "heart" in kinds:
        e = _newest(entries, "heart")
        if e:
            m = re.search(r"(\d{2,3})\s*(?:beats per minute|bpm)\b", e, re.I)
            if m:
                parts.append("Your most recent recorded heart rate is %s beats per minute on %s."
                             % (m.group(1), e[:10]))
    if "sleep" in kinds:
        e = _newest(entries, "sleep")
        if e:
            parts.append("Your most recent sleep record is %s on %s." % (_body(e), e[:10]))
    today = datetime.date.today().strftime("%Y-%m-%d")
    if "supplement" in kinds:
        todays = [(k, t) for k, t in entries if k == "supplement" and t.startswith(today)]
        if todays:
            parts.append("You logged this morning: %s."
                         % "; ".join(_body(t) for _, t in todays))
        else:
            recent = [(k, t) for k, t in entries if k == "supplement"][:3]
            if recent:
                parts.append("Nothing logged for supplements today. The most recent: %s."
                             % "; ".join("%s on %s" % (_body(t), t[:10]) for _, t in recent))
    if "food" in kinds:
        todays = [(k, t) for k, t in entries if k == "food" and t.startswith(today)]
        if todays:
            parts.append("You logged today: %s." % "; ".join(_body(t) for _, t in todays))
        else:
            recent = [(k, t) for k, t in entries if k == "food"][:3]
            if recent:
                parts.append("Nothing logged for food today. The most recent: %s."
                             % "; ".join("%s on %s" % (_body(t), t[:10]) for _, t in recent))
    if parts:
        return " ".join(parts)
    return None


def _do_record(text, store=None):
    store = store or lake_utils.store_wellness_entry
    items = _extract_items(text)
    if not items:
        # A question with nothing to record is a question about his records,
        # not chat: "what did I eat today" must not become small talk.
        if capture_core.is_question(text):
            return _do_recall(text)
        return _do_chat(text)
    stored = []
    for kind, body in items:
        try:
            store(capture_core.entry_text(body), kind=kind)
            stored.append((kind, body))
        except Exception:
            # A failed write must not be claimed as a successful one.
            continue
    if not stored:
        return "Nothing to record, sir."
    return capture_core.confirmation_items(stored)


# --- C15: the lake, queried, filtered and quotable ---------------------------

MODEL_DOWN = "I am momentarily indisposed, sir."

# Ported from the old route: a food or health question must not be answered
# from the appliance's own product pages, which is how a business-model
# chunk once sat under "what did I eat".
FOOD_HEALTH_TRIGGERS = {
    "calorie", "protein", "fat", "carb", "nutrition", "food", "grill", "pork",
    "chicken", "beef", "egg", "vegetable", "fruit", "vitamin", "mineral",
    "diet", "weight", "meal", "recipe",
}
PRODUCT_DOC_TRIGGERS = {
    "jeeves device", "air-gapped", "business model", "subscription", "demo",
    "security", "encrypt", "open source",
}


def _fetch_lake_snippets(query, n=2):
    """The lake, queried. A seam, so the gate can fake the lake and no row
    of any test ever reads his documents."""
    try:
        snippets, _ = lake_utils.query_lake(query, n=n)
    except Exception:
        snippets = []
    return snippets or []


def _conversation_pieces(text):
    """What he told me in past conversations, searched. A seam, so the gate
    fakes this too and no row reads his conversation memory."""
    try:
        return lake_utils.retrieve_conversation_context(text, n=1)
    except Exception:
        return []


# --- C19: the personal knowledge graph, on personal questions only ------------

PERSONAL_KEYWORDS = ('know about me', 'my', 'i am', 'medication', 'project',
                     'mood', 'feeling', 'accomplish', 'live in', 'moved',
                     'career', 'health', 'weight', 'knee', 'diet', 'coffee',
                     'philosophy', 'wife', 'broke up', 'girlfriend', 'deadline',
                     'supplement')


def _is_personal(text):
    low = (text or "").lower()
    return any(kw in low for kw in PERSONAL_KEYWORDS)


def _graph_context(text):
    """The graph summary on a personal question, empty otherwise. A seam,
    so the gate fakes the graph and no row reads his personal file."""
    if not _is_personal(text):
        return ""
    try:
        return (personal_graph.graph_summary() or "").strip()
    except Exception:
        return ""


# --- C20: module standing context, on every model-built prompt ----------------


def _standing_context():
    """Everything a module wants present on every turn, in load order.

    The old route's standing_rules() composed this from the modules and
    carried it with the date into every prompt; the swap dropped it, and
    with it went the wellness rules and the memory summary. Composed
    rather than first-match: returning only one would silently drop the
    other. A seam, so the gate fakes it and no test reads his files.
    """
    try:
        from modules import load_modules
        mods = load_modules()
    except Exception:
        return []
    parts = []
    for m in mods:
        fn = getattr(m, "standing_context", None)
        if not callable(fn):
            continue
        try:
            text = (fn() or "").strip()
        except Exception:
            text = ""
        if text:
            parts.append(text)
    return parts


def _summarise_exchange(text, reply):
    """C18: one sentence about the exchange, written back to the lake.

    The old route asked for one concise sentence capturing the key topic
    and stored it when it was more than ten characters. A refusal is not
    an answer, and a summary of a refusal is noise filed as memory, so
    the refusal family is not stored. A seam by way of _ask, so the gate
    fakes the model and no test stores anything in his lake.
    """
    if not reply or reply == MODEL_DOWN:
        return
    final = (reply or "").strip()
    if final.startswith(("I can only go by", "I do not have a useful answer",
                         "I cannot write that", "Noted, sir.")) \
            or final.endswith("no dose for it is recorded"):
        return
    try:
        summary = _ask([
            {"role": "system", "content": _persona()},
            {"role": "user", "content":
                "Summarise the following exchange in one concise sentence, "
                "capturing the key topic.\nUser: %s\nAssistant: %s"
                % (text, final)},
        ], max_tokens=90, temperature=0.2)
    except Exception:
        return
    summary = (summary or "").strip()
    if summary and len(summary) > 10 and "indisposed" not in summary:
        try:
            lake_utils.store_conversation_summary(summary)
        except Exception:
            pass


def _drop_product_doc(question, snippets):
    """Product-documentation chunks are refused to food and health questions."""
    low = (question or "").lower()
    if not any(t in low for t in FOOD_HEALTH_TRIGGERS):
        return snippets
    joined = "\n".join(snippets).lower()
    if any(t in joined for t in PRODUCT_DOC_TRIGGERS):
        return []
    return snippets


# --- C16: the web, when the lake is weak or advice is wanted ------------------

_ADVICE_RE = re.compile(
    r"\b(?:find|finding|want|wanting|need|needing|looking\s+for|get|getting|take|taking|"
    r"start|starting|add|adding|try|trying)\s+"
    r"(?:(?:me|him|her|us|them)\s+)?"
    r"(?:a\s+|an\s+|the\s+|some\s+)?(?:good|best|decent|solid|reliable)\b", re.I)


def _wants_advice(low):
    """A recommendation is a question about the world, not about his records.

    The request has to be framed as one: "I need to find a good nootropic
    stack" is advice; "my bloodwork was good in March, should I worry?" is
    a statement about his body and must not leave the house. Matching the
    bare word "good" sent both to the web.
    """
    return bool(_ADVICE_RE.search(low or ""))


def _web_results_for(query):
    """The web fallback's search. A seam, so the gate fakes the web and no
    row of any test ever sends a query out."""
    if not getattr(config, "WEB_SEARCH_ENABLED", False):
        return []
    try:
        return web_search.search(query, max_results=3, daily_limit=30) or []
    except Exception:
        return []


def _quote_fallback(pieces):
    """One retrieved piece, quoted verbatim, for the model-down path.

    A quote, never a paraphrase: the 3B paraphrasing a quote is how a figure
    drifts. The quoted line is a subset of the context by construction, so
    the honesty figure rule holds without another pass. Section headers
    carry no record and are skipped; the first content line is the quote.
    A web block is labelled for what it is: an answer from outside must
    never read as one of his records.
    """
    for block in pieces or []:
        head = block.splitlines()[0].strip().lower() if block else ""
        if head.startswith("standing context"):
            continue
        if head.startswith("from the web"):
            label = "From the web, not your records, sir"
        elif head.startswith("about him"):
            label = "From your personal knowledge graph, sir"
        else:
            label = "From your records, sir"
        first = ""
        for line in block.splitlines():
            body = " ".join(line.split())
            if not body or body.endswith(":"):
                continue
            if body.startswith("- "):
                body = body[2:]
            first = body
            break
        if first:
            return "%s: \u201c%s\u201d" % (label, first[:220])
    return None


# --- C12: the operating manual, answered from the lake ------------------------

_MANUAL_PHRASES = ("in your operating manual", "in the operating manual",
                   "your operating manual", "the operating manual")


def is_manual_lookup(text):
    """He said "operating manual". Nothing else says that."""
    return "operating manual" in (text or "").lower()


def _manual_lookup(text):
    """The section of the manual that answers the question, quoted.

    The old route queried the lake as "Configuration Guide: ..." and told
    the model to quote the exact steps and invent no file name, command
    or procedure; that wording is kept. When the model cannot answer, the
    retrieved section is quoted verbatim under the manual's own label, so
    a lookup never dies with the model.
    """
    low = (text or "").lower()
    part = (text or "").strip()
    for phrase in _MANUAL_PHRASES:
        at = low.find(phrase)
        if at >= 0:
            part = (text or "")[at + len(phrase):].strip(" ,.:?\u201c\u201d")
            break
    docs = []
    if part:
        docs = _fetch_lake_snippets("Configuration Guide: " + part, n=5)
    if not docs:
        return "I cannot find the relevant section in the operating manual, sir."
    manual = "Operating manual, official product documentation:\n" + "\n\n".join(docs)
    prompt = (
        "CRITICAL INSTRUCTION: You are a help desk agent. Below is the official "
        "product manual. Answer the question by quoting or paraphrasing the EXACT "
        "steps from the manual. Do not invent any file names, commands, or "
        "procedures.\n\nOFFICIAL MANUAL:\n" + manual +
        "\n\nQuestion: " + (part or (text or "").strip())
    )
    reply = _ask([
        {"role": "system", "content": _persona()},
        {"role": "system", "content": prompt},
    ], max_tokens=140, temperature=0.2)
    if not reply or reply == MODEL_DOWN:
        quoted = _quote_fallback([manual])
        if quoted:
            body = quoted.split("\u201c", 1)[-1].rsplit("\u201d", 1)[0]
            return "From the operating manual, sir: \u201c%s\u201d" % body[:220]
        return "I cannot find the relevant section in the operating manual, sir."
    return ("From the operating manual, sir: "
            + honesty.check_recall_reply(reply, text, context=manual,
                                         asked=text.strip().endswith("?")))


# --- C4: the month and the trends, in arithmetic ------------------------------

_TREND_WORDS = ("trend", "doing", "average", "lately", "recently", "this month",
                "these days", "how am i")
_MEASURED_WORDS = ("weight", "weigh", "heart", "pulse", "bpm", "calorie", "kcal")


def _trend_answer(text, entry_lines):
    """The trend as numbers, from the same entries the Health tab draws.

    Returns None when the question is not a trend question, so the ordinary
    recall path takes it. Every answer carries the word "trend": a trend
    question answered without saying what could not be drawn reads as a
    dodge.
    """
    asked = health_core.normalise_question(text)
    low = (asked or "").lower()
    if not any(k in low for k in _TREND_WORDS):
        return None
    if not (any(m in low for m in _MEASURED_WORDS) or "how am i" in low):
        return None
    focus = None
    if any(k in low for k in ("heart", "pulse", "bpm")):
        focus = "heart"
    elif any(k in low for k in ("calorie", "kcal")):
        focus = "calories"
    elif any(k in low for k in ("weight", "weigh")):
        focus = "weight"
    drawn = health_core.summary_for(entry_lines)
    month = health_core.summarise(entry_lines)

    def weights():
        w = drawn.get("weights") or []
        if not w:
            return ("No dated weight readings in the record yet, sir, so there "
                    "is no trend to draw.")
        if len(w) == 1:
            return ("Your weight trend this month rests on one reading, %s lb "
                    "on %s." % (health_core._num(w[0][1]),
                                health_core._label(w[0][0])))
        change = w[-1][1] - w[0][1]
        return ("Your weight trend: %s lb on %s to %s lb now, %s %s, average "
                "%s over %d readings."
                % (health_core._num(w[0][1]), health_core._label(w[0][0]),
                   health_core._num(w[-1][1]),
                   "down" if change < 0 else "up",
                   health_core._num(abs(change)),
                   health_core._num(drawn.get("weight_average") or 0.0),
                   len(w)))

    def hearts():
        h = drawn.get("hearts") or []
        if not h:
            return ("No dated heart-rate readings in the record yet, sir, so "
                    "there is no trend to draw.")
        if len(h) == 1:
            return ("Your heart-rate trend this month rests on one reading, "
                    "%d bpm on %s." % (int(h[0][1]),
                                       health_core._label(h[0][0])))
        change = h[-1][1] - h[0][1]
        return ("Your heart-rate trend: %d bpm on %s to %d bpm now, %s %d, "
                "average %d over %d readings."
                % (int(h[0][1]), health_core._label(h[0][0]), int(h[-1][1]),
                   "down" if change < 0 else "up", abs(int(change)),
                   round(drawn.get("heart_average") or 0), len(h)))

    def calories():
        c = drawn.get("calories") or []
        if not c:
            return ("No dated calorie totals in the record yet, sir, so there "
                    "is no trend to draw.")
        if len(c) == 1:
            return ("Your calorie trend this month rests on one day, %d "
                    "calories on %s." % (int(c[0][1]),
                                         health_core._label(c[0][0])))
        return ("Your calorie trend: average %d calories over %d logged days, "
                "latest %d on %s."
                % (round(drawn.get("calorie_average") or 0), len(c),
                   int(c[-1][1]), health_core._label(c[-1][0])))

    if focus == "weight":
        return weights()
    if focus == "heart":
        return hearts()
    if focus == "calories":
        return calories()
    parts = []
    w = drawn.get("weights") or []
    h = drawn.get("hearts") or []
    c = drawn.get("calories") or []
    if w:
        change = w[-1][1] - w[0][1]
        parts.append("weight %s %s lb since %s, average %s"
                     % ("down" if change < 0 else "up",
                        health_core._num(abs(change)),
                        health_core._label(w[0][0]),
                        health_core._num(drawn.get("weight_average") or 0.0)))
    if h:
        parts.append("heart rate averaging %d bpm"
                     % round(drawn.get("heart_average") or 0))
    if c:
        parts.append("calories averaging %d over %d logged days"
                     % (round(drawn.get("calorie_average") or 0), len(c)))
    counts = (month or {}).get("counts") or {}
    if counts:
        parts.append("this month " + ", ".join(
            "%d %s" % (n, ("note" if n == 1 else "notes"))
            for n in sorted(counts.values())))
    if not parts:
        return ("Nothing is logged yet, sir, so there is no trend to draw.")
    return "From your own entries: " + "; ".join(parts) + "."


def _do_recall(text, topic=""):
    entries = _wellness_entries()
    # C4: the trend question is arithmetic on the same entries the Health
    # tab draws, answered without a model so a 3B cannot round or invent.
    # It runs before the single-metric answers, which would otherwise
    # catch "weight trend" and return one reading; the old route excluded
    # trend words from the measured branch, and this is that exclusion
    # kept by ordering rather than by wording.
    trend = _trend_answer(text, [t for _, t in entries])
    if trend:
        return trend
    kinds = _kinds_for(text)
    if kinds:
        ans = _answer_health(kinds, entries, text)
        if ans:
            return ans
    pieces = []
    context = ""
    # C20: the module standing context comes first, as the old route
    # carried standing_rules first. The wellness rules and the memory
    # summary are the two that load today.
    standing = _standing_context()
    if standing:
        block = ("Standing context, in force on every turn:\n"
                 + "\n\n".join(standing))
        # Context, not pieces: the standing rules govern the answer, but
        # they are not records, and the quote fallback must never quote
        # one of them as if it were something he said.
        context += block + "\n\n"
    if kinds:
        shown = [(k, t) for k, t in entries if k in kinds][:3]
        if shown:
            block = "Wellness records, newest first:\n" + "\n".join(
                t for _, t in shown)
            pieces.append(block)
            context += block + "\n\n"
    found_notes = notebook.recall(text, limit=3)
    if found_notes:
        block = "Notes:\n" + "\n".join(
            "%s: %s" % (n.get("t", ""), n.get("text", "")) for n in found_notes)
        pieces.append(block)
        context += block + "\n\n"
    # C19: the personal knowledge graph, offered only on a personal
    # question. It is standing knowledge about him, not a record of the
    # day, and it travels under its own header.
    graph = _graph_context(text)
    if graph:
        block = "About him (from the personal knowledge graph):\n" + graph
        pieces.append(block)
        context += block + "\n\n"
    # C17: what he told me in past conversations, retrieved for every
    # recall question. These are exchanges, not documents; they travel
    # under their own header so the model knows the difference.
    convo = _conversation_pieces(text)
    if convo:
        block = ("From past conversations:\n"
                 + "\n".join(str(x)[:300] for x in convo))
        pieces.append(block)
        context += block + "\n\n"
    # C15: the lake is queried for every recall question, two chunks, with
    # the product-document filter. The old route retrieved the lake only on
    # the default path, which starved the wellness-adjacent questions of
    # their documents; the filter is what keeps the product pages out.
    snippets = _drop_product_doc(text, _fetch_lake_snippets(text, n=2))
    if snippets:
        block = "Documents:\n" + "\n\n".join(snippets)
        pieces.append(block)
        context += block + "\n\n"
    # C16: a weak lake must not silence the search, and a recommendation is
    # a question about the world. On 19 December "a good nootropic stack for
    # my age" was refused because a demographics chunk filled the context
    # and the fallback only ran on an empty lake. Web lines are labelled in
    # the context, so the model cannot present them as his records.
    if not snippets or _wants_advice(text):
        web_lines = _web_results_for(text)
        if web_lines:
            block = ("From the web, not your records (general information):\n"
                     + "\n".join("- %s: %s" % (r.get("title", ""), r.get("snippet", ""))
                                  for r in web_lines))
            pieces.append(block)
            context += block + "\n\n"
    if not context:
        return ("Nothing in your records on that yet, sir. Tell me to remember "
                "it, and I will bring it back when you ask.")
    prompt = (
        now_line() + " " + _identity_line() + " " +
        "Using ONLY the records, notes and documents below, answer the question. "
        "Quote any figure, date, dose or unit exactly and do not round it. Do "
        "not add any fact the records do not contain; if they do not hold the "
        "answer, say so plainly. Answer only what was asked. " + VOICE_LINE +
        "\n\n" + context + "\nQuestion: " + text
    )
    reply = _ask([
        {"role": "system", "content": _persona()},
        {"role": "system", "content": prompt},
    ], max_tokens=140, temperature=0.3)
    # C15: when the model cannot answer, the records still do. He asked a
    # question about his own things; "the model is down" is not an answer
    # to it when the record was retrieved and sits right there.
    if not reply or reply == MODEL_DOWN:
        quoted = _quote_fallback(pieces)
        if quoted:
            return quoted
    # C23 and C22: the honesty pass on the recall reply. The records shown
    # are the measure, so an invented figure or a neighbouring dose is
    # refused rather than repeated, and the refusal carries no figure.
    final = honesty.check_recall_reply(reply, text, context=context,
                                       asked=text.strip().endswith("?"))
    # C18: the exchange is summarised and written back to the lake, so a
    # later "what did we discuss" finds it. Only a model-produced answer is
    # stored; the quote fallback is a record quoted, not a conversation.
    if reply and reply != MODEL_DOWN:
        _summarise_exchange(text, final)
    return final


def _scrub_query(query):
    """Drop identifying context from a search query before it leaves the board.

    The model trims the query, but trimming is advisory: this removes age
    phrases and first-person possessives deterministically, so a dictated
    request that names an age or says "my" does not send that context out.
    """
    q = (query or "").strip()
    q = re.sub(
        r"\b(?:at|in|for|of)\s+(?:(?:the|my|our|your|his|her|their)\s+)?age\s+(?:of\s+)?\d{1,3}\s*(?:years?\s+old|years?|y\.?o\.?)?",
        " ", q, flags=re.I)
    q = re.sub(r"\b(?:my|our|your|his|her|their)\s+age\b", " ", q, flags=re.I)
    q = re.sub(r"\b\d{1,3}\s*(?:years?\s+old|y\.?o\.?)\b", " ", q, flags=re.I)
    q = re.sub(r"\b(?:my|our|mine|ours)\b", " ", q, flags=re.I)
    return re.sub(r"\s{2,}", " ", q).strip(" ,.;")


def _do_search(query, searcher=None, fetch=None):
    query = _scrub_query(query)
    if not query:
        return "I have no search terms to send, sir."
    if searcher is None:
        def searcher(q):
            return web_search.search(q, max_results=3, daily_limit=30)
    try:
        results = searcher(query) or []
    except Exception:
        results = []
    if not results:
        return "I could not reach the web, sir."
    # C5: a figure question is grounded before the model is ever asked. The
    # page is fetched, the figure is copied exactly as it states it, and the
    # page is cited. If nothing repeatable is found the refusal says so
    # plainly, and the model never composes a number. Weather and prices
    # travel the same road, so no asset table and no weather module exist.
    grounded = grounding.grounded_reply(query, results, fetch=fetch)
    if grounded:
        return grounded[1]
    lines = "\n".join("- %s: %s" % (r.get("title", ""), r.get("snippet", "")) for r in results)
    prompt = (
        now_line() + " " + _identity_line() + " " +
        "These are web results, general information from outside, not from his "
        "records. Answer the query from them. Quote any figure exactly. "
        + VOICE_LINE + "\n\n" + lines + "\n\nQuery: " + query
    )
    answer = _ask([
        {"role": "system", "content": _persona()},
        {"role": "system", "content": prompt},
    ], max_tokens=120, temperature=0.3)
    return "From the web, not your records: " + answer


def _do_ask_self(text):
    # C20: the standing context rides here too, so a question about the
    # rules he set is answered from the rules he set, not from nothing.
    messages = [
        {"role": "system", "content": _persona()},
        {"role": "system", "content": VOICE_LINE},
    ]
    standing = _standing_context()
    if standing:
        messages.append({"role": "system", "content":
                         "Standing context, in force on every turn:\n"
                         + "\n\n".join(standing)})
    messages.extend([
        {"role": "system", "content": now_line()},
        {"role": "system", "content": SELF_FACTS},
        {"role": "system", "content": _identity_line()},
        {"role": "user", "content": text},
    ])
    return _ask(messages, max_tokens=120, temperature=0.2)


def _do_chat(text):
    # C20: the standing context rides on chat as well. The wellness rules
    # govern exactly the turns a feeling produces, so chat without them is
    # where a rule the owner set would be silently broken.
    messages = [
        {"role": "system", "content": _persona()},
        {"role": "system", "content": VALET_GUARD},
        {"role": "system", "content": VOICE_LINE},
    ]
    standing = _standing_context()
    if standing:
        messages.append({"role": "system", "content":
                         "Standing context, in force on every turn:\n"
                         + "\n\n".join(standing)})
    messages.extend([
        {"role": "system", "content": now_line()},
        {"role": "system", "content": _identity_line()},
        {"role": "user", "content": text},
    ])
    return _ask(messages, max_tokens=140, temperature=0.7)


def _do_note(text, notes_path=None):
    path = notes_path or notebook.DEFAULT_PATH
    try:
        entry = notebook.note(text, path=path)
        return "Noted: %s." % entry["text"]
    except Exception:
        return "I could not write that note, sir."


def _names_from_settings():
    """Self name, his name and his address, from the settings file.

    For the answers that must not be composed by the model: the name question
    and the fragment apology. The settings file is the one source of truth.
    """
    ident = _identity()
    return ((ident.get("self_name") or "").strip(),
            (ident.get("user_name") or "").strip(),
            (ident.get("user_address") or "").strip() or "sir")


def _names_answer():
    """Who are you and who am I, read from settings, no model call."""
    self_name, user_name, addr = _names_from_settings()
    who = self_name if self_name else "the valet"
    him = (", %s" % user_name) if user_name else ""
    return ("I am %s, your private valet. You are %s%s." % (who, addr, him)
            if user_name
            else "I am %s, your private valet. I address you as %s." % (who, addr))


def _do_check(schedule_path=None, entries=None):
    """What is still outstanding on today's supplement list.

    The schedule comes from disk and the taken side from the wellness log, so
    the answer compares two records and never guesses.
    """
    items = checkin.load_schedule(schedule_path or checkin.DEFAULT_SCHEDULE)
    if not items:
        return "I have no daily schedule on file, sir."
    rows = entries if entries is not None else _wellness_entries()
    today = datetime.date.today().isoformat()
    texts = [t for k, t in rows if k == "supplement" and t.startswith(today)]
    return checkin.missed(items, texts)


def handle_utterance(text, store=None, searcher=None, notes_path=None,
                     schedule_path=None, fetch=None):
    """Route one utterance and execute its action. Returns the reply string."""
    d = dispatcher.dispatch(text)
    action = d.get("action", "chat")
    if action == "record":
        return _do_record(text, store=store)
    if action == "recall":
        return _do_recall(text, topic=d.get("topic", ""))
    if action == "note":
        return _do_note(d.get("text") or text, notes_path=notes_path)
    if action == "search":
        return _do_search(d.get("query") or text, searcher=searcher, fetch=fetch)
    if action == "ask_self":
        return _do_ask_self(text)
    if action == "check":
        return _do_check(schedule_path=schedule_path)
    return _do_chat(text)
