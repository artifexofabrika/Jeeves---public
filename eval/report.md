# Eval report

Run: 2026-12-15 18:31
Questions: 98 (verified true: 98), read from /home/jeeves/.jeeves/eval/questions.jsonl
Index at run time: conversation_memory 95, memory_lake 288
Command: ~/jeeves-env/bin/python3 eval/run_eval.py

## Recall@k, frozen pipeline

| k | recall | questions answered | misses |
|---|---|---|---|
| 2 | 0.541 | 53 / 98 | 45 |
| 5 | 0.867 | 85 / 98 | 13 |

k=2 is what the chat path shows the model: jeeves_web.py calls query_lake(n=2), lake_utils turns that into retrieve(top_k=3), and the first 2 chunks are kept.
k=5 is RETRIEVAL_TOP_K, the retriever default.

Misses at k=2 (ids only): q001 q002 q003 q004 q005 q006 q007 q009 q012 q014 q015 q017 q020 q021 q022 q023 q024 q025 q026 q027 q030 q031 q032 q033 q036 q038 q041 q042 q043 q044 q046 q049 q052 q053 q056 q080 q082 q083 q084 q085 q087 q088 q089 q090 q092
Misses at k=5 (ids only): q001 q003 q005 q006 q007 q009 q032 q033 q041 q044 q046 q083 q084

## Frozen parameters

- Chunking: 320 tokens, 60 tokens of overlap, all-MiniLM-L6-v2 (modules/lake/chunking.py defaults; the index was built 2026-11-29).
- Retrieval: SEMANTIC_CANDIDATES 12, KEYWORD_CANDIDATES 12, RRF_K 60, RETRIEVAL_TOP_K 5, authority weight health-handoff-current 1.25.
- Chat path: top 2 shown of the 3 requested.
- LLM (not exercised by recall): qwen2.5-3b-instruct Q4_K_M, context 2048.
- Match rule: a retrieved chunk is a hit when its text contains the passage and its source or filename equals the question's document. Ten passages sit in two overlapping chunks of one document; either counts.
- Not measured here: faithfulness and answer correctness. They come after recall@k, per the spec.
