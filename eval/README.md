# Eval set

Draft, awaiting the owner's verification. Nothing in it is verified yet.

## Files

- `questions.jsonl` — one question per line. Fields: `id`, `question`, `answer`,
  `document`, `passage`, `verified`.
- `corpus/` — 114 documents, the ARKIV demo corpus, copied from
  `/home/jeeves/arkiv/demo_corpus` on the Jetson (504 KB). It is the only corpus of
  client-shaped documents on the board.

## The verification mark

`verified` is `false` on every entry. The coder did not write a mark it was not
given. An entry joins the eval set when the owner sets `verified` to `true`; if he
corrects the question, the answer or the passage first, the corrected entry is the
one he marks.

The questions were drafted from the documents by the coder. The spec says
model-generated questions are not acceptable, and the mark is where that rule is
enforced: an unmarked entry is a candidate, not part of the set.

## How the passages were checked

Every `passage` is an exact substring of the named document in `corpus/`, checked
by script, and every `id` is unique. The check is a substring test only; it does
not prove the answer is right, which is what the human mark is for.

## Open decisions for the owner

1. The corpus. The lake index holds his own records (health export, handoff,
   wellness log, chat log) and no client-shaped document, so the harness cannot
   measure this set against the live index as it stands. Either the eval corpus is
   indexed into a separate eval index built by the harness with the same chunker
   and embedding model, or the owner names a different corpus and the set is
   rebuilt from it.
2. The frozen parameters the report must name (H7). `modules/lake/chunking.py` is
   320 tokens with 60 overlap and `all-MiniLM-L6-v2`; `lake_ingest.py` still
   carries a 500-character, 50-overlap splitter. `NEXT-SESSION-PROMPT.md` and the
   shared thread describe the stack as 500 characters with 50 overlap. The
   documents in the index carry `chunk_id`, which only the module.py upload path
   writes, and their lengths exceed 500 characters, so the token chunker made
   them. The record and the code disagree; the owner should say which is the
   frozen description.
