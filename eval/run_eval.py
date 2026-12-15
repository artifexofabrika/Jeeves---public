"""Amanuensis eval harness: recall@k over the frozen pipeline.

One command, one report, one number:

    ~/jeeves-env/bin/python3 eval/run_eval.py

Reads the eval set from the appliance's state directory, not from the repo,
because the set is his health data. Runs every question through
modules.lake.retrieve.retrieve against the live lake index, read-only, and
writes eval/report.md with the recall figures and the frozen parameters.

The report carries ids and counts only: no question, answer or passage text.
"""
import argparse
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
if REPO not in sys.path:
    sys.path.insert(0, REPO)

DEFAULT_SET = os.path.join(os.path.expanduser("~"), ".jeeves", "eval", "questions.jsonl")
DEFAULT_REPORT = os.path.join(HERE, "report.md")


def load_questions(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def chunk_name(meta):
    meta = meta or {}
    return meta.get("source") or meta.get("filename") or "?"


def is_hit(hit, question):
    """A retrieved chunk answers the question when it carries the passage and
    comes from the named document. Ten passages sit in two overlapping chunks of
    the same document; either chunk counts."""
    return (chunk_name(hit.get("meta")) == question["document"]
            and question["passage"] in (hit.get("doc") or ""))


def index_counts():
    import chromadb
    import config
    client = chromadb.PersistentClient(path=config.LAKE_INDEX_PATH)
    return {c.name: c.count() for c in client.list_collections()}


def main():
    ap = argparse.ArgumentParser(description="Amanuensis eval harness (recall@k).")
    ap.add_argument("--questions", default=os.environ.get("EVAL_SET", DEFAULT_SET))
    ap.add_argument("--report", default=DEFAULT_REPORT)
    ap.add_argument("--k", default="2,5", help="comma separated k values")
    args = ap.parse_args()
    ks = [int(x) for x in args.k.split(",") if x.strip()]

    from modules.lake import retrieve as ret

    questions = load_questions(args.questions)
    counts = index_counts()

    hits = {}
    for q in questions:
        hits[q["id"]] = ret.retrieve(q["question"], top_k=max(ks))

    n = len(questions)
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M %Z").strip()

    lines = []
    lines.append("# Eval report")
    lines.append("")
    lines.append("Run: %s" % now)
    lines.append("Questions: %d (verified true: %d), read from %s" % (
        n, sum(1 for q in questions if q.get("verified") is True), args.questions))
    lines.append("Index at run time: " + ", ".join(
        "%s %d" % (name, cnt) for name, cnt in sorted(counts.items())))
    lines.append("Command: ~/jeeves-env/bin/python3 eval/run_eval.py")
    lines.append("")
    lines.append("## Recall@k, frozen pipeline")
    lines.append("")
    lines.append("| k | recall | questions answered | misses |")
    lines.append("|---|---|---|---|")
    misses = {}
    for k in ks:
        ok = [q["id"] for q in questions if any(is_hit(h, q) for h in hits[q["id"]][:k])]
        bad = [q["id"] for q in questions if q["id"] not in set(ok)]
        misses[k] = bad
        lines.append("| %d | %.3f | %d / %d | %d |" % (k, len(ok) / n, len(ok), n, len(bad)))
    lines.append("")
    lines.append("k=2 is what the chat path shows the model: jeeves_web.py calls "
                 "query_lake(n=2), lake_utils turns that into retrieve(top_k=3), and the "
                 "first 2 chunks are kept.")
    lines.append("k=5 is RETRIEVAL_TOP_K, the retriever default.")
    lines.append("")
    for k in ks:
        lines.append("Misses at k=%d (ids only): %s" % (k, " ".join(misses[k]) or "none"))
    lines.append("")
    lines.append("## Frozen parameters")
    lines.append("")
    lines.append("- Chunking: 320 tokens, 60 tokens of overlap, all-MiniLM-L6-v2 "
                 "(modules/lake/chunking.py defaults; the index was built 2026-11-29).")
    lines.append("- Retrieval: SEMANTIC_CANDIDATES %d, KEYWORD_CANDIDATES %d, RRF_K %d, "
                 "RETRIEVAL_TOP_K %d, authority weight health-handoff-current %.2f." % (
                     ret.SEMANTIC_CANDIDATES, ret.KEYWORD_CANDIDATES, ret.RRF_K,
                     ret.RETRIEVAL_TOP_K, ret.AUTHORITY.get("health-handoff-current", 1.0)))
    lines.append("- Chat path: top 2 shown of the 3 requested.")
    lines.append("- LLM (not exercised by recall): qwen2.5-3b-instruct Q4_K_M, context 2048.")
    lines.append("- Match rule: a retrieved chunk is a hit when its text contains the "
                 "passage and its source or filename equals the question's document. "
                 "Ten passages sit in two overlapping chunks of one document; either counts.")
    lines.append("- Not measured here: faithfulness and answer correctness. They come "
                 "after recall@k, per the spec.")
    lines.append("")

    with open(args.report, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))

    print("wrote %s" % args.report)
    for k in ks:
        print("recall@%d = %.3f (%d/%d)" % (k, (n - len(misses[k])) / n, n - len(misses[k]), n))


if __name__ == "__main__":
    main()
