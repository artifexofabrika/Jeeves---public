"""The dispatcher: one model call decides what an utterance is.

This replaces the keyword router. The model returns a fixed menu of actions,
constrained by a JSON schema, and Python returns the parsed decision. The
executors live elsewhere; this module only decides.
"""
import json
import os
import re

import requests

LLM_URL = os.getenv("LLM_URL", "http://localhost:8080/v1/chat/completions")

ACTIONS = ("record", "recall", "note", "search", "ask_self", "check", "chat")

SYSTEM = """You are the routing step of a private valet. Read the owner's message and return exactly one JSON object. Never return anything except that JSON.

Choose "action" from exactly these six values:

"record" - the owner states a fact about his own body, health, food, drink, supplements, medication, sleep, exercise, weight, heart rate, mood, or symptoms. Also set "kind" to the closest category.
Examples:
- "I had two eggs and cheese for breakfast" -> action "record", kind "food"
- "my weight was 237 pounds this morning" -> action "record", kind "weight"
- "I took 5 grams of creatine and my B12" -> action "record", kind "supplement"
- "I slept seven and a half hours" -> action "record", kind "sleep"
- "I am feeling tired" -> action "record", kind "mood"
- "I walked four kilometers this morning" -> action "record", kind "exercise"
- "I searched the fridge and then had four eggs" -> action "record", kind "food"

"recall" - the owner asks about his own records, logs, or health data. Also set "topic" to what he is asking about.
Examples:
- "what is my weight" -> action "recall", topic "weight"
- "what is the latest recorded weight" -> action "recall", topic "weight"
- "what did I take this morning" -> action "recall", topic "supplements this morning"
- "how long did I sleep last night" -> action "recall", topic "sleep"
- "what is my heart rate" -> action "recall", topic "heart rate"
- "what did I eat today" -> action "recall", topic "food today"

"note" - the owner wants something remembered for later, added to a list, flagged, or changed in his files. Also set "text" to the thing to remember.
Examples:
- "make a note that the A3 was printed wrong" -> action "note", text "the A3 was printed wrong"
- "remind me to call the mechanic tomorrow" -> action "note", text "call the mechanic tomorrow"
- "flag this for auditor review" -> action "note", text "flag for auditor review"
- "reconfigure the Northwind context for a SWOT analysis" -> action "note", text "reconfigure Northwind context for SWOT"
- "add the response token count to the auditor list" -> action "note", text "auditor list: response token count"
- "add to the Northwind file that we are looking at QR codes" -> action "note", text "Northwind file: looking at QR codes"

"search" - the owner wants information beyond his own records: a web lookup, a price, news, weather, directions, or a recommendation. Also set "query" to the search terms.
Examples:
- "search the internet for nootropic supplement stacks" -> action "search", query "nootropic supplement stacks"
- "what is the spot price of gold today" -> action "search", query "spot price of gold today"
- "what is the weather in Columbus this week" -> action "search", query "weather Columbus Ohio this week"
- "find me a good nootropic stack for my age" -> action "search", query "good nootropic stack"

"ask_self" - the owner asks about the valet itself: its model, capabilities, limits, token count, response time, or how it works.
Examples:
- "what model are you running" -> action "ask_self"
- "list your capabilities" -> action "ask_self"
- "what is your response token count" -> action "ask_self"
- "are you using a DeepSeek model" -> action "ask_self"

"check" - the owner asks whether he has taken everything on his daily supplement list, or what is still outstanding today.
Examples:
- "have I missed anything" -> action "check"
- "what have I not taken today" -> action "check"
- "am I behind on my supplements" -> action "check"
- "which supplements are still outstanding" -> action "check"

"chat" - a greeting, thanks, small talk, or anything not covered above.
Examples:
- "good morning" -> action "chat"
- "how are you feeling today" -> action "chat"
- "thank you Crichton" -> action "chat"

Rules that override the examples:
1. A statement about the owner's own body is "record" even if it contains the words search, run, look, model, or feeling. "I searched the fridge and had eggs" is record, not search.
2. "you" means the valet, "I" or "my" means the owner. "How are you feeling" and "what model are you" are chat or ask_self, never record. "I am feeling tired" and "my weight was 237" are record.
3. A request to search or find information is "search" even if it mentions supplements, his age, or medication.
4. A request about the valet's own operation (response time, token count, model, capabilities) is "ask_self", never "record".
5. A greeting or question followed by a statement about his body is still record. "How are you doing? I had four eggs for breakfast" is record, kind "food".
6. A question asking about his body is recall, a statement giving the fact is record. "what is my weight", "what was my heart rate", "how long did I sleep", "what did I eat", and "what did I take" are recall; "my weight was 237", "my heart rate was 62", "I slept 7 hours", "I ate two eggs", and "I took creatine" are record.
7. "check" is only for whether the whole daily list is done or what remains on it. A question about one named substance, or about what he took earlier, is recall.
8. The word "recorded" inside a question does not make it record. "what is the last recorded weight" and "what was the last recorded heart rate" ask about his records and are recall.

Fill every field, but leave a field as an empty string when it does not apply. For "record" always set "kind". For "recall" always set "topic". For "note" always set "text". For "search" always set "query".
"""

SCHEMA = {
    "type": "object",
    "properties": {
        "action": {"type": "string", "enum": list(ACTIONS)},
        "kind": {
            "type": "string",
            "enum": [
                "weight", "heart", "sleep", "food", "exercise", "symptom",
                "mood", "medication", "supplement", "other", "",
            ],
        },
        "topic": {"type": "string"},
        "text": {"type": "string"},
        "query": {"type": "string"},
    },
    "required": ["action"],
    "additionalProperties": False,
}


def _extract_json(text):
    text = (text or "").strip()
    if not text:
        return {}
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return {}
        return {}


def dispatch(text, llm_url=LLM_URL, timeout=90):
    """Decide what one utterance is. Returns a dict with action and fields."""
    body = {
        "model": "llama",
        "temperature": 0,
        "max_tokens": 90,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": text or ""},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "route", "schema": SCHEMA},
        },
    }
    fallback = {"action": "chat", "kind": "", "topic": "", "text": "", "query": ""}
    try:
        resp = requests.post(llm_url, json=body, timeout=timeout)
    except Exception:
        return fallback
    if not resp.ok:
        return fallback
    try:
        content = resp.json()["choices"][0]["message"]["content"]
    except Exception:
        return fallback
    d = _extract_json(content)
    action = d.get("action", "chat")
    if action not in ACTIONS:
        action = "chat"
    kind = d.get("kind", "") or ""
    if action == "record" and not kind:
        kind = "other"
    topic = d.get("topic", "") or ""
    note_text = d.get("text", "") or ""
    query = d.get("query", "") or ""
    return {"action": action, "kind": kind, "topic": topic, "text": note_text, "query": query}
