"""The valet executes the action the dispatcher chose, with side effects sandboxed.

Record, search and note point at fake sinks so the gate never writes his real
records or spends search credit. ask_self and chat use the local model.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from core import valet

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)[:120]) if detail and not ok else ""))


# --- note: a real write, sandboxed -----------------------------------------
tmp = tempfile.mkdtemp()
notes_path = os.path.join(tmp, "notebook.jsonl")
r = valet.handle_utterance(
    "Please make a note that the A3 was printed for Herman Miller, not for Northwind.",
    notes_path=notes_path)
with open(notes_path, encoding="utf-8") as fh:
    notes_text = fh.read()
check("a note request stores and confirms",
      r.startswith("Noted") and "Herman Miller" in notes_text, r)

# --- record: stored, not chatted -------------------------------------------
stored = []


def fake_store(text, kind="note"):
    stored.append((kind, text))


r = valet.handle_utterance("I had four eggs and an ounce of cheese for breakfast.", store=fake_store)
check("a health statement is recorded, not chatted",
      r.startswith("Logged") and any(k == "food" for k, _ in stored), (r, stored))

# --- search: a trimmed query, labelled -------------------------------------
calls = []


def fake_searcher(query):
    calls.append(query)
    return [{"title": "Weather in Columbus", "snippet": "High 9 C, low 2 C, 1 percent chance of rain."}]


r = valet.handle_utterance("What is the weather going to be like in Columbus, Ohio this week?", searcher=fake_searcher)
check("a lookup goes to the web with a trimmed query",
      bool(r) and bool(calls) and "what is" not in calls[0].lower()
      and "not your records" not in r, (r, calls))

# --- ask_self: facts, not invention ----------------------------------------
r = valet.handle_utterance("What model are you running right now?")
check("a question about itself is answered from facts, no DeepSeek claim",
      bool(r) and "deepseek" not in r.lower(), r)

# --- chat: a greeting is chat ----------------------------------------------
r = valet.handle_utterance("good morning")
check("a greeting is chat", bool(r), r)

# --- integration: a question about the valet is not filed as his record ----
stored2 = []


def fake_store2(text, kind="note"):
    stored2.append((kind, text))


r = valet.handle_utterance("How are you feeling today?", store=fake_store2)
check("a question about the valet is not filed as his record", not stored2, (r, stored2))

# --- integration: a body question with nothing to record goes to recall -----
stored3 = []


def fake_store3(text, kind="note"):
    stored3.append((kind, text))


r = valet.handle_utterance("What did I eat today?", store=fake_store3)
check("a body question with nothing to record is answered, not filed",
      not stored3 and bool(r) and not r.startswith("Logged"), (r, stored3))

# --- D1/D2: the search query is scrubbed, and an empty query never leaves ---
scrubbed = valet._scrub_query(
    "good nootropic stack for age 56 energy and alertness in my age of 56 years")
check("a search query drops age phrases and possessives",
      "age" not in scrubbed and "56" not in scrubbed and "my" not in scrubbed, scrubbed)

calls2 = []


def fake_searcher2(query):
    calls2.append(query)
    return [{"title": "x", "snippet": "y"}]


r = valet._do_search("", searcher=fake_searcher2)
check("an empty search query does not reach the web",
      not calls2 and "no search terms" in r.lower(), (r, calls2))

# --- C15: with the model down, recall quotes the record verbatim ------------
_orig_ask = valet._ask
_orig_entries = valet._wellness_entries
_orig_lake = valet._fetch_lake_snippets
_orig_convo = valet._conversation_pieces
_orig_standing = valet._standing_context
import core.notebook as _nb_for_valet
_orig_nb_recall = _nb_for_valet.recall
valet._ask = lambda messages, max_tokens=140, temperature=0.7: valet.MODEL_DOWN
valet._wellness_entries = lambda: []
valet._conversation_pieces = lambda text: []
valet._standing_context = lambda: []
valet._fetch_lake_snippets = lambda query, n=2: [
    "Tony asked about the warehouse kit and was told the labels print at "
    "the pack station, two per crate."]
_nb_for_valet.recall = lambda query, limit=5: []
r = valet._do_recall("What did I tell Tony about the warehouse kit?")
check("with the model down, recall quotes the record verbatim",
      r.startswith("From your records") and "warehouse kit" in r
      and "pack station" in r and "\u201c" in r, r)
valet._ask = _orig_ask
valet._wellness_entries = _orig_entries
valet._fetch_lake_snippets = _orig_lake
_nb_for_valet.recall = _orig_nb_recall

# --- C16: a weak lake or an advice request falls back to the web -------------
valet._ask = lambda messages, max_tokens=140, temperature=0.7: valet.MODEL_DOWN
valet._wellness_entries = lambda: []
valet._fetch_lake_snippets = lambda query, n=2: []
_nb_for_valet.recall = lambda query, limit=5: []
_orig_web_results = valet._web_results_for
valet._web_results_for = lambda query: [
    {"title": "Stack Advice",
     "snippet": "A common focus stack pairs caffeine with theanine."}]
r = valet._do_recall("Find me a good nootropic stack for focus")
check("advice with a weak lake goes to the web and is labelled",
      "From the web" in r and "caffeine" in r, r)
check("advice is recognised as advice",
      valet._wants_advice("find me a good nootropic stack")
      and not valet._wants_advice("my bloodwork was good in march"), "")
valet._web_results_for = _orig_web_results
valet._ask = _orig_ask
valet._wellness_entries = _orig_entries
valet._fetch_lake_snippets = _orig_lake
valet._standing_context = _orig_standing
valet._conversation_pieces = _orig_convo
_nb_for_valet.recall = _orig_nb_recall

# --- C18: the exchange is summarised and written back to the lake ------------
import lake_utils as _lake_for_valet
_orig_store = _lake_for_valet.store_conversation_summary
_stored = []
_lake_for_valet.store_conversation_summary = lambda s: _stored.append(s)


def _answerer_or_summariser(messages, max_tokens=90, temperature=0.2):
    content = str((messages or [{}])[-1].get("content", ""))
    if content.startswith("Summarise the following exchange"):
        return "He asked about the warehouse kit and got the pack-station answer."
    return "You told Tony the labels print at the pack station."


valet._ask = _answerer_or_summariser
valet._wellness_entries = lambda: []
valet._conversation_pieces = lambda text: []
valet._fetch_lake_snippets = lambda query, n=2: [
    "Tony asked about the warehouse kit and was told the labels print at "
    "the pack station, two per crate."]
_nb_for_valet.recall = lambda query, limit=5: []
r = valet._do_recall("What did I tell Tony about the warehouse kit?")
check("the exchange is summarised and written back",
      bool(_stored) and "warehouse" in _stored[0].lower(), (r, _stored))
valet._summarise_exchange(
    "q", "I can only go by what is in your records, sir, and I cannot find "
         "that figure in them.")
check("a refusal is not stored as a summary", len(_stored) == 1, _stored)
_lake_for_valet.store_conversation_summary = _orig_store
valet._ask = _orig_ask
valet._wellness_entries = _orig_entries
valet._fetch_lake_snippets = _orig_lake
valet._conversation_pieces = _orig_convo
_nb_for_valet.recall = _orig_nb_recall

# --- C19: the graph is offered on a personal question, never otherwise -------
_orig_graph = valet._graph_context
_fired = []
valet._graph_context = lambda text: (
    (_fired.append(text) or
     "Supplement routine: creatine daily, rhodiola in the mornings.")
    if valet._is_personal(text) else "")
valet._ask = lambda messages, max_tokens=140, temperature=0.7: (
    "From the personal knowledge graph: creatine daily, rhodiola mornings.")
valet._wellness_entries = lambda: []
valet._conversation_pieces = lambda text: []
valet._fetch_lake_snippets = lambda query, n=2: []
_nb_for_valet.recall = lambda query, limit=5: []
r = valet._do_recall("What do you know about my supplement routine?")
check("the personal graph is offered on a personal question",
      "graph" in r.lower() and bool(_fired), r)
_fired.clear()
valet._do_recall("What did I tell Tony about the warehouse kit?")
check("the graph is not offered on a question about his records",
      not _fired, _fired)
valet._graph_context = _orig_graph
valet._ask = _orig_ask
valet._wellness_entries = _orig_entries
valet._fetch_lake_snippets = _orig_lake
valet._conversation_pieces = _orig_convo
_nb_for_valet.recall = _orig_nb_recall

# --- C20: the module standing context rides on every model-built prompt -----
_orig_standing = valet._standing_context
valet._standing_context = lambda: [
    "Never run safety checks on him.",
    "Things he has told you recently, in his own words."]
_captured = {}


def _capture_ask(messages, max_tokens=140, temperature=0.7):
    _captured["systems"] = [str(m.get("content", "")) for m in messages
                            if m.get("role") == "system"]
    return "Understood, sir."


_orig_summ = valet._summarise_exchange
valet._summarise_exchange = lambda *a, **k: None
valet._ask = _capture_ask
valet._wellness_entries = lambda: []
valet._conversation_pieces = lambda text: []
valet._fetch_lake_snippets = lambda query, n=2: []
_nb_for_valet.recall = lambda query, limit=5: []
valet._graph_context = lambda text: ""
valet._do_ask_self("What supplement rules do you follow for me?")
check("ask_self carries the standing context",
      any("Never run safety checks" in s for s in _captured["systems"]),
      _captured["systems"])
valet._do_chat("Good morning.")
check("chat carries the standing context",
      any("Never run safety checks" in s for s in _captured["systems"]),
      _captured["systems"])
valet._do_recall("What did I tell Tony about the warehouse kit?")
check("recall carries the standing context",
      any("Never run safety checks" in s for s in _captured["systems"]),
      _captured["systems"])
valet._standing_context = _orig_standing
valet._summarise_exchange = _orig_summ
valet._ask = _orig_ask
valet._graph_context = _orig_graph
valet._wellness_entries = _orig_entries
valet._fetch_lake_snippets = _orig_lake
valet._conversation_pieces = _orig_convo
_nb_for_valet.recall = _orig_nb_recall

# --- the voice: one shared line on every model-built prompt -------------------
_voiced = {}


def _voice_capture(messages, max_tokens=140, temperature=0.7):
    _voiced["systems"] = [str(m.get("content", "")) for m in messages
                          if m.get("role") == "system"]
    return "Very good, sir."


valet._ask = _voice_capture
valet._wellness_entries = lambda: []
valet._conversation_pieces = lambda text: []
valet._fetch_lake_snippets = lambda query, n=2: []
valet._standing_context = lambda: []
_nb_for_valet.recall = lambda query, limit=5: []
valet._graph_context = lambda text: ""
valet._do_chat("Good morning.")
check("chat carries the voice line",
      any(valet.VOICE_LINE[:40] in s for s in _voiced["systems"]),
      _voiced["systems"])
valet._do_ask_self("What can you do?")
check("ask_self carries the voice line",
      any(valet.VOICE_LINE[:40] in s for s in _voiced["systems"]),
      _voiced["systems"])
_orig_manual = valet._manual_lookup
_orig_web_voice = valet._web_results_for
valet._web_results_for = lambda query: []
valet._summarise_exchange = lambda *a, **k: None
valet._do_recall("What did I tell Tony about the warehouse kit?")
check("recall carries the voice line",
      any(valet.VOICE_LINE[:40] in s for s in _voiced["systems"]),
      _voiced["systems"])
valet._ask = _orig_ask
valet._summarise_exchange = _orig_summ
valet._web_results_for = _orig_web_voice
valet._wellness_entries = _orig_entries
valet._fetch_lake_snippets = _orig_lake
valet._standing_context = _orig_standing
valet._conversation_pieces = _orig_convo
_nb_for_valet.recall = _orig_nb_recall

# --- C4: the trend is arithmetic, no model in the path -----------------------
_model_calls = []


def _forbidden_ask(messages, max_tokens=140, temperature=0.7):
    _model_calls.append(messages)
    raise RuntimeError("the trend must be arithmetic, not model work")


valet._ask = _forbidden_ask
valet._wellness_entries = lambda: [
    ("weight", "2026-12-05 08:00: weight was 240.2 pounds"),
    ("weight", "2026-12-20 08:00: weight was 237.4 pounds")]
valet._conversation_pieces = lambda text: []
valet._fetch_lake_snippets = lambda query, n=2: []
valet._standing_context = lambda: []
_nb_for_valet.recall = lambda query, limit=5: []
valet._graph_context = lambda text: ""
r = valet._do_recall("What is my weight trend this month?")
check("the weight trend is arithmetic with no model call",
      not _model_calls and "trend" in r.lower() and "237.4" in r
      and "240.2" in r, (r, bool(_model_calls)))
r = valet._do_recall("How am I doing?")
check("a general how-am-i question draws the month without a model",
      not _model_calls and bool(r) and "From your own entries" in r, (r, bool(_model_calls)))
valet._wellness_entries = lambda: []
r = valet._do_recall("What is my weight trend this month?")
check("an empty record says plainly there is no trend",
      not _model_calls and "no trend to draw" in r, (r, bool(_model_calls)))
valet._ask = _orig_ask
valet._wellness_entries = _orig_entries
valet._fetch_lake_snippets = _orig_lake
valet._standing_context = _orig_standing
valet._conversation_pieces = _orig_convo
_nb_for_valet.recall = _orig_nb_recall

# --- C12: the operating manual, quoted from the lake --------------------------
valet._ask = lambda messages, max_tokens=140, temperature=0.7: valet.MODEL_DOWN
valet._fetch_lake_snippets = lambda query, n=2: [
    "Configuration Guide: The settings page holds the identity fields and "
    "saves to settings.json on this box."]
_manual_reply = valet._manual_lookup("What does your operating manual say about "
                                     "the settings page?")
check("the manual is quoted verbatim with the model down",
      _manual_reply.startswith("From the operating manual")
      and "settings.json" in _manual_reply, _manual_reply)
valet._fetch_lake_snippets = lambda query, n=2: []
check("a manual question with no section says so plainly",
      "cannot find the relevant section" in
      valet._manual_lookup("What does your operating manual say about the "
                           "laser array?"))
valet._ask = _orig_ask
valet._fetch_lake_snippets = _orig_lake

# --- the weight answer spells out pounds, so TTS does not say "el bees" -----
ans = valet._answer_health({"weight"}, [("weight", "2026-12-21 11:19: weight 237.4 pounds")], "what is my weight")
check("the weight answer spells out pounds", "pounds" in ans and "lb" not in ans, ans)

# --- the names come from the settings file, not from the prompt -------------
ident = valet._identity()
self_name = (ident.get("self_name") or "").strip()
check("identity is read from the settings file", bool(self_name), ident)
line = valet._identity_line()
check("the identity line carries his address and not the valet's name for him",
      bool(self_name) and ("Address him as" in line), line)
if self_name:
    r = valet._do_chat("Good morning, %s." % self_name)
    low = r.lower()
    n = self_name.lower()
    addresses_him = ((", " + n) in low or (n + ",") in low
                     or ("you are " + n) in low or ("you're " + n) in low)
    check("chat does not address him by the valet's own name",
          not addresses_him, r)

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
