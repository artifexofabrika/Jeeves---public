# Eval set

The eval set is data, not code. It lives on the appliance, outside the repo:

    /home/jeeves/.jeeves/eval/questions.jsonl    (directory 700, file 600)

The public repo carries the harness and this README. The questions, answers and
passages stay on the board. Owner's ruling, 2026-12-15: the spec's "committed to
the repo" refers to the architecture, not the data. The nightly backup copies
`~/.jeeves`, so the set is covered.

## Contents

98 questions, all `verified` true by the owner on 2026-12-15: 56 from
`health-export-2026-11`, 22 from `health-handoff-current`, 20 from
`wellness_log.txt`. Fields: `id`, `question`, `answer`, `document`, `passage`,
`verified`.

## How the passages were checked

Every passage is an exact substring of at least one chunk in `memory_lake` whose
source or filename equals the document field. Ten passages sit in two chunks each,
because neighbouring chunks overlap: q013 (4, 5), q023 and q024 (10, 11), q025
(11, 12), q032 and q033 (14, 15), q045 (20, 21), q062 (2, 3), q063 and q064
(3, 4). A retrieved chunk is a hit when its text contains the passage and its
source or filename equals the document; either of the two chunks counts.

The check proves where the passage sits; it does not prove the answer is right.
The owner's mark is what makes an entry part of the set.

## What is deliberately not here

- `chat_log.txt` chunks are dropped by retrieval before ranking
  (`modules/lake/retrieve.py`), so a question whose answer sits only in the chat
  log cannot be recalled. The count moves with the conversation; the report states
  it at run time.
- `conversation_memory` is a separate collection that `retrieve.py` does not query.

## The frozen parameters (H7)

- Chunking: 320 tokens, 60 tokens of overlap, all-MiniLM-L6-v2. The index was built
  on 29 November and one chunk (`health-export` chunk_id 11, 469 tokens) is not
  reproducible under the current code; see the ledger.
- Retrieval: 12 semantic candidates, 12 keyword candidates, RRF k=60,
  `RETRIEVAL_TOP_K` 5, authority weight 1.25 for `health-handoff-current`.
- Top-k: there is no single frozen top-k. The harness measures recall@5 (the
  retriever default) and recall@2, which is what the chat path shows the model:
  `jeeves_web.py` calls `query_lake(n=2)`, `lake_utils` turns that into
  `retrieve(top_k=3)`, and the first 2 chunks are kept. The report states both.
- LLM: qwen2.5-3b-instruct Q4_K_M at context 2048.

## How to run

    ~/jeeves-env/bin/python3 eval/run_eval.py

Writes `~/.jeeves/eval/report.md`, outside the repo, so a run leaves the tree clean.
The report carries recall@2 and recall@5, faithfulness, answer correctness, the
missed ids, the frozen parameters and the index counts at run time, and no question,
answer or passage text.

- Faithfulness: every figure in the answer appears in the two chunks shown to the
  model (`jeeves_web._unsupported_figures`, the check the live path already runs).
- Answer correctness: normalised token recall of the recorded answer in the model's
  reply, deterministic, no judge model.
- The harness calls the local llama-server with the top 2 chunks and temperature 0.
  Do not run it while he is chatting; one llama-server serves both.
