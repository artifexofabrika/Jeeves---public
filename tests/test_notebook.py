"""A note is written when "noted" is said, and read back on command."""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from core import notebook

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)) if detail and not ok else ""))


tmp = tempfile.mkdtemp()
path = os.path.join(tmp, "notebook.jsonl")

notebook.note("the A3 was printed for Herman Miller, not Northwind", tag="northwind", path=path)
notebook.note("buy L-theanine and rhodiola", tag="supplements", path=path)
notebook.note("call the mechanic about brakes", tag="car", path=path)


def _lines():
    with open(path, encoding="utf-8") as fh:
        return [l for l in fh if l.strip()]


check("a note is stored as a line", len(_lines()) == 3, len(_lines()))
check("recall finds the note by its words",
      any("Herman Miller" in n["text"] for n in notebook.recall("A3 Northwind", path=path)))
check("recall filters out unrelated notes",
      all("brake" not in n["text"] for n in notebook.recall("supplement", path=path)))
check("a note write is a real line, not a promise",
      notebook.note("one more", path=path)["text"] == "one more" and len(_lines()) == 4)

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
