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
