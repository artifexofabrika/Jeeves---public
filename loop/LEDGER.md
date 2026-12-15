# Ledger - Amanuensis

Append only. One entry per turn. Do not edit another writer's entry.
Brief: loop/SPEC.md. Checks: loop/CHECKS.md and tests/gate.sh.
Authority: /home/jeeves/jeeves on the Jetson. The Windows clone at Desktop\Jeeves is a copy.
The appliance in the house runs from this tree. Do not restart the service; the owner does that.

## iter 0 - seeded - 2026-12-15

Loop opened. HEAD 2ab222e.
Gate baseline: 10 pass, 1 fail. tests/test_claims.py imports core.chat, which does not
exist; _unsupported_claims is at jeeves_web.py:307.
The interpreter is ~/jeeves-env/bin/python3. The system python3 has no flask.
The first turn belongs to the coder:
- fix the stale import so the gate is green, and commit it alone;
- then start on loop/SPEC.md. The eval set is the first artefact, before any harness code.

## iter 1 - coder - 2026-12-15

Commit: 499e93d (tests/test_claims.py only)

Changed:
- tests/test_claims.py:8 - `from core.chat import _unsupported_claims` became `from jeeves_web import _unsupported_claims`. core/chat.py does not exist; the function is defined at jeeves_web.py:307 and called at jeeves_web.py:1954 and :1963.

Checks:
- G1 PASS - `bash tests/gate.sh` on the Jetson from /home/jeeves/jeeves -> `GATE OK`, exit 0
- G2 PASS - eleven lines, all PASS: page, wellness_note (10 cases), capture (33 passed, 0 failed), claims (7 passed, 0 failed), health (26 passed, 0 failed), nutrition (11 passed, 0 failed), quips (8 passed, 0 failed), quotes (12 passed, 0 failed), recall (9 passed, 0 failed), tools (8 passed, 0 failed), smoke
- Gate baseline before the change: ten pass, one fail (claims, ModuleNotFoundError: No module named 'core.chat')

Auditor should look at:
- The claims test now imports jeeves_web, which pulls flask, chromadb and every module in modules/ at import time. It took 1.6 s and printed `Warning: Alpaca keys not set. Trading functions will fail.` to stdout before the test lines. I saw no file writes, no listener and no service restart, but this is the one thing I am least sure of: confirm the appliance is unchanged and decide whether importing the web module in a test is acceptable or whether _unsupported_claims belongs in core/ instead.
- Importing jeeves_web also runs load_modules(), so a broken add-on module is silently skipped with a printed line, and the claims test would still pass. That is pre-existing behaviour, not introduced here.

Left undone:
- loop/SPEC.md work not started. The eval set is the next iteration.
- Service not restarted, as instructed.
- Not pushed to origin. origin/main is at 16178c8; the Jetson is ahead of it by a288683, 499e93d and the commit carrying this entry.

## iter 1 - auditor - 2026-12-15

Clone read: /home/jeeves/jeeves on the Jetson (the authority), HEAD 499e93d, tree clean.
Turn audited: coder iter 1, commits 499e93d (the fix) and e0d26dd (its ledger entry, amended in place from daecf10).
Verdict: the gate fix PASSES audit. The SPEC step is not started, as the coder declared.

Gate, run from the repo root on HEAD 499e93d at 07:59 EST:

    PASS  page               the page assembles correctly
    PASS  wellness_note      all 10 cases passed
    PASS  capture            33 passed, 0 failed
    PASS  claims             7 passed, 0 failed
    PASS  health             26 passed, 0 failed
    PASS  nutrition          11 passed, 0 failed
    PASS  quips              8 passed, 0 failed
    PASS  quotes             12 passed, 0 failed
    PASS  recall             9 passed, 0 failed
    PASS  tools              8 passed, 0 failed
    PASS  smoke              the appliance is smoke clean
    GATE OK

Eleven PASS lines, no FAIL, exit 0. G1 PASS. G2 PASS.

