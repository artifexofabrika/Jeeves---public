# Valet rebuild spec

Owner: Randy. Authoritative repo: /home/jeeves/jeeves on the Jetson. This branch: valet-rebuild. The known-good keyword-router valet is preserved on main and on the tag archive-keyword-router.

## Current state (why this is a rebuild, not a patch)

The valet decides what to do with an utterance by matching isolated words against a chain of rules: is_question, might_be_record, is_lookup_request, _wants_advice, search_intent, and the personal-keyword list. One word misfires the whole branch.

- "Run a standard on your response time" was logged as exercise.
- "I asked how you are feeling" was logged as mood.
- "Search the internet for supplement stacks" was logged as a supplement.

Every patch opened the next gap. The owner's rule is: patched three times, redesign.

Two capabilities the router cannot give, and one data problem:

1. There is no notes store. "Remember this, bring it up later" is answered "noted" and nothing is written.
2. Self-knowledge is generated, not read. The model said DeepSeek is in use; it runs qwen2.5-3b locally, and it invents instructions.
3. Health data is split. Weight lives in the wellness log and in an ingested health document, and the two disagree.

## Future state

1. Dispatcher, not a router. Every utterance goes through one model call, constrained by a JSON grammar, returning a fixed menu: record (kind), recall (topic), note (text), search (query), ask_self, ask_records, chat. Python validates the fields against the utterance and executes. No keyword branch decides the action.
2. A notes store. note(text, tag) appends to a dated file; recall(topic) returns matches. The valet says "noted" only after the write returns.
3. Self-knowledge as data. A facts block read into every prompt: model, context, response budget, capabilities, boundaries. The model never answers from its weights.
4. One source of truth. The wellness log is authoritative; the ingested health document is a one-time import, not a live source.
5. Web search only on an explicit search action, with a trimmed query, never the raw sentence.

## Model

Keep qwen2.5-3b-instruct Q4_K_M on the GPU. Raise context from 2048 to 4096. Constrain the dispatcher with a JSON grammar; this, not size, is what makes routing reliable. Candidate upgrade: qwen3-4b-instruct, adopted only if a board benchmark shows it fast enough. Do not go to 7B on the Orin Nano 8GB.

## The gate

A replay set of the owner's real utterances, each paired with the expected action, held outside the repo at ~/.jeeves/eval/utterances.jsonl. The new build must pass it, then his live sentences on the phone.

## Swap policy

Build on this branch. The running jeeves-web service stays up on the old code and is restarted only after the new build passes the replay set and the owner's phone test. The old valet remains recoverable from main and the archive tag.

## Parking lot

- Wake word or always-on microphone (owner note, 2026-12-21).
- Response-time measurement and token accounting.
- Coding-side model swap (separate from the valet runtime).
- Editor/auditor tandem for the smoke-test phase.
