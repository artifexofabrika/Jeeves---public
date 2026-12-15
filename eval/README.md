# Eval set

Questions drawn from the appliance's own records, awaiting the owner's verification mark.

## Files

- `questions.jsonl` — one question per line. Fields: `id`, `question`, `answer`,
  `document`, `passage`, `verified`.
- There is no corpus directory. The documents are the records already in the lake
  index at `/mnt/lake/index`, collection `memory_lake`: `health-export-2026-11`
  (26 chunks), `health-handoff-current` (19 chunks) and `wellness_log.txt`
  (26 entries).

98 questions: 56 from the health export, 22 from the working handoff, 20 from the
wellness log.

## The verification mark

`verified` is `false` on every entry. The coder did not write a mark it was not
given. An entry joins the eval set when the owner sets `verified` to `true`; if he
corrects the question, the answer or the passage first, the corrected entry is the
one he marks.

## How the passages were checked

Every `passage` is an exact substring of a chunk in the lake index whose `source`
(or `filename`) equals the `document` field, checked by script, and every `id` is
unique. The check proves the passage is in the index and nowhere else; it does not
prove the answer is right, which is what the human mark is for.

## What is deliberately not here

- `chat_log.txt` chunks (214) are in the index but retrieval drops them before
  ranking, so a question whose answer sits only in the chat log cannot be recalled.
- `conversation_memory` (95) is a separate collection that `retrieve.py` does not
  query.

## How the harness should reach the index

The questions are about the records in the live lake, so the harness reads that
index and ingests nothing. Reading does not change the running instance, so H8
holds; a copy of `/mnt/lake/index` taken while the service is quiet is the
conservative option if a second reader ever proves troublesome.

## Open decision for the owner: the frozen parameters (H7)

The code says `modules/lake/chunking.py`: 320 tokens, 60 tokens of overlap,
`all-MiniLM-L6-v2`; retrieval top 5, 12 semantic and 12 keyword candidates, RRF
k=60; LLM qwen2.5-3b-instruct Q4_K_M at context 2048. The written record
(`NEXT-SESSION-PROMPT.md`, the shared thread) says 500-character chunks with 50
characters of overlap, which is the legacy `lake_ingest.py` splitter. The chunks
in the index match neither exactly: the largest stored chunk is 469 tokens and
today's chunker cuts it into three pieces. Recommended: freeze what the code does
and correct the written record.
