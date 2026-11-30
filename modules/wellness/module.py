"""Wellness module: the health record.

Skeleton stage: owns the count and the brief, while the add/retrieve handlers
still live in the chat router. Moving them here is step two of the migration.
"""
import datetime
import os

from modules import Module

# Words that mean "this is about my body or my head". Deliberately narrow:
# capturing everything would bury the signal and store small talk forever.
SIGNALS = (
    "stress", "stressed", "exhausted", "tired", "sleep", "insomnia", "woke",
    "pain", "ache", "headache", "migraine", "back", "knee", "shoulder", "hip",
    "mood", "anxious", "anxiety", "depress", "sad", "angry", "frustrat", "overwhelm",
    "ate", "eating", "breakfast", "lunch", "dinner", "meal", "snack", "coffee",
    "drank", "water", "alcohol", "beer", "wine",
    "medication", "medicine", "pill", "dose", "mg", "supplement", "vitamin",
    "doctor", "clinic", "appointment", "sick", "nausea", "dizzy", "fever", "cough",
    "workout", "exercise", "walked", "ran", "gym", "lifted", "weight", "pounds",
    "blood pressure", "glucose", "sugar", "cholesterol",
)


def _col():
    import lake_utils
    return lake_utils.lake_collection("memory_lake")


def counts():
    """(total entries, entries dated today). Truthful zero on any failure."""
    try:
        col = _col()
        docs = col.get(where={"filename": "wellness_log.txt"}).get("documents") or []
    except Exception:
        return (0, 0)
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    total = len([d for d in docs if d])
    today_n = len([d for d in docs if d and today in d])
    return (total, today_n)


class Wellness(Module):
    id = "wellness"
    label = "Health"
    order = 20

    def standing_context(self):
        """Rules that must be present on every turn, not just when retrieved.

        Kept in ~/.jeeves/health-rules.md so he can tune the wording without a
        code change, and outside the repository because it is his.
        """
        path = os.path.expanduser("~/.jeeves/health-rules.md")
        try:
            with open(path) as f:
                text = f.read().strip()
            return text[:4000]
        except OSError:
            return ""

    def capabilities(self):
        return ("wellness entries you log \u2014 food, symptoms, mood, medication, sleep \u2014 "
                "stored on this machine and sent nowhere.")

    def brief(self):
        total, today = counts()
        if total == 0:
            return ""
        if today == 0:
            return f"{total} wellness {'entry' if total == 1 else 'entries'} on file, none logged today."
        return (f"{total} wellness {'entry' if total == 1 else 'entries'} on file, "
                f"{today} logged today.")

    def capture(self, text, reply):
        """Record a passing remark that carries health signal.

        Called after every exchange by the core. Explicit 'add to wellness'
        messages are already stored by their own handler, so they are skipped
        here to avoid double entries.
        """
        low = (text or "").lower()
        if "add to wellness" in low:
            return
        if len(text.strip()) < 15:
            return
        if not any(s in low for s in SIGNALS):
            return
        try:
            import re
            import lake_utils
            clean = re.sub(r"^\s*(jeeves|hey|hi|well|so|and)\b[,\s]+", "", text.strip(),
                           flags=re.IGNORECASE)
            stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            lake_utils.store_wellness_entry(f"{stamp}: {clean}")
        except Exception:
            pass


MODULE = Wellness()
