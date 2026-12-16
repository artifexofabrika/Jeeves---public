"""Amanuensis eval harness: recall@k, faithfulness, answer correctness.

One command, one report, one number:

    ~/jeeves-env/bin/python3 eval/run_eval.py

Reads the eval set from the appliance's state directory, not from the repo,
because the set is his health data. Runs every question through the frozen
pipeline against the live lake index, read-only: modules.lake.retrieve.retrieve
for retrieval, then the local llama-server for the answer, with the same two
chunks the chat path shows the model. Writes the report to ~/.jeeves/eval/report.md,
outside the repo, so a run leaves the tree clean.

The report carries ids and counts only: no question, answer or passage text.
"""
import argparse
import datetime
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
if REPO not in sys.path:
    sys.path.insert(0, REPO)

DEFAULT_SET = os.path.join(os.path.expanduser("~"), ".jeeves", "eval", "questions.jsonl")
DEFAULT_REPORT = os.path.join(os.path.expanduser("~"), ".jeeves", "eval", "report.md")
LLM_URL = "http://127.0.0.1:8080/v1/chat/completions"

# The instruction jeeves_web.py gives the model when records are shown (mirrored,
# not imported, so the harness does not depend on the web app).
INSTRUCTION = (
    "Using ONLY the records below, answer the question. If a figure, date, dose or unit "
    "appears in them, quote it exactly and do not round it. Never reply that you have no "
    "record when records are shown below. Where two records disagree, prefer the one whose "
    "source is named health-handoff-current. Answer only what was asked: do not add adjacent "
    "facts, other readings, or advice that the question did not call for. If the things he has "
    "told you recently conflict with the records, his recent statement is the newer evidence "
    "and wins. Only if the records genuinely lack the answer, say so plainly. One or two "
    "sentences, warm but factual."
)

STOP = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "is", "are", "was", "were",
    "be", "been", "being", "with", "by", "at", "as", "it", "its", "this", "that", "these",
    "those", "from", "into", "but", "not", "no", "do", "does", "did", "about", "over",
    "during", "per", "he", "she", "his", "her", "you", "your", "they", "them", "their",
    "then", "than", "so", "if", "when", "what", "which", "who", "how", "there", "here",
}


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


def key_tokens(text):
    return {t for t in re.findall(r"[a-z0-9]+", (text or "").lower())
            if t not in STOP and (len(t) > 1 or t.isdigit())}


def answer_token_recall(gold, answer):
    want = key_tokens(gold)
    if not want:
        return 1.0
    return len(want & key_tokens(answer)) / len(want)


def ask_model(question_text, context, timeout=120):
    """One answer from the local llama-server at temperature 0, with the same
    instruction and the same two chunks the chat path gives the model."""
    import requests
    prompt = "%s\n\n%s\n\nUser question: %s" % (INSTRUCTION, context, question_text)
    resp = requests.post(LLM_URL, json={
        "model": "llama",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "max_tokens": 120,
    }, timeout=timeout)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def index_counts():
    import chromadb
    import config
    client = chromadb.PersistentClient(path=config.LAKE_INDEX_PATH)
    return {c.name: c.count() for c in client.list_collections()}


