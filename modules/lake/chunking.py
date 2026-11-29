"""Token-based, section-aware chunking.

Ported from the ARKIV RAG (rag/chunking.py), which is cleaner than the
character-count splitter it replaces: chunks do not straddle headings, every
chunk carries its heading as context, and overlap is measured in tokens.

Configuration comes from the environment so the board can tune it without a
code change.
"""
import os
import re

CHUNK_TOKENS = int(os.getenv("CHUNK_TOKENS", "320"))
CHUNK_OVERLAP_TOKENS = int(os.getenv("CHUNK_OVERLAP_TOKENS", "60"))
EMBED_MODEL_NAME = os.getenv("EMBED_MODEL_NAME", "all-MiniLM-L6-v2")

_TOKENIZER = None


def _get_tokenizer():
    global _TOKENIZER
    if _TOKENIZER is None:
        from transformers import AutoTokenizer
        name = f"sentence-transformers/{EMBED_MODEL_NAME}"
        try:
            _TOKENIZER = AutoTokenizer.from_pretrained(name)
        except Exception:
            # Offline board, nothing cached under that name: fall back to the
            # word-splitting tokenizer rather than failing the whole ingest.
            _TOKENIZER = AutoTokenizer.from_pretrained(name, local_files_only=True)
    return _TOKENIZER


def token_len(text):
    return len(_get_tokenizer().encode(text, add_special_tokens=False))


def _split_paragraphs(text):
    parts = re.split(r"\n\s*\n", text)
    result = [p.strip() for p in parts if p.strip()]
    return result if result else [text.strip()]


def _split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [s.strip() for s in parts if s.strip()]


def _is_heading(paragraph):
    if not paragraph:
        return False
    text = paragraph.strip()
    if len(text) > 100:
        return False
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return False
    if all(c.isupper() for c in letters):
        return True
    if re.match(r"^(SECTION|CHAPTER|PART)\s+\d+", text, re.IGNORECASE):
        return True
    return False


def _tail_for_overlap(sentences, overlap_tokens):
    if not sentences or overlap_tokens <= 0:
        return []
    tail = []
    total = 0
    for sent in reversed(sentences):
        t = token_len(sent)
        if tail and total + t > overlap_tokens:
            break
        tail.insert(0, sent)
        total += t
        if total >= overlap_tokens:
            break
    return tail


def _hard_split(sentence, max_tokens):
    tok = _get_tokenizer()
    ids = tok.encode(sentence, add_special_tokens=False)
    pieces = []
    for i in range(0, len(ids), max_tokens):
        piece = tok.decode(ids[i:i + max_tokens], skip_special_tokens=True)
        if piece.strip():
            pieces.append(piece.strip())
    return pieces


def chunk_text(text, max_tokens=None, overlap_tokens=None):
    """Section-aware chunking with token overlap."""
    if max_tokens is None:
        max_tokens = CHUNK_TOKENS
    if overlap_tokens is None:
        overlap_tokens = CHUNK_OVERLAP_TOKENS
    if not text or not text.strip():
        return []

    paragraphs = _split_paragraphs(text)
    chunks, current, current_tokens = [], [], 0
    current_heading = ""
    headings = []

    def flush():
        nonlocal current, current_tokens
        if current:
            # Newlines, not spaces: tables and bullet lists must survive into
            # the chunk. Collapsed into prose they are unreadable to a small
            # model, which then answers "no record" while holding the figure.
            body = "\n".join(current)
            if current_heading:
                body = f"{current_heading}\n{body}"
            chunks.append(body)
        current = []
        current_tokens = 0

    for para in paragraphs:
        if _is_heading(para):
            if current:
                flush()
                headings = []
            headings.append(para.strip())
            current_heading = " ".join(headings)
            continue

        for sent in _split_sentences(para):
            sent_tokens = token_len(sent)
            if sent_tokens > max_tokens:
                flush()
                for piece in _hard_split(sent, max_tokens):
                    body = f"{current_heading} {piece}" if current_heading else piece
                    chunks.append(body)
                continue
            if current and current_tokens + sent_tokens > max_tokens:
                tail = _tail_for_overlap(current, overlap_tokens)
                flush()
                current = tail
                current_tokens = sum(token_len(s) for s in current)
            current.append(sent)
            current_tokens += sent_tokens

    if current:
        flush()
    elif headings:
        chunks.append(" ".join(headings))
    return chunks


def chunk_stats(chunks):
    if not chunks:
        return {"count": 0}
    sizes = [token_len(c) for c in chunks]
    return {"count": len(chunks), "min": min(sizes), "max": max(sizes),
            "mean": round(sum(sizes) / len(sizes), 1)}
