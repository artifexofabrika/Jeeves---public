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