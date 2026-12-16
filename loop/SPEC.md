# Spec - dev cycle 3: the evaluation harness

## What it is

A harness that measures how well Amanuensis finds the right passage and answers from
it. It runs off the board against the same index. It is the first thing built in
cycle 3, ahead of any capability work.

## Why this first

Roughly ninety percent of RAG failures are retrieval failures. If the correct passage
is not in the top-k, no prompt and no model change will save the answer, and tuning
generation at that point is wasted work. Without a number we cannot say which stage
is failing, and we cannot make the product promise - grounded answers, cited
passages, no invented authority - to a firm.

## The frozen pipeline

Cycle 3 measures the pipeline as it stands: fixed chunk size, one embedding model,
top-k, current LLM. No reranking, no hybrid, no contextual headers. Freeze it, record
its parameters in the report, and change nothing until the baseline number exists.

## The eval set

Fifty to a hundred questions drawn from real client-shaped documents. Each one has:

- the question as a person would ask it
- the correct answer
- the document and the passage that contains it
- a human verification mark

Model-generated questions are not acceptable. The set lives on the appliance at
`~/.jeeves/eval/questions.jsonl` and is covered by the backup. The repo carries the
harness and the architecture, not the data (owner's ruling, 2026-12-15).

## Measures, in this order

1. recall@k - is the correct passage in the top-k. The report states k.
2. faithfulness - is every claim in the answer supported by the retrieved context.
3. answer correctness - does the answer match the known correct answer.

## Where it runs

Off the board: the desktop or the Jetson, against the same index. Nothing new stays
resident on the 8 GB appliance.

## Out of scope for cycle 3

Reranking, hybrid BM25, contextual chunk headers, chunk-size sweep, a 14B model,
MFlashKV, context length, and any UI or voice work. Each is a candidate after the
baseline exists, tested one at a time against the same set.

## Done means

One command runs the harness on the frozen pipeline against the committed eval set
and writes a report carrying recall@k with its k, faithfulness, and answer
correctness, reproducible from run to run.
