"""Hybrid retrieval: semantic plus keyword, fused by reciprocal rank.

Ported from the ARKIV RAG (rag/retrieve.py). Semantic search alone smooths
away proper nouns, figures and dates, which is exactly what a valet is asked
for ("what did the bloodwork say in March"). Keyword overlap catches those.

No new dependency: Chroma does the embedding, and the scoring is arithmetic.
"""
import os
import re

SEMANTIC_CANDIDATES = int(os.getenv("SEMANTIC_CANDIDATES", "12"))
KEYWORD_CANDIDATES = int(os.getenv("KEYWORD_CANDIDATES", "12"))
RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "5"))
RRF_K = 60

# Source authority. Retrieval ranks by relevance; this says which of two
# equally relevant sources is the one to trust. The handoff supersedes the
# export where they disagree, so it is weighted above it — structurally, rather
# than hoping the model obeys an instruction.
AUTHORITY = {
    "health-handoff-current": 1.25,
    "health-data-export": 1.0,
}

_STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "is", "are",
    "was", "were", "be", "been", "being", "with", "by", "at", "as", "it", "its",
    "this", "that", "these", "those", "from", "into", "but", "not", "no", "do",
    "does", "did", "how", "what", "when", "where", "who", "why", "which", "i",
    "we", "you", "they", "he", "she", "my", "me", "your",
}


def _tokenize(text):
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return [w for w in words if w not in _STOPWORDS and len(w) > 1]


def _collection(name="memory_lake"):
    import lake_utils
    return lake_utils.lake_collection(name)


def _semantic(query, n, where=None):
    col = _collection()
    kwargs = {"query_texts": [query], "n_results": n,
              "include": ["documents", "metadatas", "distances"]}
    if where:
        kwargs["where"] = where
    try:
        res = col.query(**kwargs)
    except Exception:
        return []
    docs = (res.get("documents") or [[]])[0]
    metas = (res.get("metadatas") or [[]])[0]
    return [{"doc": d, "meta": m} for d, m in zip(docs, metas) if d]


def _keyword(query, n, where=None):
    col = _collection()
    kwargs = {"include": ["documents", "metadatas"]}
    if where:
        kwargs["where"] = where
    try:
        data = col.get(**kwargs)
    except Exception:
        return []
    terms = set(_tokenize(query))
    if not terms:
        return []
    scored = []
    for doc, meta in zip(data.get("documents") or [], data.get("metadatas") or []):
        if not doc:
            continue
        overlap = len(terms & set(_tokenize(doc)))
        if overlap:
            scored.append({"doc": doc, "meta": meta, "hits": overlap})
    scored.sort(key=lambda x: -x["hits"])
    return [{"doc": s["doc"], "meta": s["meta"]} for s in scored[:n]]


def _fuse(rankings, k=RRF_K):
    fused = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking):
            meta = item.get("meta") or {}
            key = (meta.get("source") or "", meta.get("chunk_id"),
                   meta.get("date") or "", item["doc"][:80])
            entry = fused.setdefault(key, {"doc": item["doc"], "meta": meta, "score": 0.0})
            entry["score"] += 1.0 / (k + rank + 1)
    for entry in fused.values():
        source = (entry.get("meta") or {}).get("source") or ""
        entry["score"] *= AUTHORITY.get(source, 1.0)
    return sorted(fused.values(), key=lambda x: -x["score"])


CHAT_LOG_FILENAMES = {"chat_log.txt"}


def _is_chat(item):
    """True for something he said, as opposed to something recorded about him."""
    meta = item.get("meta") or {}
    return meta.get("filename") in CHAT_LOG_FILENAMES or meta.get("source") == "chat_log"


def retrieve(query, top_k=None, where=None):
    """Best chunks for a query, from both rankings, records before questions.

    A question stored alongside the records matches itself better than any fact
    does, which is how "how much do I weigh" came back as his own earlier
    questions and the answer was "I have nothing to add". Chat log chunks are
    dropped here; if that empties the result the search is widened once rather
    than answered from the chat log.
    """
    if top_k is None:
        top_k = RETRIEVAL_TOP_K
    semantic = [r for r in _semantic(query, SEMANTIC_CANDIDATES, where) if not _is_chat(r)]
    keyword = [r for r in _keyword(query, KEYWORD_CANDIDATES, where) if not _is_chat(r)]
    hits = _fuse([semantic, keyword])[:top_k]
    if not hits:
        semantic = [r for r in _semantic(query, SEMANTIC_CANDIDATES * 4, where)
                    if not _is_chat(r)]
        hits = _fuse([semantic, keyword])[:top_k]
    return hits


def format_context(results):
    parts = []
    for r in results:
        src = (r.get("meta") or {}).get("source", "unknown")
        parts.append(f"Source: {src}\n{r['doc']}")
    return "\n\n".join(parts)