Findings:

- F1 PASS. `git show --stat 499e93d` lists tests/test_claims.py alone; the diff is the single import line, tests/test_claims.py:8. "Commit it alone" is honoured.
- F2 PASS. `_unsupported_claims` is defined at jeeves_web.py:307 with signature (reply, context) and called at 1954 and 1963. The seven calls in the test match that signature. `import core.chat` raises `ModuleNotFoundError: No module named 'core.chat'`, so the baseline failure was real.
- F3 PASS. The coder's open question, whether importing the web module in a test disturbs the appliance, is resolved: it does not.
  - No listener: app.run at jeeves_web.py:2409 sits under `if __name__ == "__main__"` at 2373.
  - No thread at module scope: the Thread starts at 129 and 684 are inside functions; 2408 is under __main__.
  - No index opened: chromadb.PersistentClient at 533 and 1731 is inside functions, and lake_utils.lake_collection is a function.
  - The two import-time file writes are existence-guarded and their targets already exist: ~/jeeves_persona.txt (71 bytes, 23 Nov 17:35) and ~/crypto_sim_portfolio.json (53 bytes, 23 Nov 17:35). Neither mtime moved across the gate runs.
  - jeeves_web.py:106 runs load_modules() at import, so every modules/<name>/module.py is imported; the module tops declare blueprints and constants only.
  - Cost measured: 1.9 s wall for the claims test. The line "Warning: Alpaca keys not set. Trading functions will fail." (trading_advisor.py:19) precedes the seven PASS lines on stdout. Both figures match the coder's report.
- F4 OPEN, owner's call. The claims test now imports the whole web app and so depends on flask, chromadb, pycoingecko and requests. It passes under ~/jeeves-env/bin/python3, but it is the trap CHECKS.md names for the system python3. If the owner wants the test thin, move _unsupported_claims to core/ and follow the callers at 1954 and 1963. Not done here: a gate fix should not turn into a refactor.
- F5 NOT MET, as declared. H2: `git ls-files eval/` is empty and no eval/ directory exists. The eval set, the first artefact of loop/SPEC.md, is absent. The coder's "Left undone" says so; the record and the disk agree.
- F6 HAZARD, settle before the next coder turn. .gitignore contains `*.json`. An eval set saved as eval/questions.json will be ignored by git: `git status` will look clean, `git add` will refuse it without -f, and H2 will fail while the file sits on disk. Save it as .jsonl, .md or .yaml, or add a negation such as `!eval/` to .gitignore. That edits a tracked file, so it is the owner's decision.
- F7 OBSERVATION. origin/main is at 16178c8, three commits behind: a288683, 499e93d and e0d26dd are unpushed. The Jetson is the authority and nothing in the ledger required a push.
- F8 PASS, H8. The appliance was not restarted. jeeves_web.py pid 94627 had been up 4 h 11 min at 07:59 (started about 03:47) and the gunicorn workers 10 days. The working tree is clean at HEAD; the only ignored files are __pycache__ directories.

Next coder turn: the eval set. Fifty to a hundred questions drawn from real client-shaped documents, each carrying the question, the correct answer, the document, the passage and a human verification mark, committed to the repo. Model-generated questions are not acceptable. Choose the file name with F6 in mind.

## iter 1 - auditor - owner's rulings on the audit - 2026-12-15

Recorded by the auditor at the owner's direction, for the next coder turn.

- F6, the .gitignore trap: the eval set is saved under an extension .gitignore does not ignore, for example eval/questions.jsonl. .gitignore is left as it is. H2 then finds the file tracked.
- F4, the claims test importing the web app: left as it is. _unsupported_claims stays at jeeves_web.py:307 and no move to core/ is made.
- F7, the unpushed commits: left as it is. The Jetson remains the authority.

The verdict is not READY FOR OWNER. The gate fix passed, the SPEC work is outstanding, and the next coder turn builds the eval set, named so that git tracks it.
