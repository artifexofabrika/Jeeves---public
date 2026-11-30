"""Module loader for Jeeves.

Each subpackage under modules/ exposes a single instance named MODULE in its
module.py. The loader discovers them, and nothing else in the core needs to
know what any of them do.
"""
import importlib
import os


class Module:
    """The contract. Override what you need; do nothing and you are inert."""

    id = ""
    label = ""
    icon = "\u2022"
    order = 100
    path = ""

    def register(self, app):
        """Attach this module's blueprint, if it has one."""
        return None

    def capabilities(self):
        """One sentence: what this module holds or does. Feeds self-knowledge."""
        return ""

    def brief(self):
        """One clause for the greeting brief, or empty. Must be true or absent."""
        return ""

    def handle(self, text):
        """Return a reply to claim the message, or None to pass it on."""
        return None


def load_modules(log=None):
    """Import every modules/<name>/module.py and return the MODULE instances.

    A module that fails to import is skipped and reported, never fatal: one
    broken add-on must not stop the valet from starting.
    """
    found = []
    here = os.path.dirname(os.path.abspath(__file__))
    for entry in sorted(os.listdir(here)):
        path = os.path.join(here, entry)
        if entry.startswith("_") or not os.path.isdir(path):
            continue
        if not os.path.exists(os.path.join(path, "module.py")):
            continue
        try:
            mod = importlib.import_module(f"modules.{entry}.module")
            instance = getattr(mod, "MODULE")
            found.append(instance)
        except Exception as exc:  # noqa: BLE001 - isolation is the point
            if log:
                log(f"module '{entry}' failed to load: {exc}")
    return found


def capabilities_text(modules):
    """Compose the self-knowledge lines from whatever actually loaded."""
    lines = []
    for m in modules:
        try:
            cap = (m.capabilities() or "").strip()
        except Exception:
            cap = ""
        if cap:
            lines.append(f"- {cap}")
    return "\n".join(lines)


def brief_text(modules):
    """Compose the greeting brief from modules that have something to report."""
    parts = []
    for m in modules:
        try:
            b = (m.brief() or "").strip()
        except Exception:
            b = ""
        if b:
            parts.append(b)
    return " ".join(parts)
