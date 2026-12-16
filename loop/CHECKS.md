# Checks

Two lists. The gate runs every iteration. The harness checks run as the harness is
built, and each becomes a gate item once it passes.

## The gate, every iteration

Run on the Jetson from the repo root:

    bash tests/gate.sh

| # | Check | Expected |
|---|---|---|
| G1 | Gate green | `GATE OK`, exit 0 |
| G2 | No test failing silently | one line per test, no FAIL |

Baseline at 2ab222e: ten pass, one fail. The interpreter is
`~/jeeves-env/bin/python3`; the gate script uses it. The system python3 has no flask
and gives a false failure.

## The harness, as it is built

| # | Check | How | Expected |
|---|---|---|---|
| H1 | One command | the documented command, from the repo root | exit 0, writes a report |
| H2 | Eval set on the appliance | `ls -l ~/.jeeves/eval/questions.jsonl`, then `git ls-files eval/` | the file exists at mode 600 with 98 lines, and no questions file is tracked (the repo carries the architecture, not the data) |
| H3 | Every question complete | a loader check | id, question, answer, document, passage, verified |
| H4 | Retrieval measured without the answer | read the code | the retriever receives only the question |
| H5 | Reproducible | run twice on the same inputs | identical recall@k |
| H6 | Off-board | run on the Jetson, no service restart | no new resident process on the board |
| H7 | Report names the frozen parameters | read the report | chunk size, overlap, embedding model, top-k, LLM |
| H8 | Live appliance untouched | `git status`, service check | nothing changed in the running instance |
