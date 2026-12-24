#!/usr/bin/env bash
# gate.sh - every check the appliance has, in one command, one line each.
# Run from anywhere: bash tests/gate.sh [path-to-repo]
# Set JEEVES_PY to override the interpreter.
set -uo pipefail

REPO="${1:-$(cd "$(dirname "$0")/.." && pwd)}"
PY="${JEEVES_PY:-$HOME/jeeves-env/bin/python3}"
cd "$REPO"

if [ ! -x "$PY" ]; then echo "FAIL  interpreter not found: $PY"; exit 2; fi

fail=0
run() {
  name="$1"; shift
  out="$(timeout 300 "$PY" "$@" 2>&1)"; rc=$?
  last="$(printf '%s\n' "$out" | grep -v '^$' | tail -n 1)"
  if [ "$rc" -eq 0 ]; then
    printf 'PASS  %-18s %s\n' "$name" "$last"
  else
    printf 'FAIL  %-18s rc=%s  %s\n' "$name" "$rc" "$last"
    printf '%s\n' "$out" | tail -n 12 | sed 's/^/      /'
    fail=1
  fi
}

run page            tests/test_page.py
run wellness_note   tests/test_wellness_note.py
run capture         tests/test_capture.py
run dispatcher      tests/test_dispatcher.py
run valet            tests/test_valet.py
run notebook         tests/test_notebook.py
run utterances      tests/test_utterances.py
run claims          tests/test_claims.py
run health          tests/test_health.py
run nutrition       tests/test_nutrition.py
run quips           tests/test_quips.py
run quotes          tests/test_quotes.py
run recall          tests/test_recall.py
run tools           tests/test_tools.py
run grounding       tests/test_grounding.py
run web_answer     tests/test_web_answer.py
run honesty        tests/test_honesty.py
run checkin         tests/test_checkin.py
run register        tests/test_register.py
run smoke           tests/smoke.py

if [ "$fail" -eq 0 ]; then echo "GATE OK"; else echo "GATE FAILED"; fi
exit "$fail"
