"""Wellness module: the health record.

Skeleton stage: owns the count and the brief, while the add/retrieve handlers
still live in the chat router. Moving them here is step two of the migration.
"""
import datetime

from modules import Module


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


MODULE = Wellness()
