"""The model may ask for the records, or ask him to clarify.

Before this, the pipeline decided: a fixed retrieval, then either an answer or a
denial. Asked something the first retrieval missed, it said it held nothing while
the record held the answer.

Now the model has two moves of its own, chosen in the same call it already makes:

    LOOKUP: <two to six search words>
    ASK: <one short question>

Both are executed by Python, and anything else is treated as an answer, so a
model that ignores the contract behaves exactly as before. Nothing here trusts the
model with a figure: a lookup hands back the record lines, and the answer is
written from them.
"""
import re

LOOKUP = "LOOKUP:"
ASK = "ASK:"

_CONTRACT = (
    "You have two ways to ask for help, and you use them by replying with one "
    "line and nothing else:\n"
    "  LOOKUP: <two to six search words>   when his own records might hold the answer\n"
    "  ASK: <one short question>           when the question is ambiguous and the "
    "answer depends on which he means\n"
    "Otherwise answer directly, in one or two sentences. Never state a figure that "
    "is not in what you were given. Never claim a capability this machine lacks."
)


def prompt_with_contract(question, rules=""):
    """The prompt the model sees when it may ask for help."""
    head = (rules + "\n\n") if rules else ""
    return head + _CONTRACT + "\n\nQuestion: " + (question or "")


def _words(text):
    return " ".join((text or "").split())[:200]


def escalate(reply, question, ask=None, lookup=None):
    """Act on the model's request. Returns (text to say, was_escalated).

    ask(question) -> reply text; lookup(query) -> list of record lines.
    Both are injectable so this can be tested without a model or a lake.
    """
    if ask is None:
        try:
            from core.llm import ask_llm as ask
        except Exception:  # noqa: BLE001 - this tree keeps ask_llm elsewhere
            return (reply or ""), False
    if lookup is None:
        import lake_utils
        def lookup(query):
            docs, _ = lake_utils.query_lake(query, n=4)
            return docs or []

    text = (reply or "").strip()
    upper = text.upper()

    if upper.startswith(LOOKUP):
        query = _words(text.split(":", 1)[1])
        if not query:
            return (reply or ""), False
        try:
            lines = lookup(query) or []
        except Exception:  # noqa: BLE001 - a failed lookup is not an answer
            lines = []
        if not lines:
            return ("I looked in your records for %s and found nothing, sir." % query), True
        context = "\n\n".join(str(x)[:600] for x in lines[:4])
        wrote = (ask("Using ONLY these lines from his records, answer in one short sentence. "
                     "Quote any figure exactly as written, with its unit. If they do not "
                     "answer it, say plainly that the records do not hold it.\n\n"
                     "RECORDS:\n" + context + "\n\nQuestion: " + (question or "")) or "").strip()
        return (wrote or "I found lines in your records but could not read an answer from "
                         "them, sir."), True

    if upper.startswith(ASK):
        question_out = _words(text.split(":", 1)[1]).rstrip()
        if not question_out:
            return (reply or ""), False
        if not question_out.endswith("?"):
            question_out += "?"
        return question_out, True

    return text, False
