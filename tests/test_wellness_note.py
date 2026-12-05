"""Unit tests for the note parsing. Run: python3 tests/test_wellness_note.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.wellness import module as wellness

CASES = [
    ("add to wellness back aching after the walk",
     True, "back aching after the walk"),
    ("Beeker, add to wellness: two eggs and coffee",
     True, "two eggs and coffee"),
    ("hey log this to my health, slept badly and my knee aches",
     True, "slept badly and my knee aches"),
    ("put this in my health I walked 2 miles",
     True, "I walked 2 miles"),
    ("note this in my health: took the morning pills",
     True, "took the morning pills"),
    ("Okay so add to my health, headache at 3pm",
     True, "headache at 3pm"),
    ("add to wellness blood pressure 128 over 78",
     True, "blood pressure 128 over 78"),
    ("what did I eat today", False, None),
    ("how much do I weigh", False, None),
    ("", False, None),
]

failures = 0
for text, should_match, expected_note in CASES:
    got_match = wellness.is_log_request(text)
    if got_match != should_match:
        print(f"FAIL is_log_request({text!r}) -> {got_match}, expected {should_match}")
        failures += 1
        continue
    if should_match:
        note = wellness.note_from(text)
        if note != expected_note:
            print(f"FAIL note_from({text!r})\n     got      {note!r}\n     expected {expected_note!r}")
            failures += 1
        else:
            print(f"PASS {text!r} -> {note!r}")
    else:
        print(f"PASS {text!r} is not a log request")

print()
if failures:
    print(f"{failures} failure(s)")
    raise SystemExit(1)
print(f"all {len(CASES)} cases passed")