def main():
    ap = argparse.ArgumentParser(description="Amanuensis eval harness.")
    ap.add_argument("--questions", default=os.environ.get("EVAL_SET", DEFAULT_SET))
    ap.add_argument("--report", default=DEFAULT_REPORT)
    ap.add_argument("--k", default="2,5", help="comma separated k values for recall")
    ap.add_argument("--no-answers", action="store_true",
                    help="recall only; do not call the model")
    ap.add_argument("--limit", type=int, default=0, help="first N questions only (smoke test)")
    args = ap.parse_args()
    ks = [int(x) for x in args.k.split(",") if x.strip()]

    from modules.lake import retrieve as ret
    from jeeves_web import _unsupported_figures

    questions = load_questions(args.questions)
    if args.limit:
        questions = questions[:args.limit]
    counts = index_counts()
    n = len(questions)

    hits = {}
    for q in questions:
        hits[q["id"]] = ret.retrieve(q["question"], top_k=max(ks))

    lines = []
    lines.append("# Eval report")
    lines.append("")
    lines.append("Run: %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    lines.append("Questions: %d (verified true: %d), read from %s" % (
        n, sum(1 for q in questions if q.get("verified") is True), args.questions))
    lines.append("Index at run time: " + ", ".join(
        "%s %d" % (name, cnt) for name, cnt in sorted(counts.items())))
    lines.append("Command: ~/jeeves-env/bin/python3 eval/run_eval.py")
    lines.append("")

    lines.append("## 1. Recall@k, frozen pipeline")
    lines.append("")
    lines.append("| k | recall | questions answered | misses |")
    lines.append("|---|---|---|---|")
    misses = {}
    for k in ks:
        ok = [q["id"] for q in questions if any(is_hit(h, q) for h in hits[q["id"]][:k])]
        ok_set = set(ok)
        bad = [q["id"] for q in questions if q["id"] not in ok_set]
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

    if not args.no_answers:
        started = time.time()
        faithful, unfaithful = 0, []
        recalls = []
        full = 0
        below = []
        for q in questions:
            ctx = "\n\n".join(h["doc"] for h in hits[q["id"]][:2])
            try:
                answer = ask_model(q["question"], ctx)
            except Exception as exc:
                answer = ""
                unfaithful.append(q["id"])
                below.append(q["id"])
                recalls.append(0.0)
                lines.append("Model call failed for %s: %s" % (q["id"], exc))
                continue
            bad_figs = _unsupported_figures(answer, ctx, q["question"])
            if bad_figs:
                unfaithful.append(q["id"])
            else:
                faithful += 1
            r = answer_token_recall(q["answer"], answer)
            recalls.append(r)
            if r >= 1.0:
                full += 1
            else:
                below.append(q["id"])
        elapsed = time.time() - started
        lines.append("## 2. Faithfulness")
        lines.append("")
        lines.append("Every figure in the answer appears in the two chunks shown to the "
                     "model (jeeves_web._unsupported_figures, the same check the live path "
                     "runs on a reply).")
        lines.append("")
        lines.append("- faithful: %d / %d (%.3f)" % (faithful, n, faithful / n))
        lines.append("- unfaithful ids: %s" % (" ".join(unfaithful) or "none"))
        lines.append("")
        lines.append("## 3. Answer correctness")
        lines.append("")
        lines.append("Normalised token recall of the recorded answer in the model's answer: "
                     "the share of the recorded answer's key tokens that appear in the "
                     "model's reply. No judge model; a deterministic comparison.")
        lines.append("")
        mean_recall = sum(recalls) / len(recalls) if recalls else 0.0
        lines.append("- mean token recall: %.3f" % mean_recall)
        lines.append("- answers covering every key token: %d / %d (%.3f)" % (full, n, full / n))
        lines.append("- ids below full coverage: %s" % (" ".join(below) or "none"))
        lines.append("- model time: %.0f s" % elapsed)
        lines.append("")
        lines.append("## 4. Model and prompt settings")
        lines.append("")
        lines.append("- llama-server at %s, qwen2.5-3b-instruct Q4_K_M, context 2048." % LLM_URL)
        lines.append("- temperature 0.0, max_tokens 120.")
        lines.append("- context given to the model: the top 2 chunks, as the chat path does.")
        lines.append("- instruction: the same records instruction jeeves_web.py uses, mirrored "
                     "in eval/run_eval.py.")
        lines.append("- the harness does not run while he is chatting; one llama-server serves "
                     "both, so a concurrent chat would queue behind these calls.")
        lines.append("")

    lines.append("## 5. Frozen parameters")
    lines.append("")
    lines.append("- Chunking: 320 tokens, 60 tokens of overlap, all-MiniLM-L6-v2 "
                 "(modules/lake/chunking.py defaults; the index was built 2026-11-29).")
    lines.append("- Retrieval: SEMANTIC_CANDIDATES %d, KEYWORD_CANDIDATES %d, RRF_K %d, "
                 "RETRIEVAL_TOP_K %d, authority weight health-handoff-current %.2f." % (
                     ret.SEMANTIC_CANDIDATES, ret.KEYWORD_CANDIDATES, ret.RRF_K,
                     ret.RETRIEVAL_TOP_K, ret.AUTHORITY.get("health-handoff-current", 1.0)))
    lines.append("- Chat path: top 2 shown of the 3 requested.")
    lines.append("- Match rule: a retrieved chunk is a hit when its text contains the "
                 "passage and its source or filename equals the question's document. "
                 "Ten passages sit in two overlapping chunks of one document; either counts.")
    lines.append("- Reproducibility: recall@k is deterministic; the answers are greedy "
                 "(temperature 0).")
    lines.append("")

    os.makedirs(os.path.dirname(args.report), exist_ok=True)
    with open(args.report, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")

    print("wrote %s" % args.report)
    for k in ks:
        print("recall@%d = %.3f (%d/%d)" % (k, (n - len(misses[k])) / n, n - len(misses[k]), n))


if __name__ == "__main__":
    main()
