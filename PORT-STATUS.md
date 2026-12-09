# Port status, night of 2026-12-08

What went onto the appliance (`~/jeeves`, port 8443, the machine he reaches over
VPN) tonight, what was proved, and what is left for the morning.

## Ported and live

- **A health statement is a record.** "My weight today was 199 lb" answers
  "Logged under health (weight): 199 lb, 2026-12-08" and is stored dated with a
  kind. `core/capture.py`, wired into `jeeves_web.py` ahead of the module claims.
- **A figure question reads the record.** "how much do I weigh" quotes the newest
  dated line: "Your record for ... says: weight was ...". No model involved.
- **The trends answer in chat.** "what is my heart rate doing", "how are the
  calories", "what is my weight trend", "how am I doing this month", each with
  the arithmetic in `core/health.py`.
- **The Health tab draws them.** Weight trend, heart rate, calories, and what
  stands out, with sparklines. Verified by fetching `/health` with a session:
  the five cards are present and the counts read correctly.
- **Weather places are named, not guessed.** Both of his sentences now answer for
  Columbus, Ohio. "what is the weather" asks which place instead of guessing.
- **The greeting is two sentences, and stops swallowing the question.** "Hello
  Beeker, what is the price of gold?" now reaches the search instead of being
  answered with the greeting.

## Evidence

- `tests/smoke.py`: 38 passed, 0 failed before the first restart, and 38 passed,
  0 failed after each of the three restarts.
- `tests/test_capture.py`: 17 passed. `tests/test_health.py`: 18 passed.
  Both are copies of the candidate's tests and run against `~/.jeeves`.
- His two weather sentences, his greeting, and his gold question were sent to the
  live appliance and answered correctly.
- Two synthetic entries (a weight of 199 lb and a 2 km walk) were written to prove
  capture, then deleted. The record was re-checked afterwards: "how much do I
  weigh" answers 243 lb again, and the month line carries the real figures.

## Not ported yet

- **The supplement dose question.** `core/intake.py` exists in the candidate and
  is not in this tree, so "I am going to start taking magnesium" will not ask for
  a dose here yet.
- **A supplements card on the Health tab**, which depends on the above.
- **Calories and heart rate from documents.** The tab reads entries only. The
  weight series still comes from the document tables, as before.
- **A numeric source for live prices.** Gold still refuses rather than inventing,
  because the search result carries no figure.

## Commits, and how to go back

On the appliance, in order tonight: `cf7f037` (weather and greeting), then the
port commit that follows this file. To see exactly what changed:

    cd ~/jeeves && git log --oneline -4 && git show --stat HEAD

To revert the port and restart on the old code:

    git revert --no-edit HEAD && kill -9 $(systemctl show -p MainPID --value jeeves-web)

Then wait ten seconds and run `~/jeeves-env/bin/python3 tests/smoke.py`. The suite
must say 38 passed. If it does not, the revert did not take and the service log
is the place to look: `journalctl -u jeeves-web -n 40 --no-pager`.

## Morning checklist

1. `cd ~/jeeves && ~/jeeves-env/bin/python3 tests/smoke.py` — expect 38 passed.
2. Open `https://192.168.100.2:8443/health`, or the tunnel address you use, and look at the four cards.
3. Say "my weight today was 240" and confirm it logs, then ask "how much do I
   weigh" and confirm it answers 240 with today's date.
4. Delete that test entry if it was not a real reading: Health page, Forget.
