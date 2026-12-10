# Port status, 2026-12-09

Everything below is live on the appliance (`~/jeeves`, 8443, what he reaches over
VPN) unless it says otherwise. Suite: 38 passed before and after every restart.

## Live now

- **A health statement is a record.** Dated, labelled weight, food, exercise,
  sleep, mood, symptom or supplement, with a confirmation.
- **A figure question reads the record.** "how much do I weigh" quotes the newest
  dated line. It fires only for quantities he logs (weight, heart rate, calories,
  steps, sleep); a target or a document fact is left to retrieval.
- **The model has two moves.** It may reply `LOOKUP: <words>` to ask for the
  records, or `ASK: <question>` to ask him to clarify. Python executes both. A
  reply that does neither is used unchanged, so a model that ignores the contract
  behaves exactly as before. Before answering a personal question with no
  context, the pipeline also looks once, and trusts only lines that share a
  content word with the question.
- **Prices come from the market, not a snippet.** Gold, silver, oil, bitcoin,
  ethereum, the indices, and a list of stocks, by name or by capitalised ticker.
  A closed market is honest because the answer carries the quote time. Spot gold
  is unavailable on this endpoint, so gold is the COMEX front month and says so.
- **A fragment is not a question.** "Wa" gets "I did not catch that, Sir."
- **A remark about its speech is not a live fact.** Your formatting correction no
  longer becomes a dictionary lookup.
- **Results must be about the question.** Hits sharing no content word with the
  question are dropped.
- **A price question needs a number or a refusal.** It no longer repeats a page
  that is about the price without stating it.
- **Sources are cited, money is spoken with the unit after, and tuning requests
  write a real note** to `~/.jeeves/tuning-notes.jsonl`.
- **The name is Crichton**, corrected from the recogniser's "Creighton", accepted
  at the address gate, and stripped so the greeting answers.

## Found and fixed while doing it

- `core.llm` does not exist in this tree, so the first version of the tool call
  returned 500. The asker is now passed in from the caller.
- The narrowing of the figure extractor was inserted eight spaces too deep, so it
  was only assigned inside an exception handler, and two questions returned 500.
  Fixed, and both questions re-tested.
- "what did the bloodwork say in March" is now denied. That is correct: the health
  export lists labs under "never reported". The model's earlier "everything was
  within normal ranges" was invented.

## Known, not fixed

- ~~Recall capped at four statements~~ Fixed 2026-12-09: recall asks the recent
  statements, then the wellness log, then the transcript, and quotes up to two
  with dates. "what did I tell you about my knee" now answers from 30 Nov, and a
  question he never raised says so and names the three places it looked.
- **The model sometimes answers where it should look.** "Bloodwork" was answered
  once from imagination before the pre-lookup existed. The lookup is now tried
  first for personal questions, but a model that ignores the contract can still
  assert. The remaining guard is the figure check, not a claim check.

## Commits tonight

`cf7f037`, `18ecee4`, `56b4fd7`, `9429261`, `cc8fd75`, `105959e`, `80a35aa`.

Revert the last one and restart:

    cd ~/jeeves && git revert --no-edit HEAD
    kill -9 $(systemctl show -p MainPID --value jeeves-web)

Then wait ten seconds and run `~/jeeves-env/bin/python3 tests/smoke.py`. Expect
38 passed.
