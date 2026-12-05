# Tests

Four layers, cheapest first. Nothing here needs the password: the smoke suite
mints a session from `~/.jeeves/session.key`, which is the board's own signing
key and is readable by the account that runs the tests.

## 1. The page assembles

```
python3 tests/test_page.py
```

Reads `static/app.html`, does what the route does to it, and checks the nav is
filled, the name is substituted everywhere, the address lands, and both assets
are referenced.

## 2. The note parsing

```
python3 tests/test_wellness_note.py
```

`modules/wellness/module.py` owns `is_log_request()` and `note_from()`. These
cases prove that "Beeker, add to wellness: two eggs and coffee" stores
"two eggs and coffee" and not the instruction.

## 3. The running appliance

```
python3 tests/smoke.py
```

Every check is something a person would notice: the login page, the chat page,
its stylesheet and script, the icons a phone installs from, the protected routes
staying protected, and the two chat paths that do not need the model (the
greeting and a wellness query). Exit code 0 means all of it is true.

Set `JEEVES_BASE` to test somewhere else.

## 4. The microphone, in a browser

The speech path cannot be tested without a JavaScript engine, and there is none
on the board. Two pages do it in whatever browser is to hand:

```
bash tests/browser/serve.sh
```

Then open `http://<board>:8899/tests/browser/parse.html` and
`http://<board>:8899/tests/browser/tap.html`.

`parse.html` proves the interface script parses. `tap.html` drives the real
script against a fake microphone and asserts the state machine: a press starts a
recording, a press to stop leaves no error, and the two flags cannot drift apart.

That test exists because the microphone failed on real hardware three times in
one day, each time for a reason that a five-second check here would have caught.

## What is not covered

- The model's answers. Nothing here asserts what the assistant says, only that
  the plumbing around it works.
- The phone itself. Permission prompts, the installed icon, and the tunnel are
  proved by using them.
